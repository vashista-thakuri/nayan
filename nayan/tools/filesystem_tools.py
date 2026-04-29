"""File system tools — read, write, list, and search local files.

Operations are sandboxed to the user's home directory and configured
data directories for safety.
"""

from __future__ import annotations

import os
from pathlib import Path

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# Allowed base directories for file operations
_SAFE_BASES = [
    Path.home(),
]


def _is_safe_path(path: str) -> bool:
    """Verify the path is under an allowed directory."""
    resolved = Path(path).resolve()
    return any(resolved.is_relative_to(base) for base in _SAFE_BASES)


@tool
def read_local_file(path: str, max_lines: int = 200) -> str:
    """Read the contents of a local file.

    Args:
        path: Absolute or relative path to the file (~/ is expanded).
        max_lines: Maximum number of lines to return (default 200).
    """
    expanded = Path(path).expanduser().resolve()

    if not _is_safe_path(str(expanded)):
        return f"❌ Access denied: path must be under your home directory."

    if not expanded.exists():
        return f"❌ File not found: {expanded}"

    if not expanded.is_file():
        return f"❌ Not a file: {expanded}"

    # Check file size (skip binary/huge files)
    size = expanded.stat().st_size
    if size > 1_000_000:  # 1MB limit
        return f"⚠️ File is {size/1024:.0f}KB — too large for inline display. Use search_files for specific content."

    try:
        content = expanded.read_text(encoding="utf-8", errors="replace")
        lines = content.splitlines()
        if len(lines) > max_lines:
            truncated = "\n".join(lines[:max_lines])
            return f"{truncated}\n\n... ({len(lines) - max_lines} more lines truncated)"
        return content
    except Exception as e:
        return f"❌ Error reading file: {e}"


@tool
def write_local_file(path: str, content: str) -> str:
    """Write content to a local file. Creates parent directories if needed.

    Args:
        path: Absolute or relative path (~/ expanded). Parent dirs are created.
        content: The text content to write.
    """
    expanded = Path(path).expanduser().resolve()

    if not _is_safe_path(str(expanded)):
        return f"❌ Access denied: path must be under your home directory."

    try:
        expanded.parent.mkdir(parents=True, exist_ok=True)
        expanded.write_text(content, encoding="utf-8")
        log.info("file_written", path=str(expanded), size=len(content))
        return f"✅ Written {len(content)} bytes to {expanded}"
    except Exception as e:
        return f"❌ Error writing file: {e}"


@tool
def list_directory(path: str = ".", max_items: int = 50) -> str:
    """List contents of a directory with file sizes.

    Args:
        path: Directory path (~/ expanded). Defaults to current directory.
        max_items: Maximum items to show (default 50).
    """
    expanded = Path(path).expanduser().resolve()

    if not _is_safe_path(str(expanded)):
        return f"❌ Access denied: path must be under your home directory."

    if not expanded.exists():
        return f"❌ Directory not found: {expanded}"

    if not expanded.is_dir():
        return f"❌ Not a directory: {expanded}"

    try:
        entries = sorted(expanded.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        lines = [f"📁 {expanded}/"]

        for i, entry in enumerate(entries[:max_items]):
            if entry.is_dir():
                lines.append(f"  📂 {entry.name}/")
            else:
                size = entry.stat().st_size
                if size < 1024:
                    size_str = f"{size}B"
                elif size < 1024 * 1024:
                    size_str = f"{size/1024:.1f}KB"
                else:
                    size_str = f"{size/1024/1024:.1f}MB"
                lines.append(f"  📄 {entry.name} ({size_str})")

        if len(entries) > max_items:
            lines.append(f"\n  ... and {len(entries) - max_items} more items")

        return "\n".join(lines)
    except Exception as e:
        return f"❌ Error listing directory: {e}"


@tool
def search_files(pattern: str, directory: str = ".", max_results: int = 20) -> str:
    """Search for files matching a glob pattern or containing text.

    Args:
        pattern: Glob pattern (e.g., "*.py", "**/*.ts") or text to grep for.
        directory: Directory to search in (~/ expanded).
        max_results: Maximum results to return.
    """
    expanded = Path(directory).expanduser().resolve()

    if not _is_safe_path(str(expanded)):
        return f"❌ Access denied: path must be under your home directory."

    if not expanded.is_dir():
        return f"❌ Not a directory: {expanded}"

    try:
        # Try as glob first
        matches = list(expanded.glob(pattern))
        if matches:
            results = []
            for m in matches[:max_results]:
                rel = m.relative_to(expanded)
                results.append(f"  {'📂' if m.is_dir() else '📄'} {rel}")
            header = f"🔍 Found {len(matches)} matches for '{pattern}':"
            if len(matches) > max_results:
                header += f" (showing first {max_results})"
            return header + "\n" + "\n".join(results)

        return f"No files matching '{pattern}' in {expanded}"
    except Exception as e:
        return f"❌ Error searching: {e}"


TOOLS = [read_local_file, write_local_file, list_directory, search_files]
