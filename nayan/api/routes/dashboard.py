"""Dashboard endpoints — stats, sessions, settings for the frontend."""

from __future__ import annotations

from fastapi import APIRouter

from nayan.observability.logging import get_logger

log = get_logger(__name__)
router = APIRouter()


@router.get("/stats")
async def dashboard_stats():
    """Aggregated stats for the dashboard widgets."""
    from nayan.config import get_settings
    from nayan.memory.conversation import get_all_sessions
    from nayan.memory.vector_store import memory_count
    from nayan.rag.ingestion import document_count
    from nayan.tools.registry import get_all_tools
    from nayan.db.models import ToolExecution, Note, get_session

    settings = get_settings()
    db = get_session()

    try:
        tool_exec_count = db.query(ToolExecution).count()
        note_count = db.query(Note).count()
    finally:
        db.close()

    sessions = get_all_sessions()

    return {
        "memories": memory_count(),
        "documents": document_count(),
        "sessions": len(sessions),
        "tools_registered": len(get_all_tools()),
        "tool_executions": tool_exec_count,
        "notes": note_count,
        "model": settings.llm_model,
        "iot_provider": settings.iot_provider,
    }


@router.get("/sessions")
async def list_sessions(limit: int = 20):
    """List recent chat sessions with preview."""
    from nayan.db.models import Conversation, get_session as get_db_session

    db = get_db_session()
    try:
        # Get distinct sessions with their latest message
        from sqlalchemy import func

        subquery = (
            db.query(
                Conversation.session_id,
                func.max(Conversation.created_at).label("last_active"),
                func.count(Conversation.id).label("message_count"),
            )
            .group_by(Conversation.session_id)
            .order_by(func.max(Conversation.created_at).desc())
            .limit(limit)
            .subquery()
        )

        sessions = []
        for row in db.query(subquery).all():
            # Get first user message as preview
            first_msg = (
                db.query(Conversation)
                .filter(
                    Conversation.session_id == row.session_id,
                    Conversation.role == "user",
                )
                .order_by(Conversation.id.asc())
                .first()
            )
            sessions.append({
                "session_id": row.session_id,
                "last_active": row.last_active.isoformat() if row.last_active else None,
                "message_count": row.message_count,
                "preview": first_msg.content[:100] if first_msg else "",
            })

        return {"sessions": sessions}
    finally:
        db.close()


@router.get("/settings")
async def get_settings_public():
    """Return non-sensitive configuration for the frontend."""
    from nayan.config import get_settings

    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "model": settings.llm_model,
        "ollama_url": settings.ollama_base_url,
        "timezone": settings.timezone,
        "iot_provider": settings.iot_provider,
        "scheduler_enabled": settings.scheduler_enabled,
        "tts_provider": settings.tts_provider,
        "services": {
            "twilio": settings.twilio_configured,
            "google_calendar": settings.google_calendar_configured,
            "newsapi": settings.newsapi_configured,
            "searchapi": settings.searchapi_configured,
        },
    }


@router.get("/life-stack")
async def life_stack_stats():
    """Aggregated stats across all life stack tool domains."""
    stats = {}

    try:
        from nayan.tools.mind_tools import _knowledge_graph, _reading_list, _learning_goals
        stats["mind"] = {
            "knowledge_nodes": len(_knowledge_graph),
            "reading_list": len(_reading_list),
            "learning_goals": len(_learning_goals),
        }
    except Exception:
        stats["mind"] = {"knowledge_nodes": 0, "reading_list": 0, "learning_goals": 0}

    try:
        from nayan.tools.intelligence_tools import _routing_history, _benchmarks
        stats["intelligence"] = {
            "routings": len(_routing_history),
            "benchmarks": len(_benchmarks),
        }
    except Exception:
        stats["intelligence"] = {"routings": 0, "benchmarks": 0}

    try:
        from nayan.tools.wealth_tools import _portfolio, _transactions, _subscriptions
        stats["wealth"] = {
            "holdings": len(_portfolio),
            "transactions": len(_transactions),
            "subscriptions": len(_subscriptions),
        }
    except Exception:
        stats["wealth"] = {"holdings": 0, "transactions": 0, "subscriptions": 0}

    try:
        from nayan.tools.body_tools import _sleep_log, _exercise_log, _mood_log, _nutrition_log
        stats["body"] = {
            "sleep_entries": len(_sleep_log),
            "exercise_entries": len(_exercise_log),
            "mood_entries": len(_mood_log),
            "nutrition_entries": len(_nutrition_log),
        }
    except Exception:
        stats["body"] = {"sleep_entries": 0, "exercise_entries": 0, "mood_entries": 0, "nutrition_entries": 0}

    try:
        from nayan.tools.time_tools import _time_blocks, _deep_work_blocks, _pomodoros
        stats["time"] = {
            "time_blocks": len(_time_blocks),
            "deep_work_sessions": len(_deep_work_blocks),
            "pomodoros": len(_pomodoros),
        }
    except Exception:
        stats["time"] = {"time_blocks": 0, "deep_work_sessions": 0, "pomodoros": 0}

    try:
        from nayan.tools.creative_tools import _media_library, _content_queue, _music_taste
        stats["creative"] = {
            "media_items": len(_media_library),
            "queue_items": len(_content_queue),
            "music_entries": len(_music_taste),
        }
    except Exception:
        stats["creative"] = {"media_items": 0, "queue_items": 0, "music_entries": 0}

    try:
        from nayan.tools.social_tools import _contacts, _communication_log, _action_items
        stats["social"] = {
            "contacts": len(_contacts),
            "interactions": len(_communication_log),
            "action_items": len(_action_items),
        }
    except Exception:
        stats["social"] = {"contacts": 0, "interactions": 0, "action_items": 0}

    try:
        from nayan.tools.wow_tools import _skills, _decisions, _anti_goals, _dopamine_log, _temporal_events
        stats["wow"] = {
            "skills_tracked": len(_skills),
            "decisions_logged": len(_decisions),
            "anti_goals": len(_anti_goals),
            "energy_entries": len(_dopamine_log),
            "timeline_entries": len(_temporal_events),
        }
    except Exception:
        stats["wow"] = {"skills_tracked": 0, "decisions_logged": 0, "anti_goals": 0, "energy_entries": 0, "timeline_entries": 0}

    try:
        from nayan.tools.proactive_tools import _proactive_signals
        active = [s for s in _proactive_signals if not s.get("dismissed")]
        stats["proactive"] = {
            "total_signals": len(_proactive_signals),
            "active_signals": len(active),
        }
    except Exception:
        stats["proactive"] = {"total_signals": 0, "active_signals": 0}

    return stats
