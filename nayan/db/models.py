"""Database models and engine management (SQLAlchemy 2.0 + SQLite)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Shared declarative base for all models."""


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class Conversation(Base):
    """Stores every message exchange for history / summarization."""

    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), index=True, nullable=False)
    role = Column(String(16), nullable=False)  # "user" | "assistant" | "system" | "summary"
    content = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Contact(Base):
    """Persistent contact directory (replaces 3× hardcoded dicts)."""

    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), unique=True, nullable=False)
    phone = Column(String(32))
    email = Column(String(256))
    relationship = Column(String(64))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class UserPreference(Base):
    """Key-value store for personalisation data."""

    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(128), unique=True, nullable=False)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class ToolExecution(Base):
    """Audit log for every tool invocation."""

    __tablename__ = "tool_executions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tool_name = Column(String(128), nullable=False, index=True)
    input_json = Column(Text)
    output_json = Column(Text)
    duration_ms = Column(Float, default=0.0)
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class IngestedDocument(Base):
    """Tracks files that have been ingested into the RAG pipeline."""

    __tablename__ = "ingested_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(512), nullable=False)
    file_hash = Column(String(64), nullable=False, unique=True)
    chunk_count = Column(Integer, default=0)
    ingested_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Note(Base):
    """Personal notes / second brain entries."""

    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(256), nullable=False)
    content = Column(Text, nullable=False)
    tags = Column(String(512), default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


# ---------------------------------------------------------------------------
# Engine / Session Factory
# ---------------------------------------------------------------------------

_engine = None
_SessionLocal: Optional[sessionmaker] = None


def init_db(db_url: str) -> None:
    """Create the engine, bind the session, and create all tables."""
    global _engine, _SessionLocal
    _engine = create_engine(db_url, echo=False, future=True)
    _SessionLocal = sessionmaker(bind=_engine, class_=Session, expire_on_commit=False)
    Base.metadata.create_all(_engine)


def get_session() -> Session:
    """Return a new DB session.  Caller is responsible for closing."""
    if _SessionLocal is None:
        raise RuntimeError("Database not initialised. Call init_db() first.")
    return _SessionLocal()


def get_engine():
    """Return the current SQLAlchemy engine."""
    return _engine
