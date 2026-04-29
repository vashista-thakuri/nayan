"""RAG tools — ingest documents and query the knowledge base."""

from __future__ import annotations

from langchain_core.tools import tool

from nayan.rag.ingestion import ingest_file, list_ingested_documents
from nayan.rag.retriever import hybrid_search


@tool
def ingest_document(file_path: str) -> str:
    """Ingest a document into the knowledge base for later querying.

    Supports text, markdown, code files (Python, JS, etc.).
    The file is split into chunks, embedded, and stored for semantic search.

    Args:
        file_path: Absolute or relative path to the file to ingest.
    """
    return ingest_file(file_path)


@tool
def query_knowledge(query: str, top_k: int = 5) -> str:
    """Search the knowledge base for information from ingested documents.

    Uses hybrid search (semantic + keyword) for best results.

    Args:
        query: Natural language question or search terms.
        top_k: Max results (default 5).
    """
    results = hybrid_search(query, top_k=top_k)
    if not results:
        return f"No relevant documents found for '{query}'. Try ingesting some documents first."
    lines = []
    for r in results:
        source = r.get("filename", r.get("source", "unknown"))
        text_preview = r["text"][:300].replace("\n", " ")
        lines.append(f"📄 [{source}]\n   {text_preview}")
    return f"📚 Knowledge Base Results ({len(results)}):\n\n" + "\n\n".join(lines)


@tool
def list_documents() -> str:
    """List all documents that have been ingested into the knowledge base."""
    docs = list_ingested_documents()
    if not docs:
        return "No documents ingested yet. Use ingest_document to add some."
    lines = [f"- {d['filename']} ({d['chunk_count']} chunks, ingested {d['ingested_at'][:10]})" for d in docs]
    return f"📚 Ingested Documents ({len(docs)}):\n" + "\n".join(lines)


TOOLS = [ingest_document, query_knowledge, list_documents]
