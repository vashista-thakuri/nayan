"""Health endpoint — GET /health."""

from __future__ import annotations

from fastapi import APIRouter

from nayan.config import get_settings
from nayan.memory.vector_store import memory_count
from nayan.rag.ingestion import document_count

router = APIRouter()


@router.get("")
async def health():
    """System health check."""
    settings = get_settings()
    return {
        "status": "ok",
        "services": {
            "ollama": settings.ollama_configured,
            "twilio": settings.twilio_configured,
            "google_calendar": settings.google_calendar_configured,
            "newsapi": settings.newsapi_configured,
            "searchapi": settings.searchapi_configured,
        },
        "storage": {
            "memories": memory_count(),
            "document_chunks": document_count(),
        },
    }
