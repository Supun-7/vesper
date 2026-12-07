"""Version lifecycle for safely publishing ERP data updates.

A worker builds a new version before it points ``active_data_version`` at it.
That means a failed update never replaces the stable data used by questions.
"""
import json

from sqlalchemy import text

from app.db.database import engine


def _to_dict(row):
    return dict(row) if row else None


def get_active_version():
    with engine.connect() as conn:
        row = conn.execute(
            text("""
                SELECT v.*
                FROM active_data_version active
                LEFT JOIN data_versions v ON v.id = active.version_id
                WHERE active.singleton = TRUE
            """)
        ).mappings().first()
    return _to_dict(row)


def start_building_version(sync_job_id: str, sync_type: str):
    """Create an unpublished version for one queued job."""
    with engine.begin() as conn:
        row = conn.execute(
            text("""
                INSERT INTO data_versions (sync_job_id, sync_type, status)
                VALUES (:job_id, :sync_type, 'building')
                RETURNING *
            """),
            {"job_id": sync_job_id, "sync_type": sync_type},
        ).mappings().one()
    return dict(row)


def publish_version(version_id: int, record_summary: dict):
    """Atomically mark a version published and make it the active version."""
    with engine.begin() as conn:
        row = publish_version_in_transaction(conn, version_id, record_summary)
    return dict(row)


def publish_version_in_transaction(conn, version_id: int, record_summary: dict):
    """Publish inside a caller-owned transaction with canonical-table writes."""
    row = conn.execute(
        text("""
            UPDATE data_versions
            SET status = 'published', record_summary = CAST(:summary AS jsonb), published_at = now()
            WHERE id = :version_id AND status = 'building'
            RETURNING *
        """),
        {"version_id": version_id, "summary": json.dumps(record_summary)},
    ).mappings().one_or_none()
    if not row:
        raise ValueError("Only a building data version can be published.")
    conn.execute(
        text("""
            UPDATE active_data_version
            SET version_id = :version_id, updated_at = now()
            WHERE singleton = TRUE
        """),
        {"version_id": version_id},
    )
    return row


def fail_version(version_id: int, error: str):
    """Record failure without changing the active, queryable data version."""
    with engine.begin() as conn:
        row = conn.execute(
            text("""
                UPDATE data_versions
                SET status = 'failed', error = :error
                WHERE id = :version_id AND status = 'building'
                RETURNING *
            """),
            {"version_id": version_id, "error": error},
        ).mappings().one_or_none()
    return dict(row) if row else None
