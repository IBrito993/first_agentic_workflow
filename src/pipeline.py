"""
Async pipeline orchestrator. Runs M2 → M3 → M4 in sequence for a single job.
Status is updated at each step so callers can poll /jobs/{id}.
"""
from __future__ import annotations
import asyncio
import traceback
from pathlib import Path

from src import jobs
from src.models import BuildingSpec, JobStatus


OUTPUT_DIR = Path(".tmp/output")
CLIPS_DIR = Path(".tmp/clips")


async def run_pipeline(job_id: str, spec: BuildingSpec) -> None:
    try:
        # ── M2: Generate prompts ───────────────────────────────────────────────
        jobs.update(job_id, status=JobStatus.generating_prompts, progress="Generating scene prompts")
        from tools.generate_prompts import generate_prompts
        prompts = await asyncio.to_thread(generate_prompts, spec)

        # ── Upload reference images (if provided) ─────────────────────────────
        image_urls: list[str] = []
        if spec.image_paths:
            jobs.update(job_id, progress="Uploading reference images")
            from tools.upload_images import upload_images
            image_urls = await asyncio.to_thread(upload_images, spec.image_paths)

        # ── M3: Generate video clips ───────────────────────────────────────────
        jobs.update(job_id, status=JobStatus.generating_clips, progress="Generating video clips (this takes 1-3 min)")
        from tools.generate_clip import generate_clip

        # Scene 1 (construction) — always text-to-video
        # Scene 2 (finished exterior) — image-to-video if a photo is available
        clip_paths: list[Path] = []
        for i, prompt in enumerate(prompts):
            clip_path = CLIPS_DIR / f"{job_id}_clip_{i}.mp4"
            scene_image_url = image_urls[0] if (i == 1 and image_urls) else None
            await asyncio.to_thread(generate_clip, prompt, spec.duration, str(clip_path), scene_image_url)
            clip_paths.append(clip_path)
            jobs.update(job_id, progress=f"Generated clip {i + 1}/{len(prompts)}")

        # ── M4: Compose final video ────────────────────────────────────────────
        jobs.update(job_id, status=JobStatus.composing, progress="Composing final video")
        from tools.compose_video import compose_video
        output_path = OUTPUT_DIR / f"{job_id}.mp4"
        await asyncio.to_thread(compose_video, [str(p) for p in clip_paths], str(output_path))

        jobs.set_done(job_id, video_url=f"/jobs/{job_id}/download")

    except Exception as exc:
        jobs.set_failed(job_id, error=f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}")
