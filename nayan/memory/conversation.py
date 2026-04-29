"""Conversation history backed by SQLite.

Stores every message exchange, supports session-based retrieval,
and integrates with LangChain message types.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from nayan.db.models import Conversation, get_session
from nayan.observability.logging import get_logger

log = get_logger(__name__)


def save_message(session_id: str, role: str, content: str, token_count: int = 0) -> None:
    """Persist a single message."""
    session = get_session()
    try:
        msg = Conversation(session_id=session_id, role=role, content=content, token_count=token_count)
        session.add(msg)
        session.commit()
    except Exception as exc:
        session.rollback()
        log.error("save_message_failed", error=str(exc))
    finally:
        session.close()


def get_history(session_id: str, limit: int = 20) -> List[BaseMessage]:
    """Load recent messages for a session as LangChain message objects."""
    session = get_session()
    try:
        rows = (
            session.query(Conversation)
            .filter(Conversation.session_id == session_id)
            .order_by(Conversation.id.desc())
            .limit(limit)
            .all()
        )
        rows.reverse()  # oldest first
        messages: List[BaseMessage] = []
        for row in rows:
            if row.role == "user":
                messages.append(HumanMessage(content=row.content))
            elif row.role == "assistant":
                messages.append(AIMessage(content=row.content))
            elif row.role in ("system", "summary"):
                messages.append(SystemMessage(content=row.content))
        return messages
    except Exception as exc:
        log.error("get_history_failed", error=str(exc))
        return []
    finally:
        session.close()


def get_message_count(session_id: str) -> int:
    """Count messages in a session (for summarisation trigger)."""
    session = get_session()
    try:
        return session.query(Conversation).filter(Conversation.session_id == session_id).count()
    finally:
        session.close()


def get_all_sessions() -> List[str]:
    """Return distinct session IDs."""
    session = get_session()
    try:
        rows = session.query(Conversation.session_id).distinct().all()
        return [r[0] for r in rows]
    finally:
        session.close()


def search_conversations(query: str, limit: int = 10) -> List[dict]:
    """Simple text search across conversation content."""
    session = get_session()
    try:
        rows = (
            session.query(Conversation)
            .filter(Conversation.content.ilike(f"%{query}%"))
            .order_by(Conversation.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "session_id": r.session_id,
                "role": r.role,
                "content": r.content[:200],
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in rows
        ]
    except Exception as exc:
        log.error("search_conversations_failed", error=str(exc))
        return []
    finally:
        session.close()
