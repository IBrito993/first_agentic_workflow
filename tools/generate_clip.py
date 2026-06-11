"""
Generate a single video clip from a text prompt via fal.ai.

Text-to-video models (VIDEO_MODEL in .env):
  fal-ai/veo3.1/fast                               default, ~$0.80/8s
  fal-ai/veo3/fast                                 alternative Veo 3
  fal-ai/bytedance/seedance-2.0/fast/text-to-video budget option

Image-to-video models (I2V_MODEL in .env):
  fal-ai/minimax/hailuo-02/standard/image-to-video default I2V
  Activated by passing image_url to generate_clip()

Usage:
    python tools/generate_clip.py "slow dolly shot of..." 8 .tmp/clips/test.mp4
"""
from __future__ import annotations
import os
import sys
import httpx
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import fal_client

_ASPECT_RATIO = "9:16"


def _build_arguments(model: str, prompt: str, duration_seconds: int) -> dict:
    """Build model-specific argument dict. Duration must be a string like '8s' for Veo."""
    duration_str = f"{duration_seconds}s"

    if "veo3" in model:
        # Veo 3 / 3.1: duration is a string, audio off (we add music in compose step)
        return {
            "prompt": prompt,
            "aspect_ratio": _ASPECT_RATIO,
            "duration": duration_str,
            "audio": False,
        }
    if "seedance" in model:
        return {
            "prompt": prompt,
            "aspect_ratio": _ASPECT_RATIO,
            "duration": duration_str,
        }
    # Generic fallback
    return {
        "prompt": prompt,
        "aspect_ratio": _ASPECT_RATIO,
        "duration": duration_str,
    }


def generate_clip(
    prompt: str,
    duration_seconds: int,
    output_path: str,
    image_url: str | None = None,
) -> str:
    """
    Submit a video generation job to fal.ai, wait for completion, download the clip.

    When image_url is provided, uses the I2V_MODEL (image-to-video).
    When image_url is None, uses the VIDEO_MODEL (text-to-video).
    Returns output_path on success.
    """
    fal_client.api_key = os.environ["FAL_KEY"]

    if image_url:
        model = os.environ.get("I2V_MODEL", "fal-ai/minimax/hailuo-02/standard/image-to-video")
        # Minimax Hailuo I2V only supports '6' or '10' (string, no 's' suffix)
        i2v_duration = "10" if duration_seconds >= 9 else "6"
        arguments = {
            "image_url": image_url,
            "prompt": prompt,
            "duration": i2v_duration,
        }
        print(f"  [I2V] model={model} duration={i2v_duration}s", flush=True)
    else:
        model = os.environ.get("VIDEO_MODEL", "fal-ai/veo3.1/fast")
        arguments = _build_arguments(model, prompt, duration_seconds)
        print(f"  [T2V] model={model}", flush=True)

    def on_queue_update(update):
        if isinstance(update, fal_client.InProgress):
            for log in getattr(update, "logs", []) or []:
                print(f"  [fal] {log.get('message','')}", flush=True)

    result = fal_client.subscribe(
        model,
        arguments=arguments,
        with_logs=True,
        on_queue_update=on_queue_update,
    )

    video_url = _extract_url(result)
    if not video_url:
        raise RuntimeError(f"fal.ai returned no video URL. Full result: {result}")

    _download(video_url, output_path)
    return output_path


def _extract_url(result) -> str | None:
    """Pull the video URL out of various fal.ai response shapes."""
    if not isinstance(result, dict):
        return None
    # {"video": {"url": "..."}}
    if "video" in result and isinstance(result["video"], dict):
        return result["video"].get("url")
    # {"video_url": "..."}
    if "video_url" in result:
        return result["video_url"]
    # {"url": "..."}  — some models return top-level url
    if "url" in result and isinstance(result["url"], str):
        return result["url"]
    # {"videos": [{"url": "..."}]}
    videos = result.get("videos") or []
    if videos and isinstance(videos[0], dict):
        return videos[0].get("url")
    return None


def _download(url: str, dest: str) -> None:
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    with httpx.Client(follow_redirects=True, timeout=120) as client:
        with client.stream("GET", url) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_bytes(chunk_size=8192):
                    f.write(chunk)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python tools/generate_clip.py <prompt> <duration_seconds> <output_path>")
        sys.exit(1)
    prompt_arg = sys.argv[1]
    dur_arg = int(sys.argv[2])
    out_arg = sys.argv[3]
    print(f"Generating {dur_arg}s clip -> {out_arg}")
    path = generate_clip(prompt_arg, dur_arg, out_arg)
    size = Path(path).stat().st_size
    print(f"Done. File: {path} ({size:,} bytes)")
