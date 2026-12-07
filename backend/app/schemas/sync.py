"""Request and response shapes for synchronization jobs."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


SyncJobStatus = Literal["queued", "running", "succeeded", "failed"]


class SyncJobResponse(BaseModel):
    id: str
    status: SyncJobStatus
    sync_type: Literal["full", "delta"]
    requested_by: str
    progress_current: int
    progress_total: int | None
    entity: str | None
    change_reference: dict | None
    message: str | None
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class DataVersionResponse(BaseModel):
    id: int
    sync_job_id: str | None
    sync_type: Literal["full", "delta"]
    status: Literal["building", "published", "failed"]
    record_summary: dict
    error: str | None
    created_at: datetime
    published_at: datetime | None
