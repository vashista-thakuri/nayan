"""Memory tools — let the assistant remember, recall, and forget facts."""

from __future__ import annotations

from langchain_core.tools import tool

from nayan.memory.conversation import search_conversations
from nayan.memory.vector_store import delete_memory, memory_count, search_memory, store_memory


@tool
def remember_fact(text: str, category: str = "general") -> str:
    """Store an important fact or piece of information for later recall.

    Use this when the user explicitly asks you to remember something,
    or when you identify a strong preference or important detail.

    Args:
        text: The fact or information to remember.
        category: Category tag (e.g., "preference", "contact", "fact"). Defaults to "general".
    """
    try:
        doc_id = store_memory(text, metadata={"category": category})
        return f"✅ Remembered: '{text[:80]}...' (ID: {doc_id[:8]})"
    except RuntimeError:
        return "⚠️ Memory system not available."


@tool
def recall(query: str, max_results: int = 5) -> str:
    """Search long-term memory for relevant information.

    Performs a semantic similarity search over stored facts and memories.

    Args:
        query: What to search for in memory.
        max_results: Maximum results to return (default 5).
    """
    results = search_memory(query, top_k=max_results)
    if not results:
        return f"No memories found for '{query}'."
    lines = []
    for r in results:
        cat = r["metadata"].get("category", "general")
        lines.append(f"- [{cat}] {r['text'][:200]}")
    return f"🧠 Recalled {len(results)} memories:\n" + "\n".join(lines)


@tool
def forget(memory_id: str) -> str:
    """Delete a specific memory by its ID.

    Args:
        memory_id: The ID of the memory to delete.
    """
    if delete_memory(memory_id):
        return f"✅ Memory {memory_id} deleted."
    return f"❌ Could not delete memory {memory_id}."


@tool
def search_past_conversations(query: str, limit: int = 10) -> str:
    """Search through past conversation history.

    Args:
        query: Text to search for in past conversations.
        limit: Max results (default 10).
    """
    results = search_conversations(query, limit)
    if not results:
        return f"No past conversations found matching '{query}'."
    lines = []
    for r in results:
        lines.append(f"- [{r['role']}] {r['content'][:150]}... ({r['created_at'][:10]})")
    return f"📜 Found {len(results)} conversation excerpts:\n" + "\n".join(lines)


@tool
def memory_stats() -> str:
    """Show memory statistics — total stored memories."""
    count = memory_count()
    return f"🧠 Total stored memories: {count}"


TOOLS = [remember_fact, recall, forget, search_past_conversations, memory_stats]
