"""Tools endpoint — list available tools and execution history."""

from __future__ import annotations

from fastapi import APIRouter

from nayan.tools.registry import get_all_tools

router = APIRouter()


@router.get("")
async def list_tools():
    """Return all registered tools with descriptions."""
    tools = get_all_tools()
    return {
        "count": len(tools),
        "tools": [
            {"name": t.name, "description": t.description}
            for t in tools
        ],
    }


@router.get("/history")
async def tool_history(limit: int = 50):
    """Return recent tool execution history from audit log."""
    from nayan.db.models import ToolExecution, get_session

    db = get_session()
    try:
        records = (
            db.query(ToolExecution)
            .order_by(ToolExecution.created_at.desc())
            .limit(limit)
            .all()
        )
        return {
            "count": len(records),
            "executions": [
                {
                    "tool_name": r.tool_name,
                    "success": r.success,
                    "duration_ms": r.duration_ms,
                    "error": r.error_message,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in records
            ],
        }
    finally:
        db.close()
