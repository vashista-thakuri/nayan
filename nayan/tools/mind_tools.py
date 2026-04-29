"""Mind & Memory tools — second brain, knowledge graph, and learning system.

Manage the user's living knowledge graph, surface relevant notes,
track reading lists, connect disparate knowledge nodes, and curate research.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.db.models import get_session
from nayan.memory.vector_store import search_memory, store_memory
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── In-memory stores (backed by DB when available) ─────────────────────────

_knowledge_graph: dict = {}  # node_id -> {text, connections, domain, created_at, accessed_at}
_reading_list: list = []
_learning_goals: list = []
_research_papers: list = []


@tool
def add_knowledge_node(
    content: str,
    domain: str = "general",
    tags: str = "",
    connections: str = "",
) -> str:
    """Add a node to the user's living knowledge graph.

    Store a piece of knowledge with its domain and connections to other concepts.
    Used to build the user's second brain.

    Args:
        content: The knowledge/concept/insight to store.
        domain: Knowledge domain (e.g., "programming", "philosophy", "finance").
        tags: Comma-separated tags for categorization.
        connections: Comma-separated IDs of related knowledge nodes.
    """
    node_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    connection_list = [c.strip() for c in connections.split(",") if c.strip()]
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    _knowledge_graph[node_id] = {
        "text": content,
        "domain": domain,
        "tags": tag_list,
        "connections": connection_list,
        "created_at": now,
        "accessed_at": now,
        "access_count": 0,
    }

    # Also store in vector memory for semantic retrieval
    try:
        store_memory(content, metadata={
            "category": "knowledge_graph",
            "domain": domain,
            "node_id": node_id,
            "tags": ",".join(tag_list),
        })
    except Exception:
        pass

    return (
        f"✅ Knowledge node added [{node_id}]\n"
        f"   Domain: {domain}\n"
        f"   Tags: {', '.join(tag_list) or 'none'}\n"
        f"   Connections: {len(connection_list)} linked nodes"
    )


@tool
def query_knowledge_graph(query: str, domain: str = "", max_results: int = 5) -> str:
    """Search the knowledge graph semantically and return relevant nodes.

    Finds knowledge nodes that match the query, enabling context-aware
    surfacing of past research and insights.

    Args:
        query: What to search for in the knowledge graph.
        domain: Filter by domain (optional).
        max_results: Maximum results to return (default 5).
    """
    # Use vector store for semantic search
    results = search_memory(query, top_k=max_results * 2)
    filtered = []

    for r in results:
        meta = r.get("metadata", {})
        if meta.get("category") != "knowledge_graph":
            continue
        if domain and meta.get("domain", "") != domain:
            continue
        filtered.append(r)
        if len(filtered) >= max_results:
            break

    if not filtered:
        # Fallback to local graph
        matches = []
        for nid, node in _knowledge_graph.items():
            if query.lower() in node["text"].lower():
                if not domain or node["domain"] == domain:
                    matches.append((nid, node))
        if not matches:
            return f"No knowledge nodes found for '{query}'."
        lines = []
        for nid, node in matches[:max_results]:
            lines.append(f"  [{nid}] ({node['domain']}) {node['text'][:120]}")
        return f"🧠 Knowledge Graph — {len(lines)} nodes:\n" + "\n".join(lines)

    lines = []
    for r in filtered:
        meta = r.get("metadata", {})
        node_id = meta.get("node_id", "?")
        dom = meta.get("domain", "general")
        lines.append(f"  [{node_id}] ({dom}) {r['text'][:120]}")

    return f"🧠 Knowledge Graph — {len(lines)} results for '{query}':\n" + "\n".join(lines)


@tool
def connect_knowledge_nodes(node_id_a: str, node_id_b: str, relationship: str = "related") -> str:
    """Create a connection between two knowledge nodes.

    Build links in the knowledge graph to enable serendipitous discovery.

    Args:
        node_id_a: ID of the first knowledge node.
        node_id_b: ID of the second knowledge node.
        relationship: Type of relationship (e.g., "related", "contradicts", "extends", "prerequisite").
    """
    if node_id_a not in _knowledge_graph or node_id_b not in _knowledge_graph:
        return f"❌ One or both node IDs not found in local graph. IDs: {node_id_a}, {node_id_b}"

    _knowledge_graph[node_id_a]["connections"].append(f"{node_id_b}:{relationship}")
    _knowledge_graph[node_id_b]["connections"].append(f"{node_id_a}:{relationship}")

    return (
        f"✅ Connected [{node_id_a}] ↔ [{node_id_b}]\n"
        f"   Relationship: {relationship}\n"
        f"   Node A: {_knowledge_graph[node_id_a]['text'][:60]}...\n"
        f"   Node B: {_knowledge_graph[node_id_b]['text'][:60]}..."
    )


@tool
def add_to_reading_list(
    title: str,
    url: str = "",
    source: str = "",
    priority: int = 3,
    notes: str = "",
) -> str:
    """Add an item to the reading list with priority scoring.

    Args:
        title: Title of the article/paper/book.
        url: URL if available.
        source: Source (e.g., "arxiv", "blog", "book", "tweet").
        priority: Priority 1 (highest) to 5 (lowest). Default 3.
        notes: Why you want to read this.
    """
    item_id = str(uuid.uuid4())[:8]
    _reading_list.append({
        "id": item_id,
        "title": title,
        "url": url,
        "source": source,
        "priority": max(1, min(5, priority)),
        "notes": notes,
        "added_at": datetime.now(timezone.utc).isoformat(),
        "read": False,
        "highlights": [],
    })

    # Sort by priority
    _reading_list.sort(key=lambda x: x["priority"])

    return (
        f"✅ Added to reading list [{item_id}]\n"
        f"   📖 {title}\n"
        f"   Priority: {'⭐' * (6 - priority)}\n"
        f"   Source: {source or 'unspecified'}\n"
        f"   Queue position: {next(i for i, x in enumerate(_reading_list) if x['id'] == item_id) + 1}/{len(_reading_list)}"
    )


@tool
def get_reading_list(show_read: bool = False, max_items: int = 10) -> str:
    """View the reading list sorted by priority.

    Args:
        show_read: Whether to include already-read items. Default False.
        max_items: Max items to show (default 10).
    """
    items = _reading_list if show_read else [x for x in _reading_list if not x["read"]]

    if not items:
        return "📚 Reading list is empty. Add items with add_to_reading_list."

    lines = [f"📚 Reading List ({len(items)} items, showing top {min(max_items, len(items))}):\n"]
    for i, item in enumerate(items[:max_items], 1):
        status = "✅" if item["read"] else "📖"
        stars = "⭐" * (6 - item["priority"])
        lines.append(f"  {i}. {status} [{item['id']}] {item['title']}")
        lines.append(f"     {stars} | {item['source'] or 'unknown'} | {item['url'][:50] or 'no url'}")
        if item["notes"]:
            lines.append(f"     💬 {item['notes'][:80]}")

    return "\n".join(lines)


@tool
def mark_as_read(item_id: str, highlights: str = "", rating: int = 0) -> str:
    """Mark a reading list item as read with optional highlights.

    Args:
        item_id: ID of the reading list item.
        highlights: Key takeaways or highlights from reading.
        rating: Personal rating 1-5 (0 = unrated).
    """
    for item in _reading_list:
        if item["id"] == item_id:
            item["read"] = True
            item["read_at"] = datetime.now(timezone.utc).isoformat()
            if highlights:
                item["highlights"] = [h.strip() for h in highlights.split(";")]
            if rating:
                item["rating"] = rating

            # Store highlights in memory
            if highlights:
                try:
                    store_memory(
                        f"Reading highlights from '{item['title']}': {highlights}",
                        metadata={"category": "reading_highlights", "source": item["title"]},
                    )
                except Exception:
                    pass

            return (
                f"✅ Marked as read: {item['title']}\n"
                f"   Rating: {'⭐' * rating if rating else 'unrated'}\n"
                f"   Highlights: {len(item['highlights'])} saved"
            )

    return f"❌ Item '{item_id}' not found in reading list."


@tool
def set_learning_goal(
    skill: str,
    target_level: str = "intermediate",
    deadline: str = "",
    reason: str = "",
) -> str:
    """Set a learning goal to track skill development.

    Args:
        skill: The skill or topic to learn (e.g., "Rust", "ML optimization").
        target_level: Target proficiency level ("beginner", "intermediate", "advanced", "expert").
        deadline: Optional deadline in YYYY-MM-DD format.
        reason: Why you want to learn this.
    """
    goal_id = str(uuid.uuid4())[:8]
    _learning_goals.append({
        "id": goal_id,
        "skill": skill,
        "target_level": target_level,
        "deadline": deadline,
        "reason": reason,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "progress_log": [],
        "current_level": "novice",
    })

    try:
        store_memory(
            f"Learning goal: {skill} to {target_level} level. Reason: {reason}",
            metadata={"category": "learning_goal", "skill": skill},
        )
    except Exception:
        pass

    output = f"🎯 Learning goal set [{goal_id}]\n"
    output += f"   Skill: {skill}\n"
    output += f"   Target: {target_level}\n"
    if deadline:
        output += f"   Deadline: {deadline}\n"
    if reason:
        output += f"   Why: {reason}\n"
    return output


@tool
def suggest_next_study(context: str = "") -> str:
    """Suggest what to study next based on learning goals and skill gaps.

    Analyzes current goals, reading list, and recent activity to suggest
    the highest-impact learning action.

    Args:
        context: Optional current context (what you're working on).
    """
    suggestions = []

    # Analyze learning goals
    for goal in _learning_goals:
        if goal["current_level"] != goal["target_level"]:
            urgency = ""
            if goal["deadline"]:
                try:
                    dl = datetime.fromisoformat(goal["deadline"])
                    days_left = (dl - datetime.now(timezone.utc).replace(tzinfo=None)).days
                    if days_left < 14:
                        urgency = f" [!] {days_left} days until deadline!"
                    elif days_left < 30:
                        urgency = f" [~] {days_left} days remaining"
                except Exception:
                    pass
            suggestions.append(
                f"  📚 {goal['skill']} ({goal['current_level']} → {goal['target_level']}){urgency}"
            )

    # Unread high-priority items
    high_pri = [x for x in _reading_list if not x["read"] and x["priority"] <= 2]
    if high_pri:
        suggestions.append(f"  📖 {len(high_pri)} high-priority reading items waiting")
        suggestions.append(f"     Top: {high_pri[0]['title']}")

    if not suggestions:
        return "🤔 No active learning goals. Set some with set_learning_goal!"

    output = "💡 Study Suggestions (prioritized):\n\n"
    output += "\n".join(suggestions)
    if context:
        output += f"\n\n  Context: You mentioned '{context}' — consider how your goals connect."
    return output


@tool
def search_research_papers(query: str, source: str = "arxiv", max_results: int = 5) -> str:
    """Search for research papers from arXiv or Semantic Scholar.

    Curate academic papers based on the user's interests and current work.

    Args:
        query: Search query for papers.
        source: Source to search ("arxiv" or "semantic_scholar"). Default "arxiv".
        max_results: Max papers to return (default 5).
    """
    import urllib.parse
    import urllib.request

    papers = []

    if source == "arxiv":
        try:
            encoded_query = urllib.parse.quote(query)
            url = f"http://export.arxiv.org/api/query?search_query=all:{encoded_query}&start=0&max_results={max_results}"
            req = urllib.request.Request(url, headers={"User-Agent": "Nayan/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = resp.read().decode("utf-8")

            # Simple XML parsing for arXiv Atom feed
            import re
            entries = re.findall(r"<entry>(.*?)</entry>", data, re.DOTALL)
            for entry in entries[:max_results]:
                title_m = re.search(r"<title>(.*?)</title>", entry, re.DOTALL)
                summary_m = re.search(r"<summary>(.*?)</summary>", entry, re.DOTALL)
                link_m = re.search(r'<id>(.*?)</id>', entry)
                published_m = re.search(r"<published>(.*?)</published>", entry)

                papers.append({
                    "title": title_m.group(1).strip().replace("\n", " ") if title_m else "Unknown",
                    "summary": summary_m.group(1).strip()[:200] if summary_m else "",
                    "url": link_m.group(1).strip() if link_m else "",
                    "published": published_m.group(1)[:10] if published_m else "",
                })
        except Exception as e:
            return f"⚠️ arXiv search failed: {e}. Check your internet connection."

    elif source == "semantic_scholar":
        try:
            encoded_query = urllib.parse.quote(query)
            url = f"https://api.semanticscholar.org/graph/v1/paper/search?query={encoded_query}&limit={max_results}&fields=title,abstract,url,year"
            req = urllib.request.Request(url, headers={"User-Agent": "Nayan/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            for paper in data.get("data", [])[:max_results]:
                papers.append({
                    "title": paper.get("title", "Unknown"),
                    "summary": (paper.get("abstract") or "")[:200],
                    "url": paper.get("url", ""),
                    "published": str(paper.get("year", "")),
                })
        except Exception as e:
            return f"⚠️ Semantic Scholar search failed: {e}."
    else:
        return "❌ Invalid source. Use 'arxiv' or 'semantic_scholar'."

    if not papers:
        return f"No papers found for '{query}' on {source}."

    lines = [f"📄 Research Papers ({source}) — '{query}':\n"]
    for i, p in enumerate(papers, 1):
        lines.append(f"  {i}. {p['title']}")
        if p["summary"]:
            lines.append(f"     {p['summary'][:120]}...")
        lines.append(f"     🔗 {p['url']} ({p['published']})")
        lines.append("")

    return "\n".join(lines)


@tool
def learning_velocity_report() -> str:
    """Report on learning velocity — tracking what's been consumed and retained.

    Shows reading pace, knowledge graph growth, and goal progress over time.
    """
    total_nodes = len(_knowledge_graph)
    total_reading = len(_reading_list)
    read_items = sum(1 for x in _reading_list if x["read"])
    unread = total_reading - read_items
    goals_active = len(_learning_goals)

    # Calculate reading velocity
    read_this_month = sum(
        1 for x in _reading_list
        if x.get("read") and x.get("read_at", "").startswith(datetime.now().strftime("%Y-%m"))
    )

    output = "📊 Learning Velocity Report\n"
    output += "━" * 40 + "\n"
    output += f"  🧠 Knowledge nodes: {total_nodes}\n"
    output += f"  📚 Reading list: {total_reading} total ({read_items} read, {unread} pending)\n"
    output += f"  📈 Read this month: {read_this_month}\n"
    output += f"  🎯 Active learning goals: {goals_active}\n"

    if _learning_goals:
        output += "\n  Goal Progress:\n"
        for g in _learning_goals:
            entries = len(g.get("progress_log", []))
            output += f"    • {g['skill']}: {g['current_level']} → {g['target_level']} ({entries} log entries)\n"

    if unread > 10:
        output += f"\n  [~] Pattern: {unread} unread items accumulating. Consider a reading sprint."

    return output


TOOLS = [
    add_knowledge_node,
    query_knowledge_graph,
    connect_knowledge_nodes,
    add_to_reading_list,
    get_reading_list,
    mark_as_read,
    set_learning_goal,
    suggest_next_study,
    search_research_papers,
    learning_velocity_report,
]
