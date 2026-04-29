"""Centralized configuration via Pydantic Settings.

All environment variables are validated at startup with clear error messages.
Usage:
    from nayan.config import get_settings
    settings = get_settings()
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# ---------------------------------------------------------------------------
# Resolve .env path: look in project root (parent of nayan/ package directory)
# ---------------------------------------------------------------------------
_PACKAGE_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _PACKAGE_DIR.parent
_ENV_FILE = _PROJECT_ROOT / ".env"

# Default data directory: ~/.nayan
_DEFAULT_DATA_DIR = Path.home() / ".nayan"


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── General ──────────────────────────────────────────────────────────
    app_name: str = "Nayan"
    debug: bool = False
    data_dir: Path = _DEFAULT_DATA_DIR
    timezone: str = "Asia/Kolkata"
    log_level: str = "INFO"

    # ── LLM / Ollama ─────────────────────────────────────────────────────
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    llm_model: str = Field(default="llama3.2", alias="OLLAMA_MODEL")
    llm_temperature: float = 0.7
    llm_max_tokens: int = 4096

    # ── Twilio ───────────────────────────────────────────────────────────
    twilio_account_sid: Optional[str] = Field(default=None, alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: Optional[str] = Field(default=None, alias="TWILIO_AUTH_TOKEN")
    twilio_phone_number: Optional[str] = Field(default=None, alias="TWILIO_PHONE_NUMBER")

    # ── Google Calendar ──────────────────────────────────────────────────
    google_client_id: Optional[str] = Field(default=None, alias="GOOGLE_CLIENT_ID")
    google_client_secret: Optional[str] = Field(default=None, alias="GOOGLE_CLIENT_SECRET")
    google_project_id: Optional[str] = Field(default=None, alias="GOOGLE_PROJECT_ID")

    # ── NewsAPI ──────────────────────────────────────────────────────────
    newsapi_key: Optional[str] = Field(default=None, alias="NEWSAPI_KEY")
    newsapi_endpoint: str = "https://newsapi.org/v2/everything"

    # ── SearchAPI ────────────────────────────────────────────────────────
    searchapi_key: Optional[str] = Field(default=None, alias="SEARCHAPI_API_KEY")
    searchapi_endpoint: str = "https://www.searchapi.io/api/v1/search"

    # ── TTS ──────────────────────────────────────────────────────────────
    tts_provider: str = "none"  # "elevenlabs" | "none"
    eleven_api_key: Optional[str] = Field(default=None, alias="ELEVEN_API_KEY")
    eleven_voice_id: Optional[str] = Field(default=None, alias="VOICE_ID")

    # ── Database ─────────────────────────────────────────────────────────
    db_path: Optional[Path] = None  # defaults to data_dir / "nayan.db"

    # ── ChromaDB (Vector Store) ──────────────────────────────────────────
    chroma_path: Optional[Path] = None  # defaults to data_dir / "chromadb"
    embedding_model: str = "all-MiniLM-L6-v2"

    # ── Scheduler ────────────────────────────────────────────────────────
    scheduler_enabled: bool = True

    # ── FastAPI ──────────────────────────────────────────────────────────
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    api_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"

    # ── IoT ──────────────────────────────────────────────────────────────
    iot_provider: str = "mock"  # "homeassistant" | "alexa" | "mock"
    homeassistant_url: Optional[str] = Field(default=None, alias="HOMEASSISTANT_URL")
    homeassistant_token: Optional[str] = Field(default=None, alias="HOMEASSISTANT_TOKEN")

    # ── Agent Limits ─────────────────────────────────────────────────────
    agent_model_call_limit: int = 50
    agent_tool_call_limit: int = 30
    agent_tool_retry_max: int = 3

    # ── Conversation ─────────────────────────────────────────────────────
    conversation_window_size: int = 20  # messages loaded as context
    summarize_after_messages: int = 50  # trigger compaction

    # ── Validators ───────────────────────────────────────────────────────
    @model_validator(mode="after")
    def _resolve_paths(self) -> "Settings":
        """Ensure data_dir exists and resolve dependent defaults."""
        self.data_dir.mkdir(parents=True, exist_ok=True)

        if self.db_path is None:
            self.db_path = self.data_dir / "nayan.db"

        if self.chroma_path is None:
            self.chroma_path = self.data_dir / "chromadb"
        self.chroma_path.mkdir(parents=True, exist_ok=True)

        return self

    # ── Helpers ──────────────────────────────────────────────────────────
    @property
    def twilio_configured(self) -> bool:
        return bool(self.twilio_account_sid and self.twilio_auth_token and self.twilio_phone_number)

    @property
    def google_calendar_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret and self.google_project_id)

    @property
    def newsapi_configured(self) -> bool:
        return bool(self.newsapi_key)

    @property
    def searchapi_configured(self) -> bool:
        return bool(self.searchapi_key)

    @property
    def elevenlabs_configured(self) -> bool:
        return bool(self.eleven_api_key and self.eleven_voice_id)

    @property
    def ollama_configured(self) -> bool:
        return bool(self.ollama_base_url and self.llm_model)

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"


@lru_cache()
def get_settings() -> Settings:
    """Return the singleton Settings instance (cached)."""
    return Settings()
