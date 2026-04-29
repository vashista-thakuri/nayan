"""Document ingestion pipeline: file → chunks → embeddings → ChromaDB."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Optional

from nayan.db.models import IngestedDocument, get_session
from nayan.observability.logging import get_logger
from nayan.rag.chunking import chunk_code, chunk_markdown, chunk_text

log = get_logger(__name__)

_collection = None
_embed_fn = None


def init_rag_store(chroma_path: str, embedding_model: str = "all-MiniLM-L6-v2") -> None:
    """Initialise the RAG-specific ChromaDB collection."""
    global _collection, _embed_fn
    try:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        from chromadb.utils import embedding_functions

        client = chromadb.PersistentClient(
            path=str(chroma_path),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        _embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=embedding_model,
        )
        _collection = client.get_or_create_collection(
            name="nayan_documents",
            embedding_function=_embed_fn,
            metadata={"hnsw:space": "cosine"},
        )
        log.info("rag_store_initialised", count=_collection.count())
    except Exception as exc:
        log.error("rag_store_init_failed", error=str(exc))


def ingest_file(file_path: str) -> str:
    """Ingest a file into the RAG store.  Returns status message."""
    if _collection is None:
        return "Error: RAG store not initialised."

    path = Path(file_path)
    if not path.exists():
        return f"Error: File not found: {file_path}"

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return f"Error reading file: {exc}"

    # Check for duplicate
    file_hash = hashlib.sha256(content.encode()).hexdigest()
    db = get_session()
    try:
        existing = db.query(IngestedDocument).filter(IngestedDocument.file_hash == file_hash).first()
        if existing:
            return f"File already ingested: {existing.filename} ({existing.chunk_count} chunks)"
    finally:
        db.close()

    # Choose chunking strategy
    suffix = path.suffix.lower()
    if suffix in (".py", ".js", ".ts", ".java", ".go", ".rs", ".c", ".cpp"):
        chunks = chunk_code(content)
    elif suffix in (".md", ".markdown"):
        chunks = chunk_markdown(content)
    else:
        chunks = chunk_text(content)

    if not chunks:
        return "No content to ingest after chunking."

    # Store in ChromaDB
    import uuid

    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"source": str(path), "chunk_index": i, "filename": path.name} for i in range(len(chunks))]
    _collection.add(documents=chunks, ids=ids, metadatas=metadatas)

    # Record in DB
    db = get_session()
    try:
        doc = IngestedDocument(filename=str(path), file_hash=file_hash, chunk_count=len(chunks))
        db.add(doc)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

    log.info("file_ingested", file=str(path), chunks=len(chunks))
    return f"Ingested {path.name}: {len(chunks)} chunks indexed."


def query_documents(query: str, top_k: int = 5) -> list[dict]:
    """Semantic search over ingested documents."""
    if _collection is None:
        return []
    try:
        results = _collection.query(query_texts=[query], n_results=top_k)
        docs = results.get("documents", [[]])[0]
        ids = results.get("ids", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        return [
            {
                "id": ids[i],
                "text": docs[i],
                "distance": distances[i],
                "source": metadatas[i].get("source", ""),
                "filename": metadatas[i].get("filename", ""),
            }
            for i in range(len(docs))
        ]
    except Exception as exc:
        log.error("rag_query_failed", error=str(exc))
        return []


def list_ingested_documents() -> list[dict]:
    """Return all ingested documents from the DB."""
    db = get_session()
    try:
        docs = db.query(IngestedDocument).order_by(IngestedDocument.ingested_at.desc()).all()
        return [
            {
                "filename": d.filename,
                "chunk_count": d.chunk_count,
                "ingested_at": d.ingested_at.isoformat() if d.ingested_at else "",
            }
            for d in docs
        ]
    finally:
        db.close()


def document_count() -> int:
    """Total chunks in the RAG collection."""
    if _collection is None:
        return 0
    return _collection.count()
