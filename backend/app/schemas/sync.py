"""Request and response shapes for synchronization jobs."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


SyncJobStatus = Literal["queued", "running", "succeeded", "failed"]


class SyncJobResponse(BaseModel):
    id: str
    status: SyncJobStatus
    requested_by: str
    progress_current: int
    progress_total: int | None
    message: str | None
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
