"""Tests for the memory subsystem (vector store + personalisation)."""

from __future__ import annotations


def test_vector_store_crud(test_chroma):
    """Store, search, and delete memories."""
    from nayan.memory.vector_store import (
        delete_memory,
        init_vector_store,
        memory_count,
        search_memory,
        store_memory,
    )

    init_vector_store(test_chroma, "all-MiniLM-L6-v2")

    # Store
    doc_id = store_memory("The capital of France is Paris", metadata={"category": "fact"})
    assert doc_id
    assert memory_count() >= 1

    # Search
    results = search_memory("capital of France", top_k=3)
    assert len(results) >= 1
    assert "Paris" in results[0]["text"]

    # Delete
    assert delete_memory(doc_id)


def test_personalization(test_db):
    """Store and retrieve user preferences."""
    from nayan.memory.personalization import get_all_preferences, get_preference, set_preference

    set_preference("timezone", "IST")
    set_preference("language", "English")

    assert get_preference("timezone") == "IST"
    assert get_preference("language") == "English"
    assert get_preference("nonexistent") is None

    prefs = get_all_preferences()
    assert len(prefs) == 2


def test_summarizer_skips_short_sessions(test_db):
    """Summariser should not run when message count is below threshold."""
    from nayan.memory.conversation import save_message
    from nayan.memory.summarizer import summarize_session

    for i in range(10):
        save_message("short-session", "user", f"Message {i}")

    result = summarize_session("short-session", threshold=50)
    assert result is False  # Not enough messages
