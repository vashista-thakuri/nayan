"""NewsAPI.org client with response caching."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import httpx

from nayan.observability.logging import get_logger

log = get_logger(__name__)

_api_key: Optional[str] = None
_endpoint: str = "https://newsapi.org/v2/everything"
_CACHE_TTL = 300  # 5 minutes
_CACHE_MAX_SIZE = 128  # Max entries before eviction
_cache: Dict[str, Any] = {}


def init_news(api_key: str, endpoint: str | None = None) -> None:
    global _api_key, _endpoint
    _api_key = api_key
    if endpoint:
        _endpoint = endpoint
    log.info("news_service_initialised")


def _cache_key(query: str, max_articles: int) -> str:
    return f"{query}::{max_articles}"


def search_news(query: str, max_articles: int = 5) -> List[Dict[str, Any]]:
    """Fetch news articles. Returns raw article dicts or empty list."""
    if not _api_key:
        return []

    key = _cache_key(query, max_articles)
    cached = _cache.get(key)
    if cached and (time.time() - cached["ts"]) < _CACHE_TTL:
        return cached["data"]

    # Evict oldest entries if cache is too large
    if len(_cache) >= _CACHE_MAX_SIZE:
        oldest_key = min(_cache, key=lambda k: _cache[k]["ts"])
        del _cache[oldest_key]

    try:
        params = {
            "q": query,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": max_articles,
        }
        headers = {"X-Api-Key": _api_key}
        resp = httpx.get(_endpoint, headers=headers, params=params, timeout=10)
        resp.raise_for_status()
        articles = resp.json().get("articles", [])
        _cache[key] = {"data": articles, "ts": time.time()}
        log.info("news_fetched", query=query, count=len(articles))
        return articles
    except Exception as exc:
        log.error("news_fetch_failed", query=query, error=str(exc))
        return []
