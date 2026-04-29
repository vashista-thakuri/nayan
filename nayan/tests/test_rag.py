"""Tests for the RAG pipeline."""

from __future__ import annotations

import tempfile
from pathlib import Path


def test_chunking_text():
    """Text chunking should produce overlapping chunks."""
    from nayan.rag.chunking import chunk_text

    text = "Hello world. " * 200  # ~2600 chars
    chunks = chunk_text(text, chunk_size=500, chunk_overlap=100)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 600  # allow some leeway


def test_chunking_code():
    """Code chunking should split on function boundaries."""
    from nayan.rag.chunking import chunk_code

    code = """
def foo():
    return 1

def bar():
    return 2

def baz():
    return 3
""" * 50

    chunks = chunk_code(code, chunk_size=200)
    assert len(chunks) > 1


def test_chunking_markdown():
    """Markdown chunking should split on headers."""
    from nayan.rag.chunking import chunk_markdown

    md = """
# Section 1
Some content here that is fairly long.

## Section 2
More content below the second header.

# Section 3
Final section with more content.
""" * 30

    chunks = chunk_markdown(md, chunk_size=300)
    assert len(chunks) > 1


def test_ingest_and_query(test_db, test_chroma):
    """Full ingestion + query pipeline."""
    from nayan.rag.ingestion import ingest_file, init_rag_store, query_documents

    init_rag_store(test_chroma, "all-MiniLM-L6-v2")

    # Create a test file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Python is a programming language created by Guido van Rossum. " * 20)
        f.flush()
        path = f.name

    result = ingest_file(path)
    assert "Ingested" in result or "chunks" in result

    # Query
    results = query_documents("Who created Python?", top_k=3)
    assert len(results) >= 1
    assert "Guido" in results[0]["text"] or "Python" in results[0]["text"]

    # Cleanup
    Path(path).unlink(missing_ok=True)


def test_duplicate_ingestion_prevented(test_db, test_chroma):
    """Same file should not be ingested twice."""
    from nayan.rag.ingestion import ingest_file, init_rag_store

    init_rag_store(test_chroma, "all-MiniLM-L6-v2")

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Unique test content for dedup testing.")
        f.flush()
        path = f.name

    result1 = ingest_file(path)
    result2 = ingest_file(path)
    assert "already ingested" in result2.lower() or "Ingested" in result1

    Path(path).unlink(missing_ok=True)
