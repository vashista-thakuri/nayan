"""Time & Focus tools — calendar auditing, deep work protection, and time tracking.

Your calendar is the truth. Make it reflect reality.
Audit time allocation, detect overload, protect deep work, track actual vs planned.
"""

from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── In-memory time tracking stores ─────────────────────────────────────────

_time_blocks: list = []  # {date, start, end, activity, category, planned}
_deep_work_blocks: list = []  # {date, start, end, protected, interruptions}
_pomodoros: list = []  # {date, start, task, completed, duration_min}
_focus_sessions: list = []  # {date, planned_hours, actual_hours, stolen_by}
_priorities: list = []  # {name, weight, category}


@tool
def log_time_block(
    activity: str,
    duration_minutes: int,
    category: str = "work",
    planned: bool = True,
    notes: str = "",
) -> str:
    """Log how you actually spent a time block (shadow calendar).

    Track where your time really goes vs how you planned it.

    Args:
        activity: What you did (e.g., "code review", "meeting with X", "scrolling Twitter").
        duration_minutes: How long in minutes.
        category: Category — "deep_work", "meetings", "admin", "breaks", "distraction", "personal". Default "work".
        planned: Whether this was planned or reactive. Default True.
        notes: Optional notes.
    """
    now = datetime.now(timezone.utc)
    entry = {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M"),
        "activity": activity,
        "duration_min": duration_minutes,
        "category": category,
        "planned": planned,
        "notes": notes,
    }
    _time_blocks.append(entry)

    # Today's stats
    today = now.strftime("%Y-%m-%d")
    today_blocks = [b for b in _time_blocks if b["date"] == today]
    total_min = sum(b["duration_min"] for b in today_blocks)
    planned_min = sum(b["duration_min"] for b in today_blocks if b["planned"])
    unplanned_min = total_min - planned_min

    output = f"⏱️ Time block logged: {activity}\n"
    output += f"   Duration: {duration_minutes} min | Category: {category}\n"
    output += f"   Planned: {'✅' if planned else '❌ reactive'}\n"
    output += f"   📊 Today: {total_min // 60}h {total_min % 60}m tracked ({planned_min}m planned, {unplanned_min}m reactive)\n"

    if unplanned_min > planned_min and total_min > 120:
        output += f"\n   [!] More reactive time than planned time today. You're in firefighting mode."

    return output


@tool
def start_deep_work(task: str, planned_minutes: int = 90) -> str:
    """Start a protected deep work session.

    Begins a time-boxed deep work block. Use end_deep_work to complete it.

    Args:
        task: What you're focusing on (e.g., "implement auth module").
        planned_minutes: Planned duration in minutes. Default 90.
    """
    now = datetime.now(timezone.utc)
    _deep_work_blocks.append({
        "date": now.strftime("%Y-%m-%d"),
        "start": now.isoformat(),
        "task": task,
        "planned_min": planned_minutes,
        "end": None,
        "actual_min": 0,
        "interruptions": 0,
        "completed": False,
    })

    end_time = now + timedelta(minutes=planned_minutes)
    output = f"🎯 Deep Work Session Started\n"
    output += f"   Task: {task}\n"
    output += f"   Duration: {planned_minutes} min\n"
    output += f"   Protected until: {end_time.strftime('%H:%M')} UTC\n"
    output += f"   🛡️ All non-urgent notifications should be silenced.\n"
    output += f"\n   Use end_deep_work when done."
    return output


@tool
def end_deep_work(interruptions: int = 0, output_quality: int = 3, notes: str = "") -> str:
    """End the current deep work session and log results.

    Args:
        interruptions: Number of times you were interrupted.
        output_quality: Quality of output 1-5 (1=poor, 5=excellent). Default 3.
        notes: Reflection on the session.
    """
    if not _deep_work_blocks or _deep_work_blocks[-1]["completed"]:
        return "❌ No active deep work session to end."

    session = _deep_work_blocks[-1]
    now = datetime.now(timezone.utc)
    start = datetime.fromisoformat(session["start"])
    actual_min = (now - start).total_seconds() / 60

    session["end"] = now.isoformat()
    session["actual_min"] = actual_min
    session["interruptions"] = interruptions
    session["completed"] = True
    session["quality"] = output_quality

    # Stats
    total_sessions = len([b for b in _deep_work_blocks if b["completed"]])
    avg_quality = statistics.mean([b.get("quality", 3) for b in _deep_work_blocks if b["completed"]])

    output = f"✅ Deep Work Session Complete!\n"
    output += f"   Task: {session['task']}\n"
    output += f"   Planned: {session['planned_min']}m | Actual: {actual_min:.0f}m\n"
    output += f"   Interruptions: {interruptions}\n"
    output += f"   Output quality: {'⭐' * output_quality}\n"
    output += f"   📊 Total sessions: {total_sessions} | Avg quality: {avg_quality:.1f}/5\n"

    if interruptions > 3:
        output += f"\n   [!] {interruptions} interruptions! Protect your deep work time more aggressively."
    if actual_min < session["planned_min"] * 0.6:
        output += f"\n   [~] You ended {session['planned_min'] - actual_min:.0f}m early. Was the task easier or did focus drop?"

    return output


@tool
def start_pomodoro(task: str, duration_minutes: int = 25) -> str:
    """Start a Pomodoro focus timer.

    Args:
        task: What to focus on during this pomodoro.
        duration_minutes: Duration in minutes (default 25, classic Pomodoro).
    """
    now = datetime.now(timezone.utc)
    _pomodoros.append({
        "date": now.strftime("%Y-%m-%d"),
        "start": now.isoformat(),
        "task": task,
        "duration_min": duration_minutes,
        "completed": False,
    })

    end_time = now + timedelta(minutes=duration_minutes)
    today_completed = sum(1 for p in _pomodoros if p["date"] == now.strftime("%Y-%m-%d") and p["completed"])

    output = f"🍅 Pomodoro Started!\n"
    output += f"   Task: {task}\n"
    output += f"   Timer: {duration_minutes} minutes\n"
    output += f"   Ends at: {end_time.strftime('%H:%M')} UTC\n"
    output += f"   Today's completed: {today_completed} pomodoros\n"
    output += f"\n   Focus. No distractions. You got this."
    return output


@tool
def complete_pomodoro(notes: str = "") -> str:
    """Mark the current Pomodoro as completed.

    Args:
        notes: What you accomplished in this session.
    """
    if not _pomodoros or _pomodoros[-1]["completed"]:
        return "❌ No active Pomodoro to complete."

    _pomodoros[-1]["completed"] = True
    _pomodoros[-1]["notes"] = notes

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_completed = sum(1 for p in _pomodoros if p["date"] == today and p["completed"])
    total_min = sum(p["duration_min"] for p in _pomodoros if p["date"] == today and p["completed"])

    output = f"🍅✅ Pomodoro Complete!\n"
    output += f"   Task: {_pomodoros[-1]['task']}\n"
    output += f"   Today: {today_completed} pomodoros ({total_min} minutes of focus)\n"
    if notes:
        output += f"   📝 {notes}\n"
    output += f"\n   Take a 5-minute break. Then go again. 💪"
    return output


@tool
def time_audit(period: str = "today") -> str:
    """Audit how your time was actually spent vs planned.

    Compare planned and actual time use. Identify what's stealing time.

    Args:
        period: "today", "week", or "all". Default "today".
    """
    if not _time_blocks:
        return "📊 No time data logged yet. Use log_time_block to track your time."

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if period == "today":
        blocks = [b for b in _time_blocks if b["date"] == today]
    elif period == "week":
        week_start = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
        blocks = [b for b in _time_blocks if b["date"] >= week_start]
    else:
        blocks = _time_blocks

    if not blocks:
        return f"📊 No time data for '{period}'."

    # Category breakdown
    by_category = {}
    planned_total = 0
    reactive_total = 0

    for b in blocks:
        cat = b["category"]
        by_category[cat] = by_category.get(cat, 0) + b["duration_min"]
        if b["planned"]:
            planned_total += b["duration_min"]
        else:
            reactive_total += b["duration_min"]

    total_min = sum(by_category.values())
    total_hours = total_min / 60

    output = f"📊 Time Audit ({period})\n"
    output += "━" * 40 + "\n"
    output += f"  Total tracked: {total_hours:.1f}h ({total_min}m)\n"
    output += f"  Planned: {planned_total}m | Reactive: {reactive_total}m\n\n"

    output += "  Category Breakdown:\n"
    for cat, mins in sorted(by_category.items(), key=lambda x: -x[1]):
        pct = mins / total_min * 100
        bar = "█" * int(pct / 5)
        output += f"    {cat:15s}: {mins:4d}m ({pct:4.1f}%) {bar}\n"

    # Deep work ratio
    deep_min = by_category.get("deep_work", 0)
    meeting_min = by_category.get("meetings", 0)
    if total_min > 0:
        output += f"\n  Deep work ratio: {deep_min/total_min*100:.0f}%\n"
        output += f"  Meeting load: {meeting_min/total_min*100:.0f}%\n"

    if reactive_total > planned_total:
        output += f"\n  [!] More reactive ({reactive_total}m) than planned ({planned_total}m) time."
        output += f"\n      You're living in response mode."

    return output


@tool
def meeting_load_analysis(day: str = "") -> str:
    """Analyze meeting load for a given day and detect overload.

    Args:
        day: Date in YYYY-MM-DD format. Defaults to today.
    """
    target_day = day or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    meetings = [b for b in _time_blocks if b["date"] == target_day and b["category"] == "meetings"]

    if not meetings:
        return f"📅 No meetings logged for {target_day}. Looks clear!"

    total_meeting_min = sum(m["duration_min"] for m in meetings)
    count = len(meetings)

    output = f"📅 Meeting Load Analysis — {target_day}\n"
    output += "━" * 40 + "\n"
    output += f"  Meetings: {count}\n"
    output += f"  Total time: {total_meeting_min}m ({total_meeting_min/60:.1f}h)\n"

    # Context switching penalty
    context_switch_min = max(0, (count - 1) * 15)  # 15 min penalty per switch
    effective_lost = total_meeting_min + context_switch_min

    output += f"  Context switch penalty: ~{context_switch_min}m\n"
    output += f"  Effective time lost: {effective_lost}m ({effective_lost/60:.1f}h)\n"

    # Available deep work time (assuming 8hr day)
    available = max(0, 480 - effective_lost)
    output += f"  Available for deep work: {available}m ({available/60:.1f}h)\n"

    for m in meetings:
        output += f"\n    • {m['activity']} ({m['duration_min']}m)"

    if count >= 6:
        output += f"\n\n  [!] {count} meetings! You won't ship anything. Consider rescheduling."
    elif count >= 4:
        output += f"\n\n  [~] {count} meetings is heavy. Protect at least 2h of unbroken focus."

    return output


@tool
def set_priority(name: str, weight: int = 5, category: str = "general") -> str:
    """Set a stated priority for time allocation auditing.

    Your priorities are compared against actual time spent to detect misalignment.

    Args:
        name: Priority name (e.g., "deep coding work", "exercise", "family time").
        weight: Importance weight 1-10 (10=highest). Default 5.
        category: Maps to time categories for comparison. Default "general".
    """
    _priorities.append({
        "name": name,
        "weight": max(1, min(10, weight)),
        "category": category,
        "set_at": datetime.now(timezone.utc).isoformat(),
    })

    output = f"🎯 Priority set: {name}\n"
    output += f"   Weight: {'⭐' * min(weight, 5)} ({weight}/10)\n"
    output += f"   Category: {category}\n"
    output += f"   Active priorities: {len(_priorities)}"
    return output


@tool
def priority_alignment_check() -> str:
    """Check if actual time allocation matches stated priorities.

    Detect when your behavior doesn't match your stated values.
    """
    if not _priorities:
        return "🎯 No priorities set. Use set_priority first."
    if not _time_blocks:
        return "📊 No time data. Log time blocks to enable alignment check."

    # Calculate time per category
    by_category = {}
    for b in _time_blocks:
        cat = b["category"]
        by_category[cat] = by_category.get(cat, 0) + b["duration_min"]

    total_min = sum(by_category.values()) or 1

    output = "🎯 Priority vs Reality Alignment\n"
    output += "━" * 40 + "\n\n"

    misaligned = []
    for p in sorted(_priorities, key=lambda x: -x["weight"]):
        actual_min = by_category.get(p["category"], 0)
        actual_pct = actual_min / total_min * 100
        expected_pct = p["weight"] / sum(x["weight"] for x in _priorities) * 100

        gap = actual_pct - expected_pct
        status = "✅" if abs(gap) < 10 else ("⚠️" if gap < 0 else "📈")

        output += f"  {status} {p['name']}\n"
        output += f"     Priority: {p['weight']}/10 (expected ~{expected_pct:.0f}%)\n"
        output += f"     Actual: {actual_pct:.0f}% ({actual_min}m)\n"
        output += f"     Gap: {'+' if gap >= 0 else ''}{gap:.0f}%\n\n"

        if gap < -15:
            misaligned.append(p["name"])

    if misaligned:
        output += f"\n  [!] Misaligned priorities: {', '.join(misaligned)}"
        output += f"\n      Your time doesn't reflect what you say matters."

    return output


@tool
def focus_score_today() -> str:
    """Calculate today's focus score based on deep work, interruptions, and time tracking."""
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Deep work sessions today
    today_deep = [b for b in _deep_work_blocks if b["date"] == today and b["completed"]]
    deep_minutes = sum(b.get("actual_min", 0) for b in today_deep)
    avg_quality = statistics.mean([b.get("quality", 3) for b in today_deep]) if today_deep else 0

    # Pomodoros today
    today_pom = [p for p in _pomodoros if p["date"] == today and p["completed"]]
    pom_minutes = sum(p["duration_min"] for p in today_pom)

    # Time blocks
    today_blocks = [b for b in _time_blocks if b["date"] == today]
    total_tracked = sum(b["duration_min"] for b in today_blocks)
    distraction_min = sum(b["duration_min"] for b in today_blocks if b["category"] == "distraction")

    # Calculate score (0-100)
    focus_min = deep_minutes + pom_minutes
    score = min(100, int(
        (focus_min / max(total_tracked, 1)) * 50 +  # Focus ratio
        avg_quality * 10 +  # Quality bonus
        min(len(today_deep), 3) * 5 +  # Session bonus
        max(0, 20 - distraction_min // 5)  # Distraction penalty
    ))

    # Color code
    if score >= 75:
        emoji, grade = "🟢", "PEAK"
    elif score >= 50:
        emoji, grade = "🟡", "MODERATE"
    else:
        emoji, grade = "🔴", "PROTECT"

    output = f"{emoji} Focus Score: {score}/100 ({grade})\n"
    output += "━" * 35 + "\n"
    output += f"  Deep work: {deep_minutes:.0f}m across {len(today_deep)} sessions\n"
    output += f"  Pomodoros: {len(today_pom)} ({pom_minutes}m)\n"
    output += f"  Total tracked: {total_tracked}m\n"
    output += f"  Distractions: {distraction_min}m\n"

    if score < 50:
        output += f"\n  [!] Low focus day. What's stealing your attention?"

    return output


TOOLS = [
    log_time_block,
    start_deep_work,
    end_deep_work,
    start_pomodoro,
    complete_pomodoro,
    time_audit,
    meeting_load_analysis,
    set_priority,
    priority_alignment_check,
    focus_score_today,
]
