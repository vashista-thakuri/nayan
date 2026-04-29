"""Conversation summarisation — compacts old messages to keep context bounded."""

from __future__ import annotations

from nayan.db.models import Conversation, get_session
from nayan.memory.conversation import save_message
from nayan.observability.logging import get_logger

log = get_logger(__name__)


def summarize_session(session_id: str, llm_callable=None, threshold: int = 50) -> bool:
    """Summarise old messages in a session if it exceeds threshold.

    If *llm_callable* is provided, it's called with the combined text to produce
    a summary.  Otherwise a simple extractive fallback is used.

    Returns True if summarisation was performed.
    """
    db = get_session()
    try:
        count = db.query(Conversation).filter(Conversation.session_id == session_id).count()
        if count < threshold:
            return False

        # Grab the oldest messages (leave recent ones intact)
        old_messages = (
            db.query(Conversation)
            .filter(Conversation.session_id == session_id)
            .order_by(Conversation.id.asc())
            .limit(count - 10)  # keep last 10 raw
            .all()
        )

        if not old_messages:
            return False

        combined = "\n".join(f"{m.role}: {m.content}" for m in old_messages)

        if llm_callable:
            try:
                summary = llm_callable(
                    f"Summarise this conversation concisely, preserving key facts, decisions, "
                    f"and user preferences. Keep it under 500 words:\n\n{combined}"
                )
            except Exception as exc:
                log.warning("llm_summarise_failed", error=str(exc))
                summary = _extractive_summary(combined)
        else:
            summary = _extractive_summary(combined)

        # Delete old messages and insert summary
        for msg in old_messages:
            db.delete(msg)
        db.commit()

        save_message(session_id, role="summary", content=f"[Conversation Summary]\n{summary}")
        log.info("session_summarised", session_id=session_id, deleted=len(old_messages))
        return True

    except Exception as exc:
        db.rollback()
        log.error("summarise_session_failed", error=str(exc))
        return False
    finally:
        db.close()


def _extractive_summary(text: str, max_words: int = 300) -> str:
    """Fallback: grab first N words."""
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words]) + "..."
