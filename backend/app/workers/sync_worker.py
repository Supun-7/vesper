"""Durable worker for queued Vesper synchronization jobs.

Run one job for development:
    python -m app.workers.sync_worker --once
"""
import argparse
import time
import traceback

from app.services.data_versions import fail_version, start_building_version
from app.services.sync_jobs import claim_next_queued_job, mark_job_failed, mark_job_succeeded
from app.services.sync_pipeline import run_full_sync


def process_one_job():
    job = claim_next_queued_job()
    if not job:
        return None

    version = None
    try:
        version = start_building_version(job["id"], job["sync_type"])
        if job["sync_type"] != "full":
            raise NotImplementedError("Delta synchronization will be enabled after the full-sync worker is proven.")

        summary = run_full_sync(version["id"])
        mark_job_succeeded(
            job["id"], "Full sync published successfully",
            summary["total_records"], summary["total_records"],
        )
        return {"job": job["id"], "status": "succeeded", "summary": summary}
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        if version:
            fail_version(version["id"], error)
        mark_job_failed(job["id"], error)
        traceback.print_exc()
        return {"job": job["id"], "status": "failed", "error": error}


def main():
    parser = argparse.ArgumentParser(description="Run Vesper sync jobs.")
    parser.add_argument("--once", action="store_true", help="Process at most one queued job, then exit.")
    parser.add_argument("--poll-seconds", type=int, default=5, help="Polling interval for continuous mode.")
    args = parser.parse_args()

    while True:
        result = process_one_job()
        if result:
            print(result)
        if args.once:
            return
        time.sleep(args.poll_seconds)


if __name__ == "__main__":
    main()
