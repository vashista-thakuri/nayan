"""Text chunking strategies for the RAG pipeline."""

from __future__ import annotations

import re
from typing import List


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    separator: str = "\n\n",
) -> List[str]:
    """Split text into overlapping chunks.

    Uses a recursive strategy: try double-newline first, then single-newline,
    then sentence boundary, then hard character split.
    """
    if len(text) <= chunk_size:
        return [text.strip()] if text.strip() else []

    separators = ["\n\n", "\n", ". ", " "]
    return _recursive_split(text, separators, chunk_size, chunk_overlap)


def chunk_code(source: str, chunk_size: int = 1200, chunk_overlap: int = 200) -> List[str]:
    """Split source code on function/class boundaries."""
    # Split on top-level def/class
    pattern = r"(?=\n(?:def |class |async def ))"
    parts = re.split(pattern, source)
    chunks: List[str] = []
    buffer = ""
    for part in parts:
        if len(buffer) + len(part) > chunk_size and buffer:
            chunks.append(buffer.strip())
            # overlap: keep tail of previous chunk
            buffer = buffer[-chunk_overlap:] if len(buffer) > chunk_overlap else buffer
        buffer += part
    if buffer.strip():
        chunks.append(buffer.strip())
    return chunks


def chunk_markdown(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[str]:
    """Split markdown on header boundaries."""
    pattern = r"(?=\n#{1,3} )"
    sections = re.split(pattern, text)
    chunks: List[str] = []
    buffer = ""
    for section in sections:
        if len(buffer) + len(section) > chunk_size and buffer:
            chunks.append(buffer.strip())
            buffer = buffer[-chunk_overlap:] if len(buffer) > chunk_overlap else buffer
        buffer += section
    if buffer.strip():
        chunks.append(buffer.strip())
    return chunks


def _recursive_split(
    text: str, separators: List[str], chunk_size: int, chunk_overlap: int
) -> List[str]:
    """Recursively split using the first separator that works."""
    if not text.strip():
        return []

    sep = separators[0] if separators else ""
    parts = text.split(sep) if sep else [text[i : i + chunk_size] for i in range(0, len(text), chunk_size - chunk_overlap)]

    chunks: List[str] = []
    current = ""

    for part in parts:
        candidate = current + sep + part if current else part
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current.strip():
                chunks.append(current.strip())
            # If the single part is too big, recurse with next separator
            if len(part) > chunk_size and len(separators) > 1:
                sub_chunks = _recursive_split(part, separators[1:], chunk_size, chunk_overlap)
                chunks.extend(sub_chunks)
                current = ""
            else:
                current = part

    if current.strip():
        chunks.append(current.strip())

    return chunks
