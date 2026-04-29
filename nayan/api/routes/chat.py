"""Chat endpoints — POST /chat and POST /chat/stream."""

from __future__ import annotations

import json
import uuid
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from nayan.observability.logging import get_logger

log = get_logger(__name__)
router = APIRouter()

# Lazy-init agent (created on first request)
_agent = None


def _get_agent():
    global _agent
    if _agent is None:
        from nayan.agent.core import create_agent
        from nayan.config import get_settings
        from nayan.tools.registry import discover_tools

        settings = get_settings()
        tools = discover_tools()
        _agent = create_agent(settings, tools)
    return _agent


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Process a chat message and return the assistant's response."""
    from nayan.agent.core import invoke_agent
    from nayan.config import get_settings

    session_id = request.session_id or str(uuid.uuid4())
    agent = _get_agent()
    settings = get_settings()

    log.info("chat_request", session=session_id, length=len(request.message))
    response_text = await invoke_agent(agent, request.message, session_id, settings)

    return ChatResponse(response=response_text, session_id=session_id)


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat response via Server-Sent Events (SSE).

    Returns an event stream where each event contains a text chunk.
    Final event has type 'done' with the session_id.
    """
    from nayan.agent.core import stream_agent
    from nayan.config import get_settings

    session_id = request.session_id or str(uuid.uuid4())
    agent = _get_agent()
    settings = get_settings()

    log.info("chat_stream_request", session=session_id, length=len(request.message))

    async def event_generator():
        try:
            async for chunk in stream_agent(agent, request.message, session_id, settings):
                data = json.dumps({"type": "chunk", "content": chunk})
                yield f"data: {data}\n\n"
        except Exception as e:
            error_data = json.dumps({"type": "error", "content": str(e)})
            yield f"data: {error_data}\n\n"
        finally:
            done_data = json.dumps({"type": "done", "session_id": session_id})
            yield f"data: {done_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
