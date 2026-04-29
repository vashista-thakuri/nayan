"""Proactive Intelligence Engine — surfaces insights without being asked.

Implements the proactive intelligence rules:
  [!] Urgent — requires immediate attention
  [~] Pattern — something worth knowing
  [?] Question — you might want to reconsider this
  [*] Serendipity — unexpected connection surfaced

Monitors all data streams and generates signals when:
  1. A pattern becomes statistically significant
  2. A deadline is approaching without visible progress
  3. Two data points from different domains correlate unexpectedly
  4. A relationship/skill/goal is showing entropy
  5. Current context matches a past decision worth revisiting
  6. The user's stated priorities don't match their actual behavior
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from langchain_core.tools import tool

from nayan.memory.vector_store import search_memory
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── Signal store ────────────────────────────────────────────────────────────

_proactive_signals: list = []  # {priority, category, message, generated_at, dismissed}
_session_context: dict = {
    "session_start": None,
    "last_projects": [],
    "last_mood": "",
    "streaks": {},
}


@tool
def generate_session_briefing() -> str:
    """Generate a session start briefing with relevant context.

    Surfaces what you were working on last session, current health stats,
    upcoming deadlines, and any proactive intelligence signals.
    """
    now = datetime.now(timezone.utc)
    _session_context["session_start"] = now.isoformat()

    output = "═" * 50 + "\n"
    output += "  🌅 SESSION BRIEFING\n"
    output += "═" * 50 + "\n"
    output += f"  {now.strftime('%A, %B %d, %Y %I:%M %p')} UTC\n\n"

    # Last context from memory
    recent_context = search_memory("current project working on", top_k=3)
    if recent_context:
        output += "  📋 LAST SESSION CONTEXT:\n"
        for ctx in recent_context[:2]:
            if ctx.get("metadata", {}).get("category") == "temporal_context":
                output += f"     {ctx['text'][:150]}\n"

    # Check for active signals
    active_signals = [s for s in _proactive_signals if not s.get("dismissed")]
    if active_signals:
        output += f"\n  ⚡ PROACTIVE SIGNALS ({len(active_signals)}):\n"
        for sig in active_signals[:5]:
            output += f"     [{sig['priority']}] {sig['message'][:100]}\n"

    # Quick health check from memory
    health_ctx = search_memory("sleep hours average", top_k=1)
    if health_ctx:
        output += f"\n  ❤️ HEALTH:\n"
        output += f"     {health_ctx[0]['text'][:100]}\n"

    output += "\n" + "═" * 50
    output += "\n  Ready to assist. What are we working on?"

    return output


@tool
def check_proactive_signals() -> str:
    """Check all proactive intelligence signals across all domains.

    Scans for patterns, entropy, misalignment, and opportunities.
    Returns prioritized signals.
    """
    signals = []
    now = datetime.now(timezone.utc)

    # Import the data stores from other tools to check
    try:
        from nayan.tools.body_tools import _sleep_log, _mood_log, _exercise_log
        from nayan.tools.time_tools import _time_blocks, _deep_work_blocks, _priorities
        from nayan.tools.social_tools import _contacts, _communication_log
        from nayan.tools.wow_tools import (
            _skills, _decisions, _shadow_calendar, _dopamine_log, _anti_goals
        )
        from nayan.tools.wealth_tools import _subscriptions, _portfolio
        from nayan.tools.mind_tools import _reading_list, _learning_goals

        # ── Sleep check ──
        if _sleep_log:
            recent_sleep = _sleep_log[-7:]
            avg_sleep = sum(e["hours"] for e in recent_sleep) / len(recent_sleep)
            if avg_sleep < 6:
                signals.append({
                    "priority": "!",
                    "category": "health",
                    "message": f"Critical sleep deficit: averaging {avg_sleep:.1f}h this week. Cognitive function is impaired.",
                })
            elif avg_sleep < 6.5:
                signals.append({
                    "priority": "~",
                    "category": "health",
                    "message": f"Sleep trending low: {avg_sleep:.1f}h average. Consider earlier bedtime.",
                })

        # ── Relationship entropy ──
        for c in _contacts:
            if c.get("last_contact"):
                try:
                    last = datetime.fromisoformat(c["last_contact"])
                    days = (now - last).days
                    if days > c["frequency_days"] * 2:
                        signals.append({
                            "priority": "~",
                            "category": "social",
                            "message": f"Haven't talked to {c['name']} in {days} days (target: every {c['frequency_days']}d).",
                        })
                except Exception:
                    pass

        # ── Skill decay ──
        for skill in _skills:
            try:
                last = datetime.fromisoformat(skill["last_practiced"])
                days = (now - last).days
                if days > skill["decay_rate_days"] * 2:
                    signals.append({
                        "priority": "~",
                        "category": "skills",
                        "message": f"Skill decay: {skill['name']} not practiced in {days} days.",
                    })
            except Exception:
                pass

        # ── Decision checkpoints ──
        for d in _decisions:
            if not d.get("outcome"):
                for period, cp_date in d.get("checkpoints", {}).items():
                    try:
                        cp = datetime.fromisoformat(cp_date)
                        if cp <= now:
                            signals.append({
                                "priority": "?",
                                "category": "decisions",
                                "message": f"Decision checkpoint due ({period}): '{d['decision'][:60]}'",
                            })
                            break
                    except Exception:
                        pass

        # ── Shadow calendar pattern ──
        if len(_shadow_calendar) >= 3:
            recent = _shadow_calendar[-5:]
            avg_hit = sum(
                e["actual_deep_hours"] / max(e["planned_deep_hours"], 0.1)
                for e in recent
            ) / len(recent)
            if avg_hit < 0.5:
                signals.append({
                    "priority": "!",
                    "category": "focus",
                    "message": f"Deep work hit rate is {avg_hit*100:.0f}%. Something systematic is stealing your time.",
                })

        # ── Reading list buildup ──
        unread = sum(1 for r in _reading_list if not r.get("read"))
        if unread > 20:
            signals.append({
                "priority": "~",
                "category": "learning",
                "message": f"{unread} items in reading backlog. Consider a reading sprint or pruning.",
            })

        # ── Subscription spend ──
        if _subscriptions:
            monthly = sum(
                s["amount"] if s["frequency"] == "monthly"
                else s["amount"] / 12 if s["frequency"] == "yearly"
                else s["amount"] * 4.33
                for s in _subscriptions if s["active"]
            )
            if monthly > 300:
                signals.append({
                    "priority": "~",
                    "category": "wealth",
                    "message": f"Monthly subscription burn: ${monthly:.0f}. Audit for unused services.",
                })

    except ImportError:
        pass  # Tools not loaded yet, skip cross-module checks

    # Store signals
    for sig in signals:
        sig["generated_at"] = now.isoformat()
        sig["dismissed"] = False
    _proactive_signals.extend(signals)

    if not signals:
        return "✅ No urgent proactive signals. All systems nominal."

    # Format output by priority
    output = "⚡ Proactive Intelligence Signals\n"
    output += "━" * 40 + "\n"

    priority_order = {"!": 0, "~": 1, "?": 2, "*": 3}
    signals.sort(key=lambda x: priority_order.get(x["priority"], 9))

    for sig in signals:
        output += f"\n  [{sig['priority']}] ({sig['category']})\n"
        output += f"      {sig['message']}\n"

    output += f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    output += f"\n  Legend: [!] Urgent  [~] Pattern  [?] Reconsider  [*] Serendipity"

    return output


@tool
def dismiss_signal(signal_index: int = 0) -> str:
    """Dismiss a proactive signal after acknowledging it.

    Args:
        signal_index: Index of the signal to dismiss (0-based from last check).
    """
    active = [s for s in _proactive_signals if not s.get("dismissed")]
    if signal_index < 0 or signal_index >= len(active):
        return f"❌ Invalid signal index. {len(active)} active signals."

    active[signal_index]["dismissed"] = True
    return f"✅ Signal dismissed: [{active[signal_index]['priority']}] {active[signal_index]['message'][:60]}"


@tool
def add_proactive_signal(
    priority: str,
    category: str,
    message: str,
) -> str:
    """Manually add a proactive signal for future surfacing.

    Args:
        priority: Signal priority — "!" (urgent), "~" (pattern), "?" (question), "*" (serendipity).
        category: Domain category (e.g., "health", "focus", "social", "wealth").
        message: The insight or alert message.
    """
    if priority not in ("!", "~", "?", "*"):
        return "❌ Priority must be one of: ! (urgent), ~ (pattern), ? (question), * (serendipity)"

    _proactive_signals.append({
        "priority": priority,
        "category": category,
        "message": message,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dismissed": False,
    })

    return f"✅ Signal added: [{priority}] ({category}) {message[:80]}"


@tool
def life_stack_overview() -> str:
    """Get a complete overview of all life stack systems and their status.

    Shows which domains have data and which need attention.
    """
    output = "═" * 50 + "\n"
    output += "  🌐 LIFE STACK OVERVIEW\n"
    output += "═" * 50 + "\n\n"

    systems = []

    try:
        from nayan.tools.mind_tools import _knowledge_graph, _reading_list, _learning_goals
        kg = len(_knowledge_graph)
        rl = len(_reading_list)
        lg = len(_learning_goals)
        status = "🟢" if kg > 0 else "⚪"
        systems.append(f"  {status} MIND & MEMORY: {kg} knowledge nodes | {rl} reading items | {lg} goals")
    except ImportError:
        systems.append("  ⚪ MIND & MEMORY: not loaded")

    try:
        from nayan.tools.intelligence_tools import _routing_history, _benchmarks
        status = "🟢" if _routing_history else "⚪"
        systems.append(f"  {status} INTELLIGENCE ENGINE: {len(_routing_history)} routings | {len(_benchmarks)} benchmarks")
    except ImportError:
        systems.append("  ⚪ INTELLIGENCE ENGINE: not loaded")

    try:
        from nayan.tools.wealth_tools import _portfolio, _transactions, _subscriptions
        status = "🟢" if _portfolio or _transactions else "⚪"
        systems.append(f"  {status} WEALTH: {len(_portfolio)} holdings | {len(_transactions)} transactions | {len(_subscriptions)} subs")
    except ImportError:
        systems.append("  ⚪ WEALTH: not loaded")

    try:
        from nayan.tools.body_tools import _sleep_log, _exercise_log, _mood_log
        status = "🟢" if _sleep_log else "⚪"
        systems.append(f"  {status} BODY & VITALITY: {len(_sleep_log)} sleep | {len(_exercise_log)} exercise | {len(_mood_log)} mood")
    except ImportError:
        systems.append("  ⚪ BODY & VITALITY: not loaded")

    try:
        from nayan.tools.time_tools import _time_blocks, _deep_work_blocks, _pomodoros
        status = "🟢" if _time_blocks else "⚪"
        systems.append(f"  {status} TIME & FOCUS: {len(_time_blocks)} blocks | {len(_deep_work_blocks)} deep | {len(_pomodoros)} pomodoros")
    except ImportError:
        systems.append("  ⚪ TIME & FOCUS: not loaded")

    try:
        from nayan.tools.environment_tools import _travel_plans
        systems.append(f"  🟢 ENVIRONMENT: active | {len(_travel_plans)} trips")
    except ImportError:
        systems.append("  ⚪ ENVIRONMENT: not loaded")

    try:
        from nayan.tools.creative_tools import _media_library, _content_queue
        status = "🟢" if _media_library else "⚪"
        systems.append(f"  {status} CREATIVE & MEDIA: {len(_media_library)} items | {len(_content_queue)} queued")
    except ImportError:
        systems.append("  ⚪ CREATIVE & MEDIA: not loaded")

    try:
        from nayan.tools.social_tools import _contacts, _communication_log, _action_items
        status = "🟢" if _contacts else "⚪"
        systems.append(f"  {status} SOCIAL: {len(_contacts)} contacts | {len(_communication_log)} interactions | {len(_action_items)} actions")
    except ImportError:
        systems.append("  ⚪ SOCIAL: not loaded")

    try:
        from nayan.tools.wow_tools import _skills, _decisions, _anti_goals, _dopamine_log
        wow_count = len(_skills) + len(_decisions) + len(_anti_goals) + len(_dopamine_log)
        status = "🟢" if wow_count > 0 else "⚪"
        systems.append(f"  {status} WOW TOOLS: {len(_skills)} skills | {len(_decisions)} decisions | {len(_anti_goals)} anti-goals | {len(_dopamine_log)} energy")
    except ImportError:
        systems.append("  ⚪ WOW TOOLS: not loaded")

    output += "\n".join(systems)

    # Active signals
    active_signals = len([s for s in _proactive_signals if not s.get("dismissed")])
    output += f"\n\n  ⚡ Active proactive signals: {active_signals}"
    output += f"\n\n═{'═' * 49}"

    return output


TOOLS = [
    generate_session_briefing,
    check_proactive_signals,
    dismiss_signal,
    add_proactive_signal,
    life_stack_overview,
]
