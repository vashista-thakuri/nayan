"""Agent factory — creates and configures the LangGraph ReAct agent.

Uses langgraph's create_react_agent for a working tool-calling agent
backed by Ollama. Lightweight, no fake middleware — just a proper
agent loop with configurable recursion limits.
"""

from __future__ import annotations

import json
import time
from typing import AsyncGenerator, List

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool

from nayan.agent.prompts import build_system_prompt
from nayan.config import Settings
from nayan.db.models import ToolExecution, get_session as get_db_session
from nayan.memory.conversation import get_history, save_message
from nayan.observability.logging import get_logger

log = get_logger(__name__)


def _log_tool_execution(tool_name: str, tool_input: str, tool_output: str, duration_ms: float, success: bool, error: str = "") -> None:
    """Persist tool execution to audit log."""
    try:
        db = get_db_session()
        record = ToolExecution(
            tool_name=tool_name,
            input_json=tool_input[:2000],
            output_json=tool_output[:2000],
            duration_ms=duration_ms,
            success=success,
            error_message=error or None,
        )
        db.add(record)
        db.commit()
        db.close()
    except Exception:
        pass  # Non-critical — don't crash the agent for audit failures


def create_agent(settings: Settings, tools: List[BaseTool]):
    """Build a LangGraph ReAct agent with Ollama.

    Returns the compiled agent graph ready for .ainvoke() / .astream_events().
    """
    from langchain_ollama import ChatOllama
    from langgraph.prebuilt import create_react_agent

    model = ChatOllama(
        model=settings.llm_model,
        base_url=settings.ollama_base_url,
        temperature=settings.llm_temperature,
        num_predict=settings.llm_max_tokens,
    )

    system_prompt = build_system_prompt(settings.timezone)

    agent = create_react_agent(
        model=model,
        tools=tools,
        prompt=system_prompt,
        debug=settings.debug,
    )

    log.info("agent_created", tools=len(tools), model=settings.llm_model)
    return agent


async def invoke_agent(agent, user_input: str, session_id: str, settings: Settings) -> str:
    """Full conversation cycle: load history → invoke → persist → return response."""

    # Persist user message
    save_message(session_id, "user", user_input)

    # Build message list with history
    history = get_history(session_id, limit=settings.conversation_window_size)

    # Ensure the last message is the current user input (history already has it if just saved)
    if not history or history[-1].content != user_input:
        history.append(HumanMessage(content=user_input))

    try:
        response = await agent.ainvoke(
            {"messages": history},
            config={"recursion_limit": settings.agent_model_call_limit},
        )
        messages = response.get("messages", [])

        # Log any tool calls that happened
        for msg in messages:
            if hasattr(msg, "type") and msg.type == "tool":
                _log_tool_execution(
                    tool_name=getattr(msg, "name", "unknown"),
                    tool_input="",
                    tool_output=str(msg.content)[:500],
                    duration_ms=0,
                    success=True,
                )

        # Extract last assistant message
        assistant_content = ""
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
                assistant_content = msg.content
                break

        if assistant_content:
            save_message(session_id, "assistant", assistant_content)

        return assistant_content or "I processed your request but have no text response."

    except Exception as exc:
        log.error("agent_invoke_failed", error=str(exc), session=session_id)
        error_msg = f"Something went sideways: {exc}\n\nTry rephrasing or check that Ollama is running."
        save_message(session_id, "assistant", error_msg)
        return error_msg


async def stream_agent(agent, user_input: str, session_id: str, settings: Settings) -> AsyncGenerator[str, None]:
    """Stream agent response tokens via astream_events. Yields text chunks."""

    save_message(session_id, "user", user_input)
    history = get_history(session_id, limit=settings.conversation_window_size)

    if not history or history[-1].content != user_input:
        history.append(HumanMessage(content=user_input))

    full_response = ""

    try:
        async for event in agent.astream_events(
            {"messages": history},
            config={"recursion_limit": settings.agent_model_call_limit},
            version="v2",
        ):
            kind = event.get("event", "")
            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    full_response += chunk.content
                    yield chunk.content

        if full_response:
            save_message(session_id, "assistant", full_response)

    except Exception as exc:
        log.error("agent_stream_failed", error=str(exc), session=session_id)
        error_msg = f"Stream error: {exc}"
        save_message(session_id, "assistant", error_msg)
        yield error_msg
