"""Hybrid retriever: vector (ChromaDB) + keyword (BM25) with rank fusion."""

from __future__ import annotations

from typing import Any, Dict, List

from nayan.observability.logging import get_logger
from nayan.rag.ingestion import query_documents

log = get_logger(__name__)


def hybrid_search(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Combine semantic search with BM25 keyword matching.

    Falls back to pure semantic search if BM25 dependencies are unavailable.
    """
    semantic_results = query_documents(query, top_k=top_k * 2)

    try:
        from rank_bm25 import BM25Okapi

        if not semantic_results:
            return []

        # Build BM25 index from the semantic results
        corpus = [r["text"] for r in semantic_results]
        tokenized = [doc.lower().split() for doc in corpus]
        bm25 = BM25Okapi(tokenized)
        bm25_scores = bm25.get_scores(query.lower().split())

        # Reciprocal rank fusion
        scored: List[Dict[str, Any]] = []
        for i, result in enumerate(semantic_results):
            sem_rank = i + 1
            bm25_rank = sorted(range(len(bm25_scores)), key=lambda x: -bm25_scores[x]).index(i) + 1
            rrf_score = 1 / (60 + sem_rank) + 1 / (60 + bm25_rank)
            scored.append({**result, "rrf_score": rrf_score})

        scored.sort(key=lambda x: x["rrf_score"], reverse=True)
        return scored[:top_k]

    except ImportError:
        log.debug("rank_bm25_not_available, falling_back_to_semantic")
        return semantic_results[:top_k]
    except Exception as exc:
        log.warning("hybrid_search_fallback", error=str(exc))
        return semantic_results[:top_k]
