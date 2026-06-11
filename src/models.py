from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class BuildingType(str, Enum):
    residential = "residential"
    commercial = "commercial"
    mixed_use = "mixed_use"


class VideoStyle(str, Enum):
    cinematic = "cinematic"
    architectural = "architectural"
    promotional = "promotional"
    luxury = "luxury"
    cinematic_luxury = "cinematic luxury"


# ── Unified internal model ─────────────────────────────────────────────────────

class BuildingSpec(BaseModel):
    """Normalised representation of a building project, regardless of input format."""
    name: str
    building_type: BuildingType = BuildingType.residential
    city: str
    country: Optional[str] = None
    address: Optional[str] = None
    num_floors: int = Field(ge=1, le=200)
    total_units: Optional[int] = None
    architectural_style: str = "modern"
    facade_materials: list[str] = ["concrete", "glass"]
    color_scheme: list[str] = ["white", "gray"]
    amenities: list[str] = []
    image_paths: list[str] = []  # local paths to building photos; populated by normalize_input
    video_duration_seconds: int = Field(default=8)
    video_style: VideoStyle = VideoStyle.cinematic

    @property
    def duration(self) -> int:
        """Map requested duration to nearest Runway/fal.ai supported value (4/6/8)."""
        supported = [4, 6, 8]
        return min(supported, key=lambda x: abs(x - self.video_duration_seconds))


# ── Job tracking ───────────────────────────────────────────────────────────────

class JobStatus(str, Enum):
    pending = "pending"
    generating_prompts = "generating_prompts"
    generating_clips = "generating_clips"
    composing = "composing"
    done = "done"
    failed = "failed"


class JobRecord(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.pending
    progress: str = "Queued"
    video_url: Optional[str] = None
    error: Optional[str] = None


# ── API request / response schemas ────────────────────────────────────────────

class GenerateRequest(BaseModel):
    """Raw incoming JSON — validated loosely; normalisation happens in normalize_input."""
    model_config = {"extra": "allow"}


class GenerateResponse(BaseModel):
    job_id: str
    status: JobStatus


class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    progress: str
    video_url: Optional[str] = None
    error: Optional[str] = None
