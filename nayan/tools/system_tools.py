"""System utility tools — time, health, diagnostics."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

from nayan.memory.vector_store import memory_count
from nayan.rag.ingestion import document_count


@tool
def get_current_time() -> str:
    """Get the current date and time in IST (Indian Standard Time).

    Returns the current time formatted for India timezone.
    Use when you need to know the exact current time for scheduling or reference.
    """
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    return f"Current time: {now.strftime('%Y-%m-%d %H:%M:%S')} IST (Asia/Kolkata)"


@tool
def get_day_of_week(date_string: str) -> str:
    """Get the day of the week for any date.

    Args:
        date_string: Date in YYYY-MM-DD format (e.g., '2026-01-05')
    """
    try:
        date_obj = datetime.strptime(date_string, "%Y-%m-%d")
        return date_obj.strftime("%A, %B %d, %Y")
    except ValueError as e:
        return f"Error: Invalid date format. Use YYYY-MM-DD. ({e})"


@tool
def system_health_check() -> str:
    """Perform a comprehensive system health check.

    Checks all subsystems and reports their operational status.
    """
    from nayan.config import get_settings

    settings = get_settings()
    checks = []

    checks.append(f"{'✓' if settings.ollama_configured else '✗'} LLM (Ollama: {settings.llm_model})")
    checks.append(f"{'✓' if settings.twilio_configured else '✗'} Communication (Twilio)")
    checks.append(f"{'✓' if settings.google_calendar_configured else '✗'} Calendar (Google)")
    checks.append(f"{'✓' if settings.newsapi_configured else '✗'} News (NewsAPI)")
    checks.append(f"{'✓' if settings.searchapi_configured else '✗'} Search (SearchAPI)")
    checks.append(f"✓ Memory: {memory_count()} stored memories")
    checks.append(f"✓ RAG: {document_count()} document chunks")

    return "System Health Check:\n" + "\n".join(checks)


@tool
def system_state_snapshot() -> str:
    """Return a compact overview of system state — memories, documents, active services."""
    mc = memory_count()
    dc = document_count()
    return f"memories={mc}; document_chunks={dc}"


TOOLS = [get_current_time, get_day_of_week, system_health_check, system_state_snapshot]
