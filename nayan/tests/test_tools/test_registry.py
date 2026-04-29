"""Tests for the tool registry."""

from __future__ import annotations


def test_discover_tools():
    """Registry should find tools from all modules."""
    from nayan.tools.registry import discover_tools, get_tool_names

    tools = discover_tools()
    names = get_tool_names()

    # We should have 30+ tools across 8 modules
    assert len(tools) >= 25
    assert "get_current_time" in names
    assert "schedule_meeting" in names
    assert "web_search" in names
    assert "remember_fact" in names
    assert "ingest_document" in names
    assert "iot_device_command" in names
    assert "ci_trigger_pipeline" in names


def test_tool_descriptions():
    """Every tool should have a non-empty description."""
    from nayan.tools.registry import discover_tools

    for tool in discover_tools():
        assert tool.description, f"Tool {tool.name} has no description"
        assert len(tool.description) > 10, f"Tool {tool.name} description too short"
