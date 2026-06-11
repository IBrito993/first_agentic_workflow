import threading
from typing import Optional
from src.models import JobRecord, JobStatus


_store: dict[str, JobRecord] = {}
_lock = threading.Lock()


def create(job_id: str) -> JobRecord:
    record = JobRecord(job_id=job_id)
    with _lock:
        _store[job_id] = record
    return record


def get(job_id: str) -> Optional[JobRecord]:
    with _lock:
        return _store.get(job_id)


def update(job_id: str, **fields) -> None:
    with _lock:
        record = _store.get(job_id)
        if record is None:
            return
        for key, value in fields.items():
            setattr(record, key, value)


def set_done(job_id: str, video_url: str) -> None:
    update(job_id, status=JobStatus.done, progress="Complete", video_url=video_url)


def set_failed(job_id: str, error: str) -> None:
    update(job_id, status=JobStatus.failed, progress="Failed", error=error)
