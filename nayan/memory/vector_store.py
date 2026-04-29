"""Long-term semantic memory via ChromaDB.

Provides store / search / delete operations for facts, notes,
and any text the user explicitly asks the assistant to remember.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from nayan.observability.logging import get_logger

log = get_logger(__name__)

_collection = None
_embed_fn = None


def init_vector_store(chroma_path: str, embedding_model: str = "all-MiniLM-L6-v2") -> None:
    """Initialise ChromaDB client and create/open the memory collection."""
    global _collection, _embed_fn
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        client = chromadb.PersistentClient(
            path=str(chroma_path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )

        # Use sentence-transformers embedding function
        from chromadb.utils import embedding_functions

        _embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=embedding_model,
        )

        _collection = client.get_or_create_collection(
            name="nayan_memory",
            embedding_function=_embed_fn,
            metadata={"hnsw:space": "cosine"},
        )
        log.info("vector_store_initialised", path=str(chroma_path), collection_count=_collection.count())
    except Exception as exc:
        log.error("vector_store_init_failed", error=str(exc))


def store_memory(text: str, metadata: Optional[Dict[str, Any]] = None) -> str:
    """Embed and persist a piece of text.  Returns the document ID."""
    if _collection is None:
        raise RuntimeError("Vector store not initialised.")
    doc_id = str(uuid.uuid4())
    _collection.add(documents=[text], ids=[doc_id], metadatas=[metadata or {}])
    log.info("memory_stored", doc_id=doc_id, length=len(text))
    return doc_id


def search_memory(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """Semantic similarity search over stored memories."""
    if _collection is None:
        return []
    try:
        results = _collection.query(query_texts=[query], n_results=top_k)
        docs = results.get("documents", [[]])[0]
        ids = results.get("ids", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        return [
            {"id": ids[i], "text": docs[i], "distance": distances[i], "metadata": metadatas[i]}
            for i in range(len(docs))
        ]
    except Exception as exc:
        log.error("memory_search_failed", error=str(exc))
        return []


def delete_memory(doc_id: str) -> bool:
    """Delete a specific memory by ID."""
    if _collection is None:
        return False
    try:
        _collection.delete(ids=[doc_id])
        log.info("memory_deleted", doc_id=doc_id)
        return True
    except Exception as exc:
        log.error("memory_delete_failed", error=str(exc))
        return False


def memory_count() -> int:
    """Return total number of stored memories."""
    if _collection is None:
        return 0
    return _collection.count()
