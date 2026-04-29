"""SearchAPI.io web search client with caching."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import httpx

from nayan.observability.logging import get_logger

log = get_logger(__name__)

_api_key: Optional[str] = None
_endpoint: str = "https://www.searchapi.io/api/v1/search"
_CACHE_TTL = 300  # 5 minutes
_CACHE_MAX_SIZE = 128  # Max entries before eviction
_cache: Dict[str, Any] = {}


def init_search(api_key: str, endpoint: str | None = None) -> None:
    global _api_key, _endpoint
    _api_key = api_key
    if endpoint:
        _endpoint = endpoint
    log.info("search_service_initialised")


def web_search(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """Perform a web search.  Returns list of result dicts."""
    if not _api_key:
        return []

    key = f"{query}::{max_results}"
    cached = _cache.get(key)
    if cached and (time.time() - cached["ts"]) < _CACHE_TTL:
        return cached["data"]

    # Evict oldest entries if cache is too large
    if len(_cache) >= _CACHE_MAX_SIZE:
        oldest_key = min(_cache, key=lambda k: _cache[k]["ts"])
        del _cache[oldest_key]

    try:
        params = {
            "engine": "google",
            "q": query,
            "num": max_results,
            "api_key": _api_key,
        }
        resp = httpx.get(_endpoint, params=params, timeout=15)
        resp.raise_for_status()
        results = resp.json().get("organic_results", [])
        _cache[key] = {"data": results, "ts": time.time()}
        log.info("web_search_done", query=query, count=len(results))
        return results
    except Exception as exc:
        log.error("web_search_failed", query=query, error=str(exc))
        return []
