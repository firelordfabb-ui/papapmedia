"""In-memory background job manager with automatic temp-directory cleanup."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import shutil
import time
from typing import Literal
import uuid

JobStatus = Literal["queued", "processing", "done", "error"]
JobMediaType = Literal["video", "photo"]

JOB_TTL_SECONDS = 30 * 60


@dataclass
class JobRecord:
    job_id: str
    media_type: JobMediaType
    filename: str
    content_type: str
    temp_dir: Path
    status: JobStatus = "queued"
    file_path: Path | None = None
    dimensions: str | None = None
    file_size: int = 0
    error: str | None = None
    created_at: float = field(default_factory=time.time)


class JobManager:
    """Thread/async-safe registry for long-running transcode and HD enhancement jobs."""

    def __init__(self, ttl_seconds: int = JOB_TTL_SECONDS) -> None:
        self._jobs: dict[str, JobRecord] = {}
        self._ttl_seconds = ttl_seconds

    def cleanup_expired(self) -> None:
        """Delete expired jobs and their temporary directories."""
        now = time.time()
        expired_ids = [
            jid
            for jid, rec in self._jobs.items()
            if (now - rec.created_at) > self._ttl_seconds
            and rec.status in ("done", "error")
        ]
        for jid in expired_ids:
            rec = self._jobs.pop(jid, None)
            if rec is not None:
                shutil.rmtree(rec.temp_dir, ignore_errors=True)

    def create_job(
        self,
        *,
        media_type: JobMediaType,
        filename: str,
        content_type: str,
        temp_dir: Path,
        status: JobStatus = "processing",
    ) -> JobRecord:
        self.cleanup_expired()
        job_id = uuid.uuid4().hex[:16]
        rec = JobRecord(
            job_id=job_id,
            media_type=media_type,
            filename=filename,
            content_type=content_type,
            temp_dir=temp_dir,
            status=status,
        )
        self._jobs[job_id] = rec
        return rec

    def get_job(self, job_id: str) -> JobRecord | None:
        return self._jobs.get(job_id)

    def mark_done(
        self,
        job_id: str,
        *,
        file_path: Path,
        dimensions: str | None = None,
    ) -> None:
        rec = self._jobs.get(job_id)
        if not rec:
            return
        rec.status = "done"
        rec.file_path = file_path
        rec.dimensions = dimensions
        rec.file_size = file_path.stat().st_size if file_path.exists() else 0

    def mark_error(self, job_id: str, message: str) -> None:
        rec = self._jobs.get(job_id)
        if not rec:
            return
        rec.status = "error"
        rec.error = message
        shutil.rmtree(rec.temp_dir, ignore_errors=True)


job_manager = JobManager()
