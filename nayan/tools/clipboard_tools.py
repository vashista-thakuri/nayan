"""Clipboard tools — read/write system clipboard (macOS/Linux).

Uses pbcopy/pbpaste on macOS and xclip on Linux.
"""

from __future__ import annotations

import platform
import subprocess

from langchain_core.tools import tool


def _get_clipboard_cmd() -> tuple[list[str], list[str]]:
    """Return (copy_cmd, paste_cmd) for the current platform."""
    system = platform.system()
    if system == "Darwin":
        return ["pbcopy"], ["pbpaste"]
    elif system == "Linux":
        return ["xclip", "-selection", "clipboard"], ["xclip", "-selection", "clipboard", "-o"]
    else:
        return [], []


@tool
def get_clipboard() -> str:
    """Read the current system clipboard contents.

    Returns the text currently in the clipboard.
    """
    _, paste_cmd = _get_clipboard_cmd()
    if not paste_cmd:
        return "❌ Clipboard not supported on this platform."

    try:
        result = subprocess.run(paste_cmd, capture_output=True, text=True, timeout=5)
        content = result.stdout
        if not content:
            return "(clipboard is empty)"
        if len(content) > 2000:
            return content[:2000] + f"\n\n... ({len(content)} total chars, truncated)"
        return content
    except FileNotFoundError:
        return "❌ Clipboard tool not found. Install xclip (Linux) or ensure pbpaste exists (macOS)."
    except Exception as e:
        return f"❌ Error reading clipboard: {e}"


@tool
def set_clipboard(content: str) -> str:
    """Copy text to the system clipboard.

    Args:
        content: Text to place in the clipboard.
    """
    copy_cmd, _ = _get_clipboard_cmd()
    if not copy_cmd:
        return "❌ Clipboard not supported on this platform."

    try:
        subprocess.run(
            copy_cmd,
            input=content,
            text=True,
            timeout=5,
            check=True,
        )
        preview = content[:100] + "..." if len(content) > 100 else content
        return f"✅ Copied to clipboard ({len(content)} chars): {preview}"
    except FileNotFoundError:
        return "❌ Clipboard tool not found. Install xclip (Linux) or ensure pbcopy exists (macOS)."
    except Exception as e:
        return f"❌ Error writing to clipboard: {e}"


TOOLS = [get_clipboard, set_clipboard]
