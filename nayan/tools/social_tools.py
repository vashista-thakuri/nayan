"""Communication & Social tools — relationship management, email drafting, and social awareness.

Manage relationships deliberately. Draft in your voice.
Monitor relationship entropy. Never let connections fade.
"""

from __future__ import annotations

import statistics
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.memory.vector_store import search_memory, store_memory
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── In-memory social stores ────────────────────────────────────────────────

_contacts: list = []  # {id, name, relationship, last_contact, frequency_days, notes, topics}
_communication_log: list = []  # {contact_id, type, date, summary, sentiment}
_email_drafts: list = []  # {id, to, subject, body, tone, status}
_action_items: list = []  # {id, source, action, due, status, assigned_to}


@tool
def add_contact(
    name: str,
    relationship: str = "friend",
    contact_frequency_days: int = 30,
    notes: str = "",
    topics: str = "",
) -> str:
    """Add a person to your relationship tracker.

    Track important relationships and desired contact frequency.

    Args:
        name: Person's name.
        relationship: Type — "friend", "family", "colleague", "mentor", "client". Default "friend".
        contact_frequency_days: Ideal days between contacts (e.g., 14 for biweekly). Default 30.
        notes: Notes about this person (interests, context, how you met).
        topics: Topics to discuss next time (comma-separated).
    """
    contact_id = str(uuid.uuid4())[:8]
    _contacts.append({
        "id": contact_id,
        "name": name,
        "relationship": relationship,
        "frequency_days": contact_frequency_days,
        "last_contact": None,
        "notes": notes,
        "topics": [t.strip() for t in topics.split(",") if t.strip()],
        "added_at": datetime.now(timezone.utc).isoformat(),
    })

    try:
        store_memory(
            f"Contact: {name} ({relationship}). Notes: {notes}. Topics: {topics}",
            metadata={"category": "relationship", "name": name},
        )
    except Exception:
        pass

    output = f"👤 Contact added [{contact_id}]\n"
    output += f"   {name} ({relationship})\n"
    output += f"   Target frequency: every {contact_frequency_days} days\n"
    if notes:
        output += f"   📝 {notes}\n"
    if topics:
        output += f"   💬 Topics: {topics}\n"
    return output


@tool
def log_interaction(
    name: str,
    interaction_type: str = "message",
    summary: str = "",
    sentiment: str = "positive",
    topics_discussed: str = "",
) -> str:
    """Log a communication/interaction with someone.

    Resets the relationship entropy clock for this person.

    Args:
        name: Person's name (must match a contact).
        interaction_type: "message", "call", "meeting", "email", "social". Default "message".
        summary: Brief summary of what was discussed.
        sentiment: "positive", "neutral", "negative". Default "positive".
        topics_discussed: What was talked about (comma-separated).
    """
    # Find contact
    contact = None
    for c in _contacts:
        if name.lower() in c["name"].lower():
            contact = c
            break

    now = datetime.now(timezone.utc).isoformat()

    if contact:
        contact["last_contact"] = now
        # Update topics
        if topics_discussed:
            discussed = [t.strip() for t in topics_discussed.split(",")]
            contact["topics"] = [t for t in contact.get("topics", []) if t not in discussed]
    else:
        # Auto-create contact
        contact_id = str(uuid.uuid4())[:8]
        contact = {
            "id": contact_id,
            "name": name,
            "relationship": "contact",
            "frequency_days": 30,
            "last_contact": now,
            "notes": "",
            "topics": [],
            "added_at": now,
        }
        _contacts.append(contact)

    _communication_log.append({
        "contact_name": name,
        "type": interaction_type,
        "date": now,
        "summary": summary,
        "sentiment": sentiment,
    })

    output = f"💬 Interaction logged with {name}\n"
    output += f"   Type: {interaction_type} | Sentiment: {sentiment}\n"
    if summary:
        output += f"   Summary: {summary}\n"

    # Store for future recall
    if summary:
        try:
            store_memory(
                f"Conversation with {name}: {summary}",
                metadata={"category": "interaction", "person": name, "type": interaction_type},
            )
        except Exception:
            pass

    return output


@tool
def relationship_entropy_check() -> str:
    """Check which relationships are cooling from inactivity.

    Flags friends/contacts you haven't reached out to within their target frequency.
    Never let a relationship die because you forgot to maintain it.
    """
    if not _contacts:
        return "👥 No contacts tracked. Use add_contact to start."

    now = datetime.now(timezone.utc)
    cooling = []
    cold = []
    healthy = []

    for c in _contacts:
        if not c["last_contact"]:
            days_since = 999
        else:
            try:
                last = datetime.fromisoformat(c["last_contact"])
                days_since = (now - last).days
            except Exception:
                days_since = 999

        target = c["frequency_days"]

        if days_since > target * 2:
            cold.append((c, days_since))
        elif days_since > target:
            cooling.append((c, days_since))
        else:
            healthy.append((c, days_since))

    output = "👥 Relationship Entropy Monitor\n"
    output += "━" * 40 + "\n"

    if cold:
        output += "\n  🔴 COLD (over 2x target frequency):\n"
        for c, days in sorted(cold, key=lambda x: -x[1]):
            output += f"    ❄️ {c['name']} ({c['relationship']}) — {days} days\n"
            output += f"       Target: every {c['frequency_days']} days\n"
            if c.get("topics"):
                output += f"       💡 Talk about: {', '.join(c['topics'][:3])}\n"

    if cooling:
        output += "\n  🟡 COOLING (overdue):\n"
        for c, days in sorted(cooling, key=lambda x: -x[1]):
            output += f"    ⚠️ {c['name']} ({c['relationship']}) — {days} days\n"
            output += f"       Target: every {c['frequency_days']} days\n"

    if healthy:
        output += f"\n  🟢 HEALTHY: {len(healthy)} relationships on track\n"

    # Summary
    total = len(_contacts)
    output += f"\n  📊 Summary: {len(cold)} cold | {len(cooling)} cooling | {len(healthy)} healthy / {total} total"

    if cold:
        top_cold = cold[0][0]
        output += f"\n\n  [!] Reach out to {top_cold['name']} — it's been {cold[0][1]} days."
        if top_cold.get("notes"):
            output += f"\n      Context: {top_cold['notes'][:80]}"

    return output


@tool
def draft_message(
    to: str,
    context: str,
    tone: str = "casual",
    channel: str = "email",
    max_length: int = 200,
) -> str:
    """Draft a message in an appropriate tone for the recipient.

    Creates a draft based on relationship context and purpose.

    Args:
        to: Recipient name.
        context: What you want to say/ask (e.g., "check in on their new job", "reschedule meeting").
        tone: "casual", "professional", "warm", "brief", "formal". Default "casual".
        channel: "email", "text", "slack", "linkedin". Default "email".
        max_length: Approximate max words for the draft. Default 200.
    """
    # Find contact context
    contact_context = ""
    for c in _contacts:
        if to.lower() in c["name"].lower():
            contact_context = f"Relationship: {c['relationship']}. "
            if c.get("notes"):
                contact_context += f"Context: {c['notes']}. "
            if c.get("topics"):
                contact_context += f"Pending topics: {', '.join(c['topics'])}. "
            break

    # Look up past interactions
    past = [cl for cl in _communication_log if to.lower() in cl.get("contact_name", "").lower()]
    if past:
        last = past[-1]
        contact_context += f"Last interaction: {last['type']} on {last['date'][:10]}. "
        if last.get("summary"):
            contact_context += f"Discussed: {last['summary'][:100]}. "

    output = f"✉️ Draft ({channel}) to {to}\n"
    output += f"   Tone: {tone}\n"
    output += "━" * 35 + "\n\n"

    # Generate draft template based on tone and context
    if tone == "casual":
        output += f"   Hey {to.split()[0] if to else 'there'}!\n\n"
        output += f"   {context}\n\n"
        output += f"   Let me know what you think!\n"
    elif tone == "professional":
        output += f"   Hi {to},\n\n"
        output += f"   I hope this message finds you well. {context}\n\n"
        output += f"   Looking forward to your response.\n"
        output += f"   Best regards"
    elif tone == "warm":
        output += f"   Hey {to.split()[0] if to else ''}! 😊\n\n"
        output += f"   Been thinking about you. {context}\n\n"
        output += f"   Would love to catch up soon!\n"
    elif tone == "brief":
        output += f"   {to.split()[0] if to else ''} — {context}\n"
    else:
        output += f"   Dear {to},\n\n"
        output += f"   {context}\n\n"
        output += f"   Sincerely"

    if contact_context:
        output += f"\n\n   ℹ️ Context: {contact_context[:200]}"

    return output


@tool
def extract_action_items(text: str, source: str = "conversation") -> str:
    """Extract action items from a conversation, email thread, or meeting notes.

    Args:
        text: The text to extract action items from.
        source: Source of the text (e.g., "email from X", "team meeting", "chat"). Default "conversation".
    """
    # Heuristic extraction of action items
    action_phrases = [
        "need to", "should", "will", "must", "have to", "please",
        "action:", "todo:", "follow up", "send", "schedule", "review",
        "complete", "submit", "prepare", "respond", "confirm", "update",
    ]

    items_found = []
    for line in text.split("\n"):
        line_lower = line.strip().lower()
        if any(phrase in line_lower for phrase in action_phrases):
            if len(line.strip()) > 10:  # Skip very short lines
                items_found.append(line.strip())

    # Also look for bullet points and numbered items
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped and (stripped[0] in "-•*" or (len(stripped) > 2 and stripped[1] in ".)" and stripped[0].isdigit())):
            if stripped not in items_found and len(stripped) > 10:
                items_found.append(stripped)

    if not items_found:
        return f"No clear action items found in the text from '{source}'."

    # Store them
    for item in items_found:
        _action_items.append({
            "id": str(uuid.uuid4())[:8],
            "source": source,
            "action": item[:200],
            "due": "",
            "status": "pending",
            "extracted_at": datetime.now(timezone.utc).isoformat(),
        })

    output = f"📋 Extracted {len(items_found)} action items from '{source}':\n\n"
    for i, item in enumerate(items_found, 1):
        output += f"  {i}. {item[:150]}\n"

    output += f"\n  Total pending actions: {sum(1 for a in _action_items if a['status'] == 'pending')}"
    return output


@tool
def pending_actions(limit: int = 10) -> str:
    """Show all pending action items across all sources.

    Args:
        limit: Maximum items to show (default 10).
    """
    pending = [a for a in _action_items if a["status"] == "pending"]
    if not pending:
        return "✅ No pending action items!"

    output = f"📋 Pending Actions ({len(pending)} items)\n"
    output += "━" * 35 + "\n"
    for i, item in enumerate(pending[:limit], 1):
        output += f"  {i}. [{item['id']}] {item['action'][:120]}\n"
        output += f"     Source: {item['source']} | {item['extracted_at'][:10]}\n"

    if len(pending) > limit:
        output += f"\n  ... and {len(pending) - limit} more"
    return output


@tool
def complete_action(action_id: str) -> str:
    """Mark an action item as completed.

    Args:
        action_id: ID of the action item to complete.
    """
    for item in _action_items:
        if item["id"] == action_id:
            item["status"] = "completed"
            item["completed_at"] = datetime.now(timezone.utc).isoformat()
            remaining = sum(1 for a in _action_items if a["status"] == "pending")
            return f"✅ Action completed: {item['action'][:80]}\n   Remaining: {remaining} pending"

    return f"❌ Action '{action_id}' not found."


@tool
def social_summary() -> str:
    """Get a summary of your social/communication activity.

    Overview of recent interactions, pending reach-outs, and relationship health.
    """
    output = "👥 Communication & Social Summary\n"
    output += "═" * 40 + "\n"

    # Recent interactions
    recent = _communication_log[-10:]
    if recent:
        output += f"\n  💬 Recent interactions ({len(recent)}):\n"
        for log_entry in recent[-5:]:
            output += f"    • {log_entry['contact_name']} ({log_entry['type']}) — {log_entry['date'][:10]}\n"
    else:
        output += f"\n  💬 No recent interactions logged.\n"

    # Contacts needing attention
    now = datetime.now(timezone.utc)
    overdue = 0
    for c in _contacts:
        if c["last_contact"]:
            try:
                last = datetime.fromisoformat(c["last_contact"])
                days = (now - last).days
                if days > c["frequency_days"]:
                    overdue += 1
            except Exception:
                pass
        else:
            overdue += 1

    output += f"\n  📊 Stats:\n"
    output += f"    Contacts tracked: {len(_contacts)}\n"
    output += f"    Interactions logged: {len(_communication_log)}\n"
    output += f"    Overdue reach-outs: {overdue}\n"
    output += f"    Pending actions: {sum(1 for a in _action_items if a['status'] == 'pending')}\n"

    if overdue > 0:
        output += f"\n  [~] {overdue} relationships need attention. Run relationship_entropy_check."

    return output


TOOLS = [
    add_contact,
    log_interaction,
    relationship_entropy_check,
    draft_message,
    extract_action_items,
    pending_actions,
    complete_action,
    social_summary,
]
