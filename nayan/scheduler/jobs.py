"""Built-in scheduled jobs."""

from __future__ import annotations

from nayan.observability.logging import get_logger

log = get_logger(__name__)


def _health_ping():
    """Periodic health check — logs service status."""
    from nayan.config import get_settings

    s = get_settings()
    services = {
        "ollama": s.ollama_configured,
        "twilio": s.twilio_configured,
        "calendar": s.google_calendar_configured,
        "news": s.newsapi_configured,
        "search": s.searchapi_configured,
    }
    status = ", ".join(f"{k}={'✓' if v else '✗'}" for k, v in services.items())
    log.info("health_ping", services=status)


def _memory_compaction():
    """Summarise long conversation sessions."""
    from nayan.memory.conversation import get_all_sessions
    from nayan.memory.summarizer import summarize_session

    sessions = get_all_sessions()
    for sid in sessions:
        summarize_session(sid, threshold=50)


def register_jobs(scheduler) -> None:
    """Register all built-in jobs with the scheduler."""
    from apscheduler.triggers.interval import IntervalTrigger

    # Health ping every 5 minutes
    scheduler.add_job(
        _health_ping,
        trigger=IntervalTrigger(minutes=5),
        id="health_ping",
        replace_existing=True,
        name="Health Ping",
    )

    # Memory compaction every 6 hours
    scheduler.add_job(
        _memory_compaction,
        trigger=IntervalTrigger(hours=6),
        id="memory_compaction",
        replace_existing=True,
        name="Memory Compaction",
    )

    log.info("scheduled_jobs_registered", count=2)
