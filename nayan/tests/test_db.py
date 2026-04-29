"""Tests for database models and operations."""

from __future__ import annotations


def test_init_db_creates_tables(test_db):
    """All tables should exist after init_db."""
    from nayan.db.models import get_engine

    engine = get_engine()
    from sqlalchemy import inspect

    inspector = inspect(engine)
    tables = inspector.get_table_names()
    assert "conversations" in tables
    assert "contacts" in tables
    assert "user_preferences" in tables
    assert "tool_executions" in tables
    assert "ingested_documents" in tables


def test_conversation_crud(test_db):
    """Should be able to save and retrieve conversations."""
    from nayan.memory.conversation import get_history, save_message

    session_id = "test-session-001"
    save_message(session_id, "user", "Hello Nayan")
    save_message(session_id, "assistant", "Hello! How can I help?")

    history = get_history(session_id, limit=10)
    assert len(history) == 2
    assert history[0].content == "Hello Nayan"
    assert history[1].content == "Hello! How can I help?"


def test_conversation_search(test_db):
    """Should find conversations by text search."""
    from nayan.memory.conversation import save_message, search_conversations

    save_message("s1", "user", "I love Python programming")
    save_message("s1", "assistant", "Python is great for AI")
    save_message("s2", "user", "What's the weather?")

    results = search_conversations("Python")
    assert len(results) == 2
    assert any("Python" in r["content"] for r in results)


def test_contact_model(test_db):
    """Should persist contacts to database."""
    from nayan.db.models import Contact, get_session

    session = get_session()
    session.add(Contact(name="TestUser", phone="+1234567890", relationship="test"))
    session.commit()

    found = session.query(Contact).filter(Contact.name == "TestUser").first()
    assert found is not None
    assert found.phone == "+1234567890"
    session.close()
