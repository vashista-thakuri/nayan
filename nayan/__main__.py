"""Nayan AI Assistant — unified entry point.

Usage:
    python -m nayan              # CLI mode (text)
    python -m nayan --voice      # CLI mode (voice)
    python -m nayan --api        # FastAPI server
    python -m nayan --api --port 9000
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

# Load .env into os.environ EARLY — before any SDK reads credentials
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _bootstrap():
    """Initialise all subsystems from settings."""
    import os

    from nayan.config import get_settings
    from nayan.db.models import init_db
    from nayan.memory.vector_store import init_vector_store
    from nayan.observability.logging import setup_logging
    from nayan.rag.ingestion import init_rag_store

    settings = get_settings()
    setup_logging(level=settings.log_level, json_output=not sys.stderr.isatty())

    # Ollama doesn't need env-exported credentials; base_url is used directly

    # Database
    init_db(settings.db_url)

    # Vector stores
    init_vector_store(str(settings.chroma_path), settings.embedding_model)
    init_rag_store(str(settings.chroma_path), settings.embedding_model)

    # Services
    if settings.twilio_configured:
        from nayan.services.twilio_service import init_twilio

        init_twilio(settings.twilio_account_sid, settings.twilio_auth_token, settings.twilio_phone_number)

    if settings.newsapi_configured:
        from nayan.services.news_service import init_news

        init_news(settings.newsapi_key, settings.newsapi_endpoint)

    if settings.searchapi_configured:
        from nayan.services.search_service import init_search

        init_search(settings.searchapi_key, settings.searchapi_endpoint)

    if settings.google_calendar_configured:
        from nayan.services.google.calendar import init_calendar

        init_calendar(
            settings.google_client_id, settings.google_client_secret, settings.google_project_id, settings.timezone
        )

    # TTS
    from nayan.services.tts.engine import init_tts

    tts_kwargs = {}
    if settings.tts_provider == "elevenlabs" and settings.elevenlabs_configured:
        tts_kwargs = {"api_key": settings.eleven_api_key, "voice_id": settings.eleven_voice_id}
    init_tts(settings.tts_provider, **tts_kwargs)

    # Scheduler — only init here; start inside the async context (needs event loop)
    if settings.scheduler_enabled:
        from nayan.scheduler.manager import init_scheduler

        init_scheduler(settings.db_url)

    return settings


def main():
    parser = argparse.ArgumentParser(description="Nayan AI Assistant")
    parser.add_argument("--api", action="store_true", help="Start FastAPI server")
    parser.add_argument("--host", default=None, help="API host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=None, help="API port (default: 8000)")
    parser.add_argument("--voice", "-v", action="store_true", help="Enable voice input")
    args = parser.parse_args()

    if args.api:
        # API mode — let FastAPI lifespan handle bootstrap
        import uvicorn

        from nayan.api.server import create_app
        from nayan.config import get_settings
        from nayan.observability.logging import setup_logging

        settings = get_settings()
        setup_logging(level=settings.log_level)

        host = args.host or settings.api_host
        port = args.port or settings.api_port

        app = create_app()
        uvicorn.run(app, host=host, port=port, log_level="info")
    else:
        # CLI mode
        settings = _bootstrap()

        # Pass voice flag through sys.argv for CLI to pick up
        if args.voice and "--voice" not in sys.argv:
            sys.argv.append("--voice")

        from nayan.io.cli import run_cli

        asyncio.run(run_cli(settings))


if __name__ == "__main__":
    main()
