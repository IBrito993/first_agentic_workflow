from __future__ import annotations
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse

from src import jobs
from src.models import GenerateResponse, JobResponse, JobStatus
from tools.normalize_input import normalize


OUTPUT_DIR = Path(".tmp/output")


@asynccontextmanager
async def lifespan(app: FastAPI):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    Path(".tmp/clips").mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="Real Estate Video Generator",
    description="Accepts a building spec JSON, returns a promotional 9:16 MP4 for Instagram/TikTok.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/generate", response_model=GenerateResponse, status_code=202)
async def generate(payload: dict, background_tasks: BackgroundTasks):
    try:
        spec = normalize(payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    job_id = str(uuid.uuid4())
    jobs.create(job_id)

    # Import here to avoid circular imports during startup
    from src.pipeline import run_pipeline
    background_tasks.add_task(run_pipeline, job_id, spec)

    return GenerateResponse(job_id=job_id, status=JobStatus.pending)


@app.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str):
    record = jobs.get(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse(
        job_id=record.job_id,
        status=record.status,
        progress=record.progress,
        video_url=f"/jobs/{job_id}/download" if record.status == JobStatus.done else None,
        error=record.error,
    )


@app.get("/jobs/{job_id}/download")
def download_video(job_id: str):
    record = jobs.get(job_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Job not found")
    if record.status != JobStatus.done:
        raise HTTPException(status_code=425, detail=f"Video not ready — status: {record.status}")

    video_path = OUTPUT_DIR / f"{job_id}.mp4"
    if not video_path.exists():
        raise HTTPException(status_code=500, detail="Video file missing on server")

    return FileResponse(
        path=str(video_path),
        media_type="video/mp4",
        filename=f"{job_id}.mp4",
    )
