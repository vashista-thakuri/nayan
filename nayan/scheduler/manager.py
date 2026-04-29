"""Background scheduler using APScheduler.

Provides persistent scheduled jobs (reminder checks, memory compaction,
health pings) using SQLite as the job store.
"""

from __future__ import annotations

from typing import Optional

from nayan.observability.logging import get_logger

log = get_logger(__name__)

_scheduler = None


def init_scheduler(db_url: str) -> None:
    """Initialise APScheduler with SQLite job store."""
    global _scheduler
    try:
        from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
        from apscheduler.schedulers.asyncio import AsyncIOScheduler

        job_stores = {"default": SQLAlchemyJobStore(url=db_url)}
        _scheduler = AsyncIOScheduler(jobstores=job_stores, timezone="Asia/Kolkata")
        log.info("scheduler_initialised")
    except ImportError:
        log.warning("apscheduler_not_installed — scheduler disabled")
    except Exception as exc:
        log.error("scheduler_init_failed", error=str(exc))


def start_scheduler() -> None:
    """Start the scheduler and register built-in jobs."""
    if _scheduler is None:
        return
    try:
        from nayan.scheduler.jobs import register_jobs

        register_jobs(_scheduler)
        _scheduler.start()
        log.info("scheduler_started")
    except Exception as exc:
        log.error("scheduler_start_failed", error=str(exc))


def shutdown_scheduler() -> None:
    """Gracefully shut down the scheduler."""
    if _scheduler:
        _scheduler.shutdown(wait=False)
        log.info("scheduler_shutdown")


def get_scheduler():
    return _scheduler
