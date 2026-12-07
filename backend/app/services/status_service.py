"""Read-only operational status for the ERP data pipeline."""
from datetime import datetime, timezone

from sqlalchemy import text

from app.db.database import engine
from app.services.data_versions import get_active_version
from app.services.sync_jobs import get_active_job


TRACKED_ENTITIES = ("products", "customers", "vendors", "sale_orders")
TABLES = {
    "products": "canonical_products",
    "customers": "canonical_customers",
    "transactions": "canonical_transactions",
}


def _iso(value):
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def get_data_status():
    """Return the latest sync result per entity plus canonical row counts.

    This endpoint deliberately does not start a sync. It is safe to poll from
    the UI and remains useful if Odoo is temporarily unavailable.
    """
    with engine.connect() as conn:
        latest_rows = conn.execute(
            text("""
                SELECT DISTINCT ON (entity) entity, row_count, status, error, run_at
                FROM sync_log
                WHERE entity = ANY(:entities)
                ORDER BY entity, run_at DESC, id DESC
            """),
            {"entities": list(TRACKED_ENTITIES)},
        ).mappings().all()

        latest_by_entity = {row["entity"]: dict(row) for row in latest_rows}
        syncs = []
        for entity in TRACKED_ENTITIES:
            row = latest_by_entity.get(entity)
            syncs.append({
                "entity": entity,
                "status": row["status"] if row else "not_synced",
                "row_count": row["row_count"] if row else 0,
                "last_run_at": _iso(row["run_at"]) if row else None,
                "error": row["error"] if row else None,
            })

        counts = {
            name: conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            for name, table in TABLES.items()
        }

    successful_runs = [item for item in syncs if item["status"] == "success"]
    last_synced_at = max(
        (item["last_run_at"] for item in successful_runs if item["last_run_at"]),
        default=None,
    )
    has_error = any(item["status"] == "error" for item in syncs)
    has_never_synced = any(item["status"] == "not_synced" for item in syncs)
    overall_status = "error" if has_error else "not_synced" if has_never_synced else "healthy"

    active_job = get_active_job()
    active_version = get_active_version()

    return {
        "status": overall_status,
        "last_synced_at": last_synced_at,
        "syncs": syncs,
        "canonical_row_counts": counts,
        "active_data_version": active_version,
        "update_in_progress": bool(active_job),
        "active_update": active_job,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
