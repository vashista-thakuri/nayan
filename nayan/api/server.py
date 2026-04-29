"""FastAPI application factory."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from nayan.config import get_settings
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# Path to built frontend assets
_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup / shutdown lifecycle."""
    from nayan.config import get_settings

    settings = get_settings()
    log.info("api_starting", host=settings.api_host, port=settings.api_port)

    # Initialise subsystems
    _bootstrap(settings)

    yield

    # Shutdown
    from nayan.scheduler.manager import shutdown_scheduler

    shutdown_scheduler()
    log.info("api_shutdown")


def _bootstrap(settings):
    """Initialise all subsystems from config."""
    from nayan.db.models import init_db
    from nayan.memory.vector_store import init_vector_store
    from nayan.rag.ingestion import init_rag_store

    # Database
    init_db(settings.db_url)

    # Vector stores
    init_vector_store(str(settings.chroma_path), settings.embedding_model)
    init_rag_store(str(settings.chroma_path), settings.embedding_model)

    # External services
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

        init_calendar(settings.google_client_id, settings.google_client_secret, settings.google_project_id, settings.timezone)

    # TTS
    from nayan.services.tts.engine import init_tts

    tts_kwargs = {}
    if settings.tts_provider == "elevenlabs" and settings.elevenlabs_configured:
        tts_kwargs = {"api_key": settings.eleven_api_key, "voice_id": settings.eleven_voice_id}
    init_tts(settings.tts_provider, **tts_kwargs)

    # Scheduler
    if settings.scheduler_enabled:
        from nayan.scheduler.manager import init_scheduler, start_scheduler

        init_scheduler(settings.db_url)
        start_scheduler()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Nayan AI Assistant",
        version="2.0.0",
        description="Production-grade personal AI assistant API",
        lifespan=lifespan,
    )

    # CORS
    origins = [o.strip() for o in settings.api_cors_origins.split(",")]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount routes
    from nayan.api.routes.chat import router as chat_router
    from nayan.api.routes.dashboard import router as dashboard_router
    from nayan.api.routes.health import router as health_router
    from nayan.api.routes.memory import router as memory_router
    from nayan.api.routes.tools import router as tools_router

    app.include_router(health_router, prefix="/health", tags=["health"])
    app.include_router(chat_router, prefix="/chat", tags=["chat"])
    app.include_router(memory_router, prefix="/memory", tags=["memory"])
    app.include_router(tools_router, prefix="/tools", tags=["tools"])
    app.include_router(dashboard_router, prefix="/dashboard", tags=["dashboard"])

    @app.get("/", tags=["root"])
    async def root():
        """Serve frontend index.html if available, otherwise return API info."""
        index_path = _STATIC_DIR / "index.html"
        if index_path.exists():
            return FileResponse(index_path)
        return {
            "name": "Nayan AI Assistant",
            "version": "2.0.0",
            "docs": "/docs",
            "endpoints": ["/health/", "/chat/", "/memory/", "/tools/"],
        }

    # Mount static frontend assets (must be AFTER api routes)
    if _STATIC_DIR.exists():
        app.mount("/assets", StaticFiles(directory=_STATIC_DIR / "assets"), name="static-assets")

        # Catch-all for SPA client-side routing
        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            """Serve index.html for any unmatched route (SPA fallback)."""
            file_path = _STATIC_DIR / full_path
            if file_path.exists() and file_path.is_file():
                return FileResponse(file_path)
            return FileResponse(_STATIC_DIR / "index.html")

    return app
