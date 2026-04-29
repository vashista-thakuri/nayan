"""Shared test fixtures."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolate_env(tmp_path, monkeypatch):
    """Ensure tests don't touch real databases or services."""
    monkeypatch.setenv("DATABRICKS_HOST", "")
    monkeypatch.setenv("DATABRICKS_TOKEN", "")
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "")
    monkeypatch.setenv("TWILIO_PHONE_NUMBER", "")
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "")
    monkeypatch.setenv("GOOGLE_PROJECT_ID", "")
    monkeypatch.setenv("NEWSAPI_KEY", "")
    monkeypatch.setenv("SEARCHAPI_API_KEY", "")
    monkeypatch.setenv("ELEVEN_API_KEY", "")
    monkeypatch.setenv("VOICE_ID", "")


@pytest.fixture
def test_db(tmp_path):
    """Create an in-memory test database and initialise it."""
    from nayan.db.models import init_db

    db_url = f"sqlite:///{tmp_path / 'test.db'}"
    init_db(db_url)
    return db_url


@pytest.fixture
def test_chroma(tmp_path):
    """Create a temporary ChromaDB directory."""
    chroma_dir = tmp_path / "chroma"
    chroma_dir.mkdir()
    return str(chroma_dir)
