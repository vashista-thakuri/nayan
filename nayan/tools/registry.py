"""Dynamic tool discovery and registration.

Scans all modules in nayan.tools.* for functions decorated with @tool
and collects them into a unified registry.
"""

from __future__ import annotations

import importlib
from typing import List

from langchain_core.tools import BaseTool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# Modules to scan (order doesn't matter)
_TOOL_MODULES = [
    "nayan.tools.system_tools",
    "nayan.tools.calendar_tools",
    "nayan.tools.communication",
    "nayan.tools.web_tools",
    "nayan.tools.analysis_tools",
    "nayan.tools.iot_tools",
    "nayan.tools.memory_tools",
    "nayan.tools.rag_tools",
    "nayan.tools.filesystem_tools",
    "nayan.tools.shell_tools",
    "nayan.tools.git_tools",
    "nayan.tools.notes_tools",
    "nayan.tools.clipboard_tools",
    # ── Life Stack Tools ──────────────────────────────────────────────────
    "nayan.tools.mind_tools",          # Mind & Memory / Knowledge Graph
    "nayan.tools.intelligence_tools",  # Multi-model routing & benchmarking
    "nayan.tools.wealth_tools",        # Financial intelligence & portfolio
    "nayan.tools.body_tools",          # Health, sleep, nutrition, vitals
    "nayan.tools.time_tools",          # Time tracking, deep work, focus
    "nayan.tools.environment_tools",   # Weather, AQI, travel, space
    "nayan.tools.creative_tools",      # Media, music, taste tracking
    "nayan.tools.social_tools",        # Relationships, communication
    "nayan.tools.wow_tools",           # Unique capabilities (serendipity, decisions, etc.)
    "nayan.tools.proactive_tools",     # Proactive intelligence engine
]

_all_tools: List[BaseTool] = []


def discover_tools() -> List[BaseTool]:
    """Import all tool modules and collect their exported tools.

    Each module must expose a ``TOOLS`` list at module level.
    """
    global _all_tools
    _all_tools = []

    for module_path in _TOOL_MODULES:
        try:
            mod = importlib.import_module(module_path)
            tools = getattr(mod, "TOOLS", [])
            _all_tools.extend(tools)
            log.info("tools_loaded", module=module_path, count=len(tools))
        except Exception as exc:
            log.warning("tool_module_load_failed", module=module_path, error=str(exc))

    log.info("total_tools_registered", count=len(_all_tools))
    return _all_tools


def get_all_tools() -> List[BaseTool]:
    """Return already-discovered tools (call discover_tools first)."""
    if not _all_tools:
        return discover_tools()
    return _all_tools


def get_tool_names() -> List[str]:
    """Return names of all registered tools."""
    return [t.name for t in get_all_tools()]
