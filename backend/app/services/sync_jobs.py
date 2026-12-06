"""Persistence operations for durable synchronization jobs.

This module deliberately contains no FastAPI code. Keeping database operations
separate from HTTP routes makes the same job functions reusable by the future
worker process and easier to test.
"""
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.database import engine


ACTIVE_STATUSES = ("queued", "running")


def _to_dict(row):
    return dict(row) if row else None


def get_job(job_id: str):
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT * FROM sync_jobs WHERE id = :id"), {"id": job_id}
        ).mappings().first()
    return _to_dict(row)


def list_jobs(limit: int = 20):
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM sync_jobs ORDER BY created_at DESC LIMIT :limit"),
            {"limit": limit},
        ).mappings().all()
    return [dict(row) for row in rows]


def get_active_job():
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT * FROM sync_jobs
                WHERE status IN ('queued', 'running')
                ORDER BY created_at ASC
                LIMIT 1
            """)
        ).mappings().first()
    return _to_dict(row)


def create_manual_sync_job(requested_by: str):
    """Create a queued manual job, or return the existing active job.

    The partial unique index in the database is the final concurrency guard.
    The IntegrityError path handles two requests racing to create a job.
    """
    job_id = str(uuid4())
    try:
        with engine.begin() as conn:
            row = conn.execute(
                text("""
                    INSERT INTO sync_jobs (id, status, requested_by, message)
                    VALUES (:id, 'queued', :requested_by, 'Waiting for sync worker')
                    RETURNING *
                """),
                {"id": job_id, "requested_by": requested_by},
            ).mappings().one()
        return dict(row), True
    except IntegrityError:
        # PostgreSQL rejected the INSERT because another active job exists.
        # Query after the failed transaction has been rolled back.
        active_job = get_active_job()
        if active_job:
            return active_job, False
        raise
