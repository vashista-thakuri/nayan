"""WOW Tools — unique capabilities that form the user's secret weapons.

Temporal Self Model, Serendipity Engine, Cognitive Load Forecaster,
Skill Decay Tracker, Decision Journal, Information Diet Analyzer,
Energy Correlation Engine, Anti-Goals Tracker, Dopamine Audit,
Context Time Machine, and Shadow Calendar.
"""

from __future__ import annotations

import random
import statistics
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.memory.vector_store import search_memory, store_memory
from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# DATA STORES
# ═══════════════════════════════════════════════════════════════════════════════

_temporal_events: list = []  # {date, context, mood, projects, events, topics}
_decisions: list = []  # {id, decision, context, reasoning, outcome, checkpoints}
_skills: list = []  # {name, last_practiced, proficiency, decay_rate, practice_log}
_anti_goals: list = []  # {id, what, why, said_no_date, category}
_dopamine_log: list = []  # {activity, energize_score, drain_score, date}
_info_diet: list = []  # {type, source, topic, time_spent_min, date}
_shadow_calendar: list = []  # {date, planned_blocks, actual_blocks}
_serendipity_connections: list = []  # {node_a, node_b, insight, date}


# ═══════════════════════════════════════════════════════════════════════════════
# TEMPORAL SELF MODEL
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def log_daily_context(
    projects: str = "",
    mood: str = "",
    events: str = "",
    topics: str = "",
    notes: str = "",
) -> str:
    """Log your current life context for the Temporal Self Model.

    Builds a vector-indexed timeline of your life. Query by time, emotion,
    context, or topic later.

    Args:
        projects: Active projects you're working on (comma-separated).
        mood: Current mood/emotional state.
        events: Notable events today (comma-separated).
        topics: Topics on your mind (comma-separated).
        notes: Freeform notes about your current state.
    """
    now = datetime.now(timezone.utc)
    entry = {
        "date": now.isoformat(),
        "projects": [p.strip() for p in projects.split(",") if p.strip()],
        "mood": mood,
        "events": [e.strip() for e in events.split(",") if e.strip()],
        "topics": [t.strip() for t in topics.split(",") if t.strip()],
        "notes": notes,
    }
    _temporal_events.append(entry)

    # Store in vector memory for semantic retrieval
    context_text = f"Date: {now.strftime('%Y-%m-%d')}. "
    if projects:
        context_text += f"Working on: {projects}. "
    if mood:
        context_text += f"Mood: {mood}. "
    if events:
        context_text += f"Events: {events}. "
    if topics:
        context_text += f"Thinking about: {topics}. "
    if notes:
        context_text += f"Notes: {notes}"

    try:
        store_memory(context_text, metadata={
            "category": "temporal_context",
            "date": now.strftime("%Y-%m-%d"),
            "mood": mood,
        })
    except Exception:
        pass

    output = f"📅 Context logged for {now.strftime('%B %d, %Y')}\n"
    output += f"   Projects: {projects or 'none specified'}\n"
    output += f"   Mood: {mood or 'not specified'}\n"
    output += f"   Timeline entries: {len(_temporal_events)} total"
    return output


@tool
def query_timeline(query: str, period: str = "", mood_filter: str = "") -> str:
    """Query your personal timeline — 'What was I doing/thinking in [period]?'

    The Context Time Machine: returns full context for any queried period.

    Args:
        query: What to search for (e.g., "auth module", "stressed", "February").
        period: Time period filter like "2026-02" or "last_week" (optional).
        mood_filter: Filter by mood (optional).
    """
    # Search vector memory for semantic matches
    results = search_memory(query, top_k=10)
    temporal_results = [r for r in results if r.get("metadata", {}).get("category") == "temporal_context"]

    # Also search local store
    local_matches = []
    query_lower = query.lower()
    for entry in _temporal_events:
        searchable = f"{' '.join(entry['projects'])} {entry['mood']} {' '.join(entry['events'])} {' '.join(entry['topics'])} {entry['notes']}".lower()
        if query_lower in searchable:
            if period and period not in entry["date"]:
                continue
            if mood_filter and mood_filter.lower() not in entry.get("mood", "").lower():
                continue
            local_matches.append(entry)

    if not temporal_results and not local_matches:
        return f"🕰️ No timeline data found for '{query}'. Log context with log_daily_context."

    output = f"🕰️ Context Time Machine — '{query}'\n"
    output += "━" * 40 + "\n"

    # Show vector results
    if temporal_results:
        for r in temporal_results[:5]:
            meta = r.get("metadata", {})
            output += f"\n  📅 {meta.get('date', '?')}\n"
            output += f"     {r['text'][:200]}\n"

    # Show local matches
    if local_matches:
        for entry in local_matches[:5]:
            output += f"\n  📅 {entry['date'][:10]}\n"
            if entry["projects"]:
                output += f"     Projects: {', '.join(entry['projects'])}\n"
            if entry["mood"]:
                output += f"     Mood: {entry['mood']}\n"
            if entry["events"]:
                output += f"     Events: {', '.join(entry['events'])}\n"
            if entry["notes"]:
                output += f"     Notes: {entry['notes'][:150]}\n"

    return output


# ═══════════════════════════════════════════════════════════════════════════════
# SERENDIPITY ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def trigger_serendipity() -> str:
    """Trigger the Serendipity Engine — randomly connect two distant knowledge nodes.

    Surfaces non-obvious connections between what you know.
    Finds patterns you didn't know existed.
    """
    # Get random memories from different categories
    random_queries = ["project", "learning", "idea", "insight", "pattern", "goal", "connection"]
    results_a = search_memory(random.choice(random_queries), top_k=5)
    results_b = search_memory(random.choice(random_queries), top_k=5)

    if not results_a or not results_b:
        # Fallback to temporal events
        if len(_temporal_events) < 2:
            return "🎲 Not enough data for serendipity. Log more context and knowledge first!"

        a = random.choice(_temporal_events)
        b = random.choice(_temporal_events)
        while b == a and len(_temporal_events) > 1:
            b = random.choice(_temporal_events)

        output = "✨ Serendipity Connection!\n"
        output += "━" * 40 + "\n"
        output += f"\n  🅰️ {a['date'][:10]}: {', '.join(a['projects'] or a['topics'] or ['context'])}\n"
        output += f"  🅱️ {b['date'][:10]}: {', '.join(b['projects'] or b['topics'] or ['context'])}\n"
        output += f"\n  [*] These two moments might share a deeper pattern.\n"
        output += f"      What connects {a.get('mood', 'that state')} with {b.get('mood', 'this state')}?"
        return output

    # Pick random items from each set
    a = random.choice(results_a)
    b = random.choice(results_b)

    # Ensure they're different
    if a["text"] == b["text"] and len(results_b) > 1:
        b = [r for r in results_b if r["text"] != a["text"]][0] if any(r["text"] != a["text"] for r in results_b) else b

    connection = {
        "node_a": a["text"][:100],
        "node_b": b["text"][:100],
        "date": datetime.now(timezone.utc).isoformat(),
    }
    _serendipity_connections.append(connection)

    output = "✨ Serendipity Connection!\n"
    output += "━" * 40 + "\n"
    output += f"\n  🅰️ {a['text'][:150]}\n"
    output += f"     ({a.get('metadata', {}).get('category', 'memory')})\n"
    output += f"\n  🅱️ {b['text'][:150]}\n"
    output += f"     ({b.get('metadata', {}).get('category', 'memory')})\n"
    output += f"\n  [*] These two pieces of knowledge from different contexts may be\n"
    output += f"      the same insight from different angles. Reflect on the connection."
    output += f"\n\n  Serendipity connections found: {len(_serendipity_connections)}"

    return output


# ═══════════════════════════════════════════════════════════════════════════════
# COGNITIVE LOAD FORECASTER
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def cognitive_load_forecast(
    monday_meetings: int = 0,
    tuesday_meetings: int = 0,
    wednesday_meetings: int = 0,
    thursday_meetings: int = 0,
    friday_meetings: int = 0,
    avg_sleep_hours: float = 7.0,
    pending_deadlines: int = 0,
) -> str:
    """Forecast cognitive load across the week.

    Analyzes calendar density, task complexity, and sleep to predict
    mental fatigue. Color-codes days: green (peak), amber (moderate), red (protect).

    Args:
        monday_meetings: Number of meetings Monday.
        tuesday_meetings: Number of meetings Tuesday.
        wednesday_meetings: Number of meetings Wednesday.
        thursday_meetings: Number of meetings Thursday.
        friday_meetings: Number of meetings Friday.
        avg_sleep_hours: Average sleep hours this week. Default 7.
        pending_deadlines: Number of active deadlines this week.
    """
    days = {
        "Monday": monday_meetings,
        "Tuesday": tuesday_meetings,
        "Wednesday": wednesday_meetings,
        "Thursday": thursday_meetings,
        "Friday": friday_meetings,
    }

    # Calculate cognitive load score per day (0-100, higher = more load)
    sleep_penalty = max(0, (7 - avg_sleep_hours) * 15)  # Up to 30 points penalty
    deadline_pressure = min(20, pending_deadlines * 5)

    output = "🧠 Cognitive Load Forecast\n"
    output += "━" * 40 + "\n"
    output += f"  Sleep factor: {avg_sleep_hours:.1f}h avg (penalty: +{sleep_penalty:.0f})\n"
    output += f"  Deadline pressure: {pending_deadlines} active (+{deadline_pressure})\n\n"

    for day, meetings in days.items():
        # Base load from meetings
        meeting_load = meetings * 15  # Each meeting = 15 points
        context_switch = max(0, (meetings - 1)) * 8  # Context switching
        load = min(100, meeting_load + context_switch + sleep_penalty + deadline_pressure)

        # Cumulative fatigue (builds through week)
        day_idx = list(days.keys()).index(day)
        fatigue_bonus = day_idx * 3  # Accumulates 3 per day
        load = min(100, load + fatigue_bonus)

        # Color code
        if load < 40:
            emoji, grade = "🟢", "PEAK"
        elif load < 65:
            emoji, grade = "🟡", "MODERATE"
        else:
            emoji, grade = "🔴", "PROTECT"

        bar = "█" * (load // 10) + "░" * (10 - load // 10)
        output += f"  {emoji} {day:9s}: [{bar}] {load}/100 ({grade})\n"
        output += f"     {meetings} meetings | Available focus: ~{max(0, 8 - meetings * 1.5):.0f}h\n"

    # Recommendations
    peak_day = min(days.items(), key=lambda x: x[1])
    worst_day = max(days.items(), key=lambda x: x[1])

    output += f"\n  💡 Recommendations:\n"
    output += f"     Peak day: {peak_day[0]} — schedule deep work here\n"
    output += f"     Hardest day: {worst_day[0]} — protect energy, no new commitments\n"

    if avg_sleep_hours < 6.5:
        output += f"     [!] Sleep debt is significant. Expect reduced output all week.\n"

    return output


# ═══════════════════════════════════════════════════════════════════════════════
# SKILL DECAY TRACKER
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def register_skill(
    name: str,
    proficiency: int = 5,
    decay_rate_days: int = 14,
    category: str = "technical",
) -> str:
    """Register a skill for decay monitoring.

    Args:
        name: Skill name (e.g., "SQL", "Rust", "Public Speaking").
        proficiency: Current proficiency 1-10. Default 5.
        decay_rate_days: Days without practice before skill starts decaying. Default 14.
        category: "technical", "creative", "physical", "social". Default "technical".
    """
    _skills.append({
        "name": name,
        "proficiency": max(1, min(10, proficiency)),
        "decay_rate_days": decay_rate_days,
        "category": category,
        "last_practiced": datetime.now(timezone.utc).isoformat(),
        "practice_log": [{"date": datetime.now(timezone.utc).isoformat(), "notes": "registered"}],
    })

    output = f"🎯 Skill registered: {name}\n"
    output += f"   Proficiency: {'▰' * proficiency}{'▱' * (10 - proficiency)} {proficiency}/10\n"
    output += f"   Decay warning after: {decay_rate_days} days\n"
    output += f"   Category: {category}\n"
    output += f"   Total tracked skills: {len(_skills)}"
    return output


@tool
def practice_skill(name: str, duration_minutes: int = 30, notes: str = "") -> str:
    """Log practice of a skill — resets its decay timer.

    Args:
        name: Skill name (must match registered skill).
        duration_minutes: How long you practiced.
        notes: What you worked on.
    """
    for skill in _skills:
        if name.lower() in skill["name"].lower():
            skill["last_practiced"] = datetime.now(timezone.utc).isoformat()
            skill["practice_log"].append({
                "date": datetime.now(timezone.utc).isoformat(),
                "duration_min": duration_minutes,
                "notes": notes,
            })

            total_practice = sum(p.get("duration_min", 0) for p in skill["practice_log"])
            output = f"✅ Skill practice logged: {skill['name']}\n"
            output += f"   Duration: {duration_minutes}m\n"
            output += f"   Total practice time: {total_practice}m\n"
            output += f"   Decay timer reset ✓"
            return output

    return f"❌ Skill '{name}' not found. Register it with register_skill first."


@tool
def skill_decay_report() -> str:
    """Check which skills are decaying from lack of practice.

    Monitors days since last practice and flags at-risk skills.
    """
    if not _skills:
        return "🎯 No skills registered. Use register_skill to start tracking."

    now = datetime.now(timezone.utc)
    decaying = []
    at_risk = []
    healthy = []

    for skill in _skills:
        try:
            last = datetime.fromisoformat(skill["last_practiced"])
            days_since = (now - last).days
        except Exception:
            days_since = 999

        if days_since > skill["decay_rate_days"] * 2:
            decaying.append((skill, days_since))
        elif days_since > skill["decay_rate_days"]:
            at_risk.append((skill, days_since))
        else:
            healthy.append((skill, days_since))

    output = "🎯 Skill Decay Report\n"
    output += "━" * 40 + "\n"

    if decaying:
        output += "\n  🔴 DECAYING (significant skill loss):\n"
        for skill, days in sorted(decaying, key=lambda x: -x[1]):
            bar = "▰" * skill["proficiency"] + "▱" * (10 - skill["proficiency"])
            output += f"    ⚠️ {skill['name']}: {days} days since practice\n"
            output += f"       {bar} {skill['proficiency']}/10 ({skill['category']})\n"

    if at_risk:
        output += "\n  🟡 AT RISK (approaching decay):\n"
        for skill, days in sorted(at_risk, key=lambda x: -x[1]):
            output += f"    ⚡ {skill['name']}: {days}/{skill['decay_rate_days']} days\n"

    if healthy:
        output += f"\n  🟢 HEALTHY: {len(healthy)} skills recently practiced\n"
        for skill, days in healthy[:5]:
            output += f"    ✅ {skill['name']}: {days}d ago\n"

    if decaying:
        top = decaying[0]
        output += f"\n  [!] {top[0]['name']}: {top[1]} days without practice. Schedule a session."

    return output


# ═══════════════════════════════════════════════════════════════════════════════
# DECISION JOURNAL & ARCHAEOLOGY
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def log_decision(
    decision: str,
    context: str,
    reasoning: str,
    alternatives: str = "",
    confidence: int = 7,
    stakes: str = "medium",
) -> str:
    """Log an important decision with context and reasoning.

    Auto-resurfaces at checkpoints (1 week, 1 month, 6 months) for outcome tracking.

    Args:
        decision: What you decided (e.g., "Switching from React to Svelte").
        context: What led to this decision.
        reasoning: Why you chose this over alternatives.
        alternatives: What other options existed (comma-separated).
        confidence: Confidence level 1-10. Default 7.
        stakes: "low", "medium", "high", "critical". Default "medium".
    """
    decision_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc)

    _decisions.append({
        "id": decision_id,
        "decision": decision,
        "context": context,
        "reasoning": reasoning,
        "alternatives": [a.strip() for a in alternatives.split(",") if a.strip()],
        "confidence": max(1, min(10, confidence)),
        "stakes": stakes,
        "date": now.isoformat(),
        "outcome": None,
        "checkpoints": {
            "1_week": (now + timedelta(days=7)).isoformat(),
            "1_month": (now + timedelta(days=30)).isoformat(),
            "6_months": (now + timedelta(days=180)).isoformat(),
        },
        "outcome_notes": [],
    })

    # Store for future retrieval
    try:
        store_memory(
            f"Decision: {decision}. Context: {context}. Reasoning: {reasoning}",
            metadata={"category": "decision", "id": decision_id, "stakes": stakes},
        )
    except Exception:
        pass

    output = f"📓 Decision Logged [{decision_id}]\n"
    output += "━" * 35 + "\n"
    output += f"  📋 {decision}\n"
    output += f"  📖 Context: {context[:150]}\n"
    output += f"  💭 Reasoning: {reasoning[:150]}\n"
    output += f"  🎚️ Confidence: {confidence}/10 | Stakes: {stakes}\n"
    if alternatives:
        output += f"  🔀 Alternatives: {alternatives}\n"
    output += f"\n  ⏰ Checkpoints set:"
    output += f"\n     • 1 week: {(now + timedelta(days=7)).strftime('%b %d')}"
    output += f"\n     • 1 month: {(now + timedelta(days=30)).strftime('%b %d')}"
    output += f"\n     • 6 months: {(now + timedelta(days=180)).strftime('%b %d')}"
    return output


@tool
def review_decisions(include_resolved: bool = False) -> str:
    """Review past decisions and check for due checkpoints.

    Surfaces decisions that need outcome assessment.

    Args:
        include_resolved: Whether to include decisions with recorded outcomes. Default False.
    """
    if not _decisions:
        return "📓 No decisions logged. Use log_decision to start."

    now = datetime.now(timezone.utc)
    due_review = []
    active = []

    for d in _decisions:
        if not include_resolved and d["outcome"]:
            continue

        # Check if any checkpoint is due
        for period, checkpoint_date in d["checkpoints"].items():
            try:
                cp = datetime.fromisoformat(checkpoint_date)
                if cp <= now:
                    due_review.append((d, period))
                    break
            except Exception:
                pass
        else:
            active.append(d)

    output = "📓 Decision Journal Review\n"
    output += "━" * 40 + "\n"

    if due_review:
        output += "\n  ⏰ DUE FOR REVIEW:\n"
        for d, period in due_review:
            output += f"    [{d['id']}] {d['decision'][:80]}\n"
            output += f"     Checkpoint: {period} | Stakes: {d['stakes']} | Confidence: {d['confidence']}/10\n"
            output += f"     Decided: {d['date'][:10]}\n\n"

    if active:
        output += f"\n  📋 Active decisions: {len(active)}\n"
        for d in active[:5]:
            output += f"    [{d['id']}] {d['decision'][:60]} ({d['stakes']})\n"

    output += f"\n  Total decisions: {len(_decisions)}"
    if due_review:
        output += f"\n\n  [?] {len(due_review)} decisions need outcome assessment."
    return output


@tool
def record_decision_outcome(decision_id: str, outcome: str, quality: int = 5) -> str:
    """Record the outcome of a past decision for your decision quality dataset.

    Args:
        decision_id: ID of the decision.
        outcome: What actually happened.
        quality: Decision quality score 1-10 (hindsight). Default 5.
    """
    for d in _decisions:
        if d["id"] == decision_id:
            d["outcome"] = outcome
            d["outcome_quality"] = quality
            d["outcome_date"] = datetime.now(timezone.utc).isoformat()

            output = f"📓 Outcome Recorded [{decision_id}]\n"
            output += f"  Decision: {d['decision'][:80]}\n"
            output += f"  Outcome: {outcome}\n"
            output += f"  Quality: {quality}/10 (original confidence: {d['confidence']}/10)\n"

            # Calibration check
            conf_diff = abs(d["confidence"] - quality)
            if conf_diff <= 2:
                output += f"  ✅ Good calibration! Confidence matched reality."
            elif d["confidence"] > quality + 3:
                output += f"  ⚠️ Overconfident by {conf_diff} points. Learn from this."
            elif quality > d["confidence"] + 3:
                output += f"  💡 Underconfident! Trust yourself more."

            return output

    return f"❌ Decision '{decision_id}' not found."


# ═══════════════════════════════════════════════════════════════════════════════
# INFORMATION DIET ANALYZER
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def log_content_consumed(
    content_type: str,
    source: str,
    topic: str,
    time_spent_minutes: int = 10,
    intentional: bool = True,
) -> str:
    """Log content you consumed for information diet tracking.

    Pattern-mines what you read, save, and share to analyze your information diet.

    Args:
        content_type: "article", "video", "podcast", "social_media", "book", "paper", "newsletter".
        source: Where (e.g., "Twitter", "HN", "arXiv", "YouTube").
        topic: Topic/subject of the content.
        time_spent_minutes: Minutes spent consuming. Default 10.
        intentional: Was this intentional or accidental rabbit hole? Default True.
    """
    _info_diet.append({
        "type": content_type,
        "source": source,
        "topic": topic.lower(),
        "time_min": time_spent_minutes,
        "intentional": intentional,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    })

    # Stats
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_entries = [e for e in _info_diet if e["date"] == today]
    today_min = sum(e["time_min"] for e in today_entries)
    unintentional = sum(e["time_min"] for e in today_entries if not e["intentional"])

    output = f"📰 Content logged: {topic} ({content_type})\n"
    output += f"   Source: {source} | Time: {time_spent_minutes}m\n"
    output += f"   Intentional: {'✅' if intentional else '❌ rabbit hole'}\n"
    output += f"   Today: {today_min}m total ({unintentional}m unintentional)\n"

    if unintentional > 60:
        output += f"\n   [!] Over 1 hour in rabbit holes today."

    return output


@tool
def information_diet_analysis(period: str = "week") -> str:
    """Analyze your information diet — what you actually consume vs intend to.

    Identifies content rabbit holes, echo chambers, and missing perspectives.

    Args:
        period: "today", "week", or "all". Default "week".
    """
    if not _info_diet:
        return "📰 No content consumption logged. Use log_content_consumed to start."

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if period == "today":
        entries = [e for e in _info_diet if e["date"] == today]
    elif period == "week":
        week_start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        entries = [e for e in _info_diet if e["date"] >= week_start]
    else:
        entries = _info_diet

    if not entries:
        return f"📰 No data for period '{period}'."

    # Aggregate
    by_source = {}
    by_topic = {}
    by_type = {}
    total_min = 0
    intentional_min = 0

    for e in entries:
        by_source[e["source"]] = by_source.get(e["source"], 0) + e["time_min"]
        by_topic[e["topic"]] = by_topic.get(e["topic"], 0) + e["time_min"]
        by_type[e["type"]] = by_type.get(e["type"], 0) + e["time_min"]
        total_min += e["time_min"]
        if e["intentional"]:
            intentional_min += e["time_min"]

    output = f"📰 Information Diet Analysis ({period})\n"
    output += "━" * 40 + "\n"
    output += f"  Total consumption: {total_min}m ({total_min/60:.1f}h)\n"
    output += f"  Intentional: {intentional_min}m ({intentional_min/max(total_min,1)*100:.0f}%)\n"
    output += f"  Rabbit holes: {total_min - intentional_min}m ({(total_min-intentional_min)/max(total_min,1)*100:.0f}%)\n\n"

    # Top sources
    output += "  📡 Top Sources:\n"
    for source, mins in sorted(by_source.items(), key=lambda x: -x[1])[:5]:
        pct = mins / total_min * 100
        output += f"    {source:15s}: {mins:4d}m ({pct:.0f}%)\n"

    # Top topics
    output += "\n  🏷️ Top Topics:\n"
    for topic, mins in sorted(by_topic.items(), key=lambda x: -x[1])[:5]:
        pct = mins / total_min * 100
        output += f"    {topic:15s}: {mins:4d}m ({pct:.0f}%)\n"

    # Echo chamber detection
    if by_topic:
        top_topic_pct = max(by_topic.values()) / total_min * 100
        if top_topic_pct > 50:
            top_topic = max(by_topic.items(), key=lambda x: x[1])[0]
            output += f"\n  [~] Echo chamber warning: {top_topic_pct:.0f}% of your diet is '{top_topic}'."
            output += f"\n      Consider diversifying your information sources."

    return output


# ═══════════════════════════════════════════════════════════════════════════════
# ANTI-GOALS TRACKER
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def log_anti_goal(what: str, why: str, category: str = "time") -> str:
    """Log something you deliberately said NO to and why.

    Track what you're protecting. Celebrate strategic restraint.

    Args:
        what: What you said no to (e.g., "speaking at XYZ conf", "new side project").
        why: Why you declined (e.g., "protecting deep work time", "not aligned with goals").
        category: What you're protecting — "time", "energy", "money", "focus", "health". Default "time".
    """
    _anti_goals.append({
        "id": str(uuid.uuid4())[:8],
        "what": what,
        "why": why,
        "category": category,
        "date": datetime.now(timezone.utc).isoformat(),
    })

    # Patterns
    by_category = {}
    for ag in _anti_goals:
        c = ag["category"]
        by_category[c] = by_category.get(c, 0) + 1

    output = f"🚫 Anti-Goal Logged\n"
    output += f"   Said NO to: {what}\n"
    output += f"   Protecting: {category}\n"
    output += f"   Reason: {why}\n"
    output += f"   Total anti-goals: {len(_anti_goals)}\n"

    if by_category:
        top_protected = max(by_category.items(), key=lambda x: x[1])
        output += f"\n   🛡️ You most protect: {top_protected[0]} ({top_protected[1]} times)"

    return output


@tool
def anti_goals_report() -> str:
    """Review your anti-goals — patterns in what you deliberately avoid.

    Celebrates strategic restraint as much as achievement.
    """
    if not _anti_goals:
        return "🚫 No anti-goals logged. Use log_anti_goal when you say NO to something."

    by_category = {}
    for ag in _anti_goals:
        c = ag["category"]
        if c not in by_category:
            by_category[c] = []
        by_category[c].append(ag)

    output = f"🚫 Anti-Goals Report — Strategic Restraint\n"
    output += "━" * 40 + "\n"
    output += f"  Total things declined: {len(_anti_goals)}\n\n"

    for cat, items in sorted(by_category.items(), key=lambda x: -len(x[1])):
        output += f"  🛡️ Protecting {cat.upper()} ({len(items)} times):\n"
        for ag in items[-3:]:
            output += f"    • {ag['what'][:60]}\n"
            output += f"      Why: {ag['why'][:60]}\n"
        output += "\n"

    output += f"  💪 Every 'no' is a 'yes' to what matters."
    return output


# ═══════════════════════════════════════════════════════════════════════════════
# DOPAMINE AUDIT
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def log_energy_activity(
    activity: str,
    energize_score: int = 5,
    drain_score: int = 5,
    duration_minutes: int = 30,
) -> str:
    """Log whether an activity energizes or drains you.

    Builds your personal energy map over time.

    Args:
        activity: What you did (e.g., "team meeting", "coding", "exercise", "admin work").
        energize_score: How energizing 1-10 (10=very energizing). Default 5.
        drain_score: How draining 1-10 (10=very draining). Default 5.
        duration_minutes: How long the activity lasted.
    """
    _dopamine_log.append({
        "activity": activity.lower(),
        "energize": max(1, min(10, energize_score)),
        "drain": max(1, min(10, drain_score)),
        "duration_min": duration_minutes,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "net_energy": energize_score - drain_score,
    })

    net = energize_score - drain_score
    if net > 3:
        emoji = "⚡"
        verdict = "ENERGIZING"
    elif net < -3:
        emoji = "🪫"
        verdict = "DRAINING"
    else:
        emoji = "➖"
        verdict = "NEUTRAL"

    output = f"{emoji} Activity logged: {activity} — {verdict}\n"
    output += f"   Energize: {energize_score}/10 | Drain: {drain_score}/10 | Net: {'+' if net > 0 else ''}{net}\n"
    output += f"   Duration: {duration_minutes}m\n"
    output += f"   Energy map entries: {len(_dopamine_log)}"
    return output


@tool
def dopamine_audit() -> str:
    """Analyze your personal energy map — what energizes vs drains you.

    Helps design your week around actual energy patterns.
    """
    if not _dopamine_log:
        return "⚡ No energy data. Use log_energy_activity to start mapping."

    # Aggregate by activity
    by_activity = {}
    for entry in _dopamine_log:
        act = entry["activity"]
        if act not in by_activity:
            by_activity[act] = {"entries": [], "total_min": 0}
        by_activity[act]["entries"].append(entry)
        by_activity[act]["total_min"] += entry["duration_min"]

    # Calculate net energy per activity
    activity_scores = []
    for act, data in by_activity.items():
        avg_net = statistics.mean([e["net_energy"] for e in data["entries"]])
        activity_scores.append((act, avg_net, data["total_min"], len(data["entries"])))

    activity_scores.sort(key=lambda x: -x[1])

    output = "⚡ Dopamine Audit — Personal Energy Map\n"
    output += "━" * 40 + "\n"

    # Energizers
    energizers = [a for a in activity_scores if a[1] > 2]
    drainers = [a for a in activity_scores if a[1] < -2]
    neutral = [a for a in activity_scores if -2 <= a[1] <= 2]

    if energizers:
        output += "\n  ⚡ ENERGIZING activities:\n"
        for act, net, mins, count in energizers:
            output += f"    🔋 {act}: net +{net:.1f} ({count}x, {mins}m total)\n"

    if drainers:
        output += "\n  🪫 DRAINING activities:\n"
        for act, net, mins, count in drainers:
            output += f"    🔌 {act}: net {net:.1f} ({count}x, {mins}m total)\n"

    if neutral:
        output += f"\n  ➖ Neutral: {', '.join([a[0] for a in neutral])}\n"

    # Recommendations
    output += "\n  💡 Design Your Week:\n"
    if energizers:
        output += f"     Start days with: {energizers[0][0]}\n"
    if drainers:
        output += f"     Minimize or batch: {drainers[0][0]}\n"
        output += f"     Follow draining tasks with energizing ones.\n"

    total_energy_min = sum(d["duration_min"] for d in _dopamine_log if d["net_energy"] > 0)
    total_drain_min = sum(d["duration_min"] for d in _dopamine_log if d["net_energy"] < 0)
    output += f"\n  📊 Total: {total_energy_min}m energizing | {total_drain_min}m draining"

    if total_drain_min > total_energy_min * 1.5:
        output += f"\n  [!] Your schedule is net-draining. Restructure for more energizing blocks."

    return output


# ═══════════════════════════════════════════════════════════════════════════════
# SHADOW CALENDAR
# ═══════════════════════════════════════════════════════════════════════════════

@tool
def log_shadow_calendar(
    date: str = "",
    planned_deep_work_hours: float = 0,
    actual_deep_work_hours: float = 0,
    planned_meetings: int = 0,
    actual_meetings: int = 0,
    stolen_by: str = "",
) -> str:
    """Log shadow calendar entry — planned vs actual time usage.

    Tracks how you actually spend time vs how you planned.

    Args:
        date: Date in YYYY-MM-DD format. Defaults to today.
        planned_deep_work_hours: Hours of deep work you planned.
        actual_deep_work_hours: Hours of deep work you actually got.
        planned_meetings: Meetings you planned for.
        actual_meetings: Meetings that actually happened.
        stolen_by: What stole your planned time (e.g., "slack messages, urgent bug").
    """
    entry_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")

    _shadow_calendar.append({
        "date": entry_date,
        "planned_deep_hours": planned_deep_work_hours,
        "actual_deep_hours": actual_deep_work_hours,
        "planned_meetings": planned_meetings,
        "actual_meetings": actual_meetings,
        "stolen_by": stolen_by,
    })

    diff = actual_deep_work_hours - planned_deep_work_hours
    output = f"📅 Shadow Calendar — {entry_date}\n"
    output += f"   Deep work: planned {planned_deep_work_hours}h → actual {actual_deep_work_hours}h"
    output += f" ({'+'if diff>=0 else ''}{diff:.1f}h)\n"
    output += f"   Meetings: planned {planned_meetings} → actual {actual_meetings}\n"
    if stolen_by:
        output += f"   ⏳ Time stolen by: {stolen_by}\n"

    if actual_deep_work_hours < planned_deep_work_hours * 0.5:
        output += f"\n   [!] You got less than half your planned deep work."

    return output


@tool
def shadow_calendar_diff(period: str = "week") -> str:
    """Weekly diff report: planned vs actual time usage.

    Shows recurring patterns of what steals your time.

    Args:
        period: "week" or "all". Default "week".
    """
    if not _shadow_calendar:
        return "📅 No shadow calendar data. Use log_shadow_calendar to track."

    if period == "week":
        week_start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        entries = [e for e in _shadow_calendar if e["date"] >= week_start]
    else:
        entries = _shadow_calendar

    if not entries:
        return f"📅 No data for period '{period}'."

    total_planned = sum(e["planned_deep_hours"] for e in entries)
    total_actual = sum(e["actual_deep_hours"] for e in entries)
    planned_meetings = sum(e["planned_meetings"] for e in entries)
    actual_meetings = sum(e["actual_meetings"] for e in entries)

    # Time thieves
    thieves = {}
    for e in entries:
        if e["stolen_by"]:
            for thief in e["stolen_by"].split(","):
                thief = thief.strip()
                thieves[thief] = thieves.get(thief, 0) + 1

    output = f"📅 Shadow Calendar Diff ({period})\n"
    output += "━" * 40 + "\n"
    output += f"  Deep Work:\n"
    output += f"    Planned: {total_planned:.1f}h\n"
    output += f"    Actual:  {total_actual:.1f}h\n"
    output += f"    Gap:     {total_planned - total_actual:.1f}h lost\n"
    output += f"    Hit rate: {total_actual/max(total_planned,0.1)*100:.0f}%\n"
    output += f"\n  Meetings:\n"
    output += f"    Planned: {planned_meetings}\n"
    output += f"    Actual:  {actual_meetings}\n"

    if thieves:
        output += f"\n  🦹 Top Time Thieves:\n"
        for thief, count in sorted(thieves.items(), key=lambda x: -x[1])[:5]:
            output += f"    • {thief}: {count} times\n"

    pct = total_actual / max(total_planned, 0.1) * 100
    if pct < 50:
        output += f"\n  [!] You planned {total_planned:.0f}h of deep work. You got {total_actual:.0f}h."
        output += f"\n      That's a {100-pct:.0f}% miss rate. Something systemic is wrong."
    elif pct < 75:
        output += f"\n  [~] {100-pct:.0f}% of planned deep work is being stolen. Identify the pattern."

    return output


TOOLS = [
    # Temporal Self Model
    log_daily_context,
    query_timeline,
    # Serendipity Engine
    trigger_serendipity,
    # Cognitive Load Forecaster
    cognitive_load_forecast,
    # Skill Decay Tracker
    register_skill,
    practice_skill,
    skill_decay_report,
    # Decision Journal
    log_decision,
    review_decisions,
    record_decision_outcome,
    # Information Diet
    log_content_consumed,
    information_diet_analysis,
    # Anti-Goals
    log_anti_goal,
    anti_goals_report,
    # Dopamine Audit
    log_energy_activity,
    dopamine_audit,
    # Shadow Calendar
    log_shadow_calendar,
    shadow_calendar_diff,
]
