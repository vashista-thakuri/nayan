"""Tests for the configuration system."""

from __future__ import annotations

import os


def test_settings_loads(monkeypatch, tmp_path):
    """Settings should load with defaults when no env vars are set."""
    from nayan.config import Settings

    settings = Settings(data_dir=tmp_path / ".nayan_test")
    assert settings.app_name == "Nayan"
    assert settings.timezone == "Asia/Kolkata"
    assert settings.ollama_configured is True
    assert settings.twilio_configured is False
    assert settings.db_path is not None
    assert settings.chroma_path is not None


def test_settings_paths_created(monkeypatch, tmp_path):
    """Data directory and chromadb directory should be auto-created."""
    from nayan.config import Settings

    data_dir = tmp_path / "nayan_data"
    settings = Settings(data_dir=data_dir)
    assert data_dir.exists()
    assert settings.chroma_path.exists()


def test_db_url(monkeypatch, tmp_path):
    """db_url should be a valid SQLite URL."""
    from nayan.config import Settings

    settings = Settings(data_dir=tmp_path / ".nayan_test")
    assert settings.db_url.startswith("sqlite:///")
