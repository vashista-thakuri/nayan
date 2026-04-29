"""Body & Vitality tools — health tracking, sleep correlation, nutrition, and recovery.

Treat health data like production metrics: measure, optimize, iterate.
Correlate sleep quality with output, track nutrition, surface patterns.
"""

from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── In-memory health data stores ───────────────────────────────────────────

_sleep_log: list = []  # {date, hours, quality, deep_pct, notes}
_nutrition_log: list = []  # {date, meal, calories, protein, carbs, fat, description}
_exercise_log: list = []  # {date, type, duration_min, intensity, notes}
_mood_log: list = []  # {date, score, energy, focus, notes}
_vitals_log: list = []  # {date, resting_hr, hrv, weight, blood_pressure}
_health_goals: list = []  # {metric, target, current}


@tool
def log_sleep(
    hours: float,
    quality: int = 3,
    deep_sleep_pct: float = 0,
    notes: str = "",
    date: str = "",
) -> str:
    """Log sleep data for pattern analysis and correlation.

    Args:
        hours: Total hours slept (e.g., 7.5).
        quality: Sleep quality 1-5 (1=terrible, 5=excellent). Default 3.
        deep_sleep_pct: Percentage of deep sleep if known (from wearable). Default 0.
        notes: Notes (e.g., "woke up twice", "took melatonin").
        date: Date in YYYY-MM-DD format. Defaults to today.
    """
    entry_date = date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    quality = max(1, min(5, quality))

    _sleep_log.append({
        "date": entry_date,
        "hours": hours,
        "quality": quality,
        "deep_pct": deep_sleep_pct,
        "notes": notes,
    })

    # Calculate weekly average
    week_entries = _sleep_log[-7:]
    avg_hours = statistics.mean([e["hours"] for e in week_entries])
    avg_quality = statistics.mean([e["quality"] for e in week_entries])

    quality_emoji = ["😵", "😴", "😐", "😊", "🌟"][quality - 1]
    output = f"{quality_emoji} Sleep logged: {hours}h (quality {quality}/5)\n"
    output += f"   📅 {entry_date}\n"
    output += f"   📊 7-day avg: {avg_hours:.1f}h | quality: {avg_quality:.1f}/5\n"

    if deep_sleep_pct:
        output += f"   🌙 Deep sleep: {deep_sleep_pct:.0f}%\n"
    if notes:
        output += f"   📝 {notes}\n"

    # Proactive alerts
    if avg_hours < 6.5:
        output += f"\n   [!] ALERT: Weekly average is {avg_hours:.1f}h. This significantly impacts cognitive function."
    elif avg_hours < 7:
        output += f"\n   [~] Pattern: You're averaging {avg_hours:.1f}h. Aim for 7-8h."

    return output


@tool
def log_nutrition(
    description: str,
    calories: int = 0,
    protein_g: float = 0,
    carbs_g: float = 0,
    fat_g: float = 0,
    meal: str = "snack",
) -> str:
    """Log a meal or food intake for nutrition tracking.

    Args:
        description: What you ate (e.g., "chicken breast with rice").
        calories: Estimated calories. 0 if unknown.
        protein_g: Grams of protein. Default 0.
        carbs_g: Grams of carbs. Default 0.
        fat_g: Grams of fat. Default 0.
        meal: Meal type — "breakfast", "lunch", "dinner", "snack". Default "snack".
    """
    entry_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    _nutrition_log.append({
        "date": entry_date,
        "meal": meal,
        "description": description,
        "calories": calories,
        "protein": protein_g,
        "carbs": carbs_g,
        "fat": fat_g,
    })

    # Today's totals
    today_entries = [e for e in _nutrition_log if e["date"] == entry_date]
    total_cal = sum(e["calories"] for e in today_entries)
    total_protein = sum(e["protein"] for e in today_entries)

    output = f"🍽️ Nutrition logged ({meal}): {description}\n"
    if calories:
        output += f"   Calories: {calories} | Protein: {protein_g}g | Carbs: {carbs_g}g | Fat: {fat_g}g\n"
    output += f"   📊 Today's total: {total_cal} cal | {total_protein}g protein ({len(today_entries)} meals)\n"

    if total_cal > 2500:
        output += f"   [~] You're at {total_cal} cal today. Above typical target."

    return output


@tool
def log_exercise(
    exercise_type: str,
    duration_minutes: int,
    intensity: str = "moderate",
    notes: str = "",
) -> str:
    """Log an exercise session for activity tracking.

    Args:
        exercise_type: Type of exercise (e.g., "running", "weights", "yoga", "cycling").
        duration_minutes: Duration in minutes.
        intensity: "light", "moderate", "intense", or "max". Default "moderate".
        notes: Optional notes (e.g., "5K PR", "chest day").
    """
    entry_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    _exercise_log.append({
        "date": entry_date,
        "type": exercise_type,
        "duration_min": duration_minutes,
        "intensity": intensity,
        "notes": notes,
    })

    # Weekly exercise stats
    week_entries = [e for e in _exercise_log[-30:] if e["date"] >= (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")]
    week_minutes = sum(e["duration_min"] for e in week_entries)
    week_sessions = len(week_entries)

    emoji_map = {"light": "🚶", "moderate": "🏃", "intense": "🔥", "max": "⚡"}
    output = f"{emoji_map.get(intensity, '🏃')} Exercise logged: {exercise_type}\n"
    output += f"   Duration: {duration_minutes} min | Intensity: {intensity}\n"
    output += f"   📊 This week: {week_sessions} sessions, {week_minutes} total minutes\n"
    if notes:
        output += f"   📝 {notes}\n"

    # Recovery check
    intense_recent = sum(1 for e in _exercise_log[-3:] if e["intensity"] in ("intense", "max"))
    if intense_recent >= 3:
        output += f"\n   [!] 3 intense sessions in a row. Consider a recovery day."

    return output


@tool
def log_mood(
    score: int,
    energy: int = 3,
    focus: int = 3,
    notes: str = "",
) -> str:
    """Log current mood, energy, and focus levels for pattern tracking.

    Args:
        score: Overall mood 1-5 (1=terrible, 5=excellent).
        energy: Energy level 1-5. Default 3.
        focus: Mental focus/clarity 1-5. Default 3.
        notes: What's affecting your mood (optional).
    """
    entry_date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    score = max(1, min(5, score))
    energy = max(1, min(5, energy))
    focus = max(1, min(5, focus))

    _mood_log.append({
        "date": entry_date,
        "score": score,
        "energy": energy,
        "focus": focus,
        "notes": notes,
    })

    mood_emojis = ["😫", "😞", "😐", "😊", "🌟"]
    output = f"{mood_emojis[score-1]} Mood check-in: {score}/5\n"
    output += f"   ⚡ Energy: {energy}/5 | 🎯 Focus: {focus}/5\n"
    if notes:
        output += f"   📝 {notes}\n"

    # Correlate with sleep if available
    if _sleep_log:
        last_sleep = _sleep_log[-1]
        if focus <= 2 and last_sleep["hours"] < 6.5:
            output += f"\n   [*] Low focus ({focus}/5) correlates with last night's sleep ({last_sleep['hours']}h)."
        elif energy <= 2 and last_sleep["quality"] <= 2:
            output += f"\n   [*] Low energy correlates with poor sleep quality."

    return output


@tool
def log_vitals(
    resting_hr: int = 0,
    hrv: int = 0,
    weight_kg: float = 0,
    blood_pressure: str = "",
    notes: str = "",
) -> str:
    """Log health vitals for trend tracking.

    Args:
        resting_hr: Resting heart rate in BPM. 0 if not measured.
        hrv: Heart rate variability in ms. 0 if not measured.
        weight_kg: Weight in kilograms. 0 if not measured.
        blood_pressure: Blood pressure as "systolic/diastolic" (e.g., "120/80"). Empty if not measured.
        notes: Optional notes.
    """
    entry_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    _vitals_log.append({
        "date": entry_date,
        "resting_hr": resting_hr,
        "hrv": hrv,
        "weight_kg": weight_kg,
        "blood_pressure": blood_pressure,
        "notes": notes,
    })

    output = "❤️ Vitals logged:\n"
    if resting_hr:
        output += f"   Heart rate: {resting_hr} BPM\n"
        # Trend
        hr_entries = [e for e in _vitals_log if e["resting_hr"] > 0]
        if len(hr_entries) > 1:
            prev_avg = statistics.mean([e["resting_hr"] for e in hr_entries[:-1][-7:]])
            diff = resting_hr - prev_avg
            output += f"   Trend: {'↑' if diff > 0 else '↓'}{abs(diff):.0f} vs 7-day avg ({prev_avg:.0f} BPM)\n"
    if hrv:
        output += f"   HRV: {hrv} ms\n"
        if hrv < 30:
            output += f"   [!] Low HRV. Consider rest/recovery today.\n"
    if weight_kg:
        output += f"   Weight: {weight_kg:.1f} kg\n"
    if blood_pressure:
        output += f"   BP: {blood_pressure} mmHg\n"

    return output


@tool
def health_correlations() -> str:
    """Analyze correlations between sleep, exercise, mood, and productivity.

    Surfaces YOUR personal patterns — not generic health advice.
    """
    output = "🔬 Health Correlations Analysis\n"
    output += "━" * 40 + "\n"

    if len(_sleep_log) < 3 and len(_mood_log) < 3:
        return output + "  Need more data. Log at least 3 days of sleep and mood."

    # Sleep vs Focus correlation
    if _sleep_log and _mood_log:
        # Match days
        sleep_by_date = {e["date"]: e for e in _sleep_log}
        good_sleep_focus = []
        bad_sleep_focus = []

        for mood in _mood_log:
            mood_date = mood["date"][:10]
            if mood_date in sleep_by_date:
                sleep = sleep_by_date[mood_date]
                if sleep["hours"] >= 7:
                    good_sleep_focus.append(mood["focus"])
                else:
                    bad_sleep_focus.append(mood["focus"])

        if good_sleep_focus and bad_sleep_focus:
            good_avg = statistics.mean(good_sleep_focus)
            bad_avg = statistics.mean(bad_sleep_focus)
            diff_pct = ((good_avg - bad_avg) / bad_avg * 100) if bad_avg else 0

            output += f"\n  💤 Sleep → Focus Impact:\n"
            output += f"     Good sleep (≥7h): avg focus {good_avg:.1f}/5\n"
            output += f"     Bad sleep (<7h): avg focus {bad_avg:.1f}/5\n"
            output += f"     → Deep work is {diff_pct:.0f}% better after good sleep\n"

    # Exercise vs Energy correlation
    if _exercise_log and _mood_log:
        exercise_dates = set(e["date"] for e in _exercise_log)
        exercise_energy = []
        no_exercise_energy = []

        for mood in _mood_log:
            mood_date = mood["date"][:10]
            if mood_date in exercise_dates:
                exercise_energy.append(mood["energy"])
            else:
                no_exercise_energy.append(mood["energy"])

        if exercise_energy and no_exercise_energy:
            ex_avg = statistics.mean(exercise_energy)
            no_ex_avg = statistics.mean(no_exercise_energy)
            output += f"\n  🏃 Exercise → Energy Impact:\n"
            output += f"     Exercise days: avg energy {ex_avg:.1f}/5\n"
            output += f"     Rest days: avg energy {no_ex_avg:.1f}/5\n"

    # Weekly summary
    if _sleep_log:
        week_sleep = _sleep_log[-7:]
        avg_sleep = statistics.mean([e["hours"] for e in week_sleep])
        output += f"\n  📊 This Week:\n"
        output += f"     Avg sleep: {avg_sleep:.1f}h\n"

        if avg_sleep < 6:
            output += f"     [!] Critical: {avg_sleep:.1f}h average. Cognitive function is degraded.\n"

    if _exercise_log:
        week_ex = [e for e in _exercise_log if e["date"] >= (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")]
        output += f"     Exercise sessions: {len(week_ex)}\n"

    if _mood_log:
        week_mood = _mood_log[-7:]
        avg_mood = statistics.mean([e["score"] for e in week_mood])
        avg_focus = statistics.mean([e["focus"] for e in week_mood])
        output += f"     Avg mood: {avg_mood:.1f}/5 | Avg focus: {avg_focus:.1f}/5\n"

    return output


@tool
def set_health_goal(metric: str, target: str, current: str = "") -> str:
    """Set a health/fitness goal for tracking.

    Args:
        metric: What to track (e.g., "sleep_hours", "weekly_exercise", "weight", "resting_hr").
        target: Target value (e.g., "7.5", "150min", "75kg").
        current: Current baseline value (optional).
    """
    _health_goals.append({
        "metric": metric,
        "target": target,
        "current": current,
        "set_at": datetime.now(timezone.utc).isoformat(),
    })

    output = f"🎯 Health goal set:\n"
    output += f"   Metric: {metric}\n"
    output += f"   Target: {target}\n"
    if current:
        output += f"   Current: {current}\n"
    output += f"   Active goals: {len(_health_goals)}"
    return output


@tool
def health_dashboard() -> str:
    """Show a comprehensive health dashboard with all tracked metrics.

    Overview of sleep, nutrition, exercise, mood, and vitals trends.
    """
    output = "🏥 Health & Vitality Dashboard\n"
    output += "═" * 45 + "\n"

    # Sleep section
    if _sleep_log:
        recent = _sleep_log[-7:]
        avg_h = statistics.mean([e["hours"] for e in recent])
        avg_q = statistics.mean([e["quality"] for e in recent])
        output += f"\n  💤 SLEEP (7-day)\n"
        output += f"     Average: {avg_h:.1f}h | Quality: {avg_q:.1f}/5\n"
        output += f"     Total entries: {len(_sleep_log)}\n"
    else:
        output += f"\n  💤 SLEEP: No data yet\n"

    # Exercise section
    if _exercise_log:
        week = [e for e in _exercise_log if e["date"] >= (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")]
        output += f"\n  🏃 EXERCISE (7-day)\n"
        output += f"     Sessions: {len(week)} | Minutes: {sum(e['duration_min'] for e in week)}\n"
        output += f"     Total entries: {len(_exercise_log)}\n"
    else:
        output += f"\n  🏃 EXERCISE: No data yet\n"

    # Nutrition section
    if _nutrition_log:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_meals = [e for e in _nutrition_log if e["date"] == today]
        output += f"\n  🍎 NUTRITION (today)\n"
        output += f"     Meals: {len(today_meals)} | Cal: {sum(e['calories'] for e in today_meals)}\n"
        output += f"     Total entries: {len(_nutrition_log)}\n"
    else:
        output += f"\n  🍎 NUTRITION: No data yet\n"

    # Mood section
    if _mood_log:
        recent_mood = _mood_log[-7:]
        output += f"\n  😊 MOOD (recent)\n"
        output += f"     Avg: {statistics.mean([e['score'] for e in recent_mood]):.1f}/5\n"
        output += f"     Energy: {statistics.mean([e['energy'] for e in recent_mood]):.1f}/5\n"
        output += f"     Focus: {statistics.mean([e['focus'] for e in recent_mood]):.1f}/5\n"
    else:
        output += f"\n  😊 MOOD: No data yet\n"

    # Goals
    if _health_goals:
        output += f"\n  🎯 GOALS ({len(_health_goals)} active)\n"
        for g in _health_goals:
            output += f"     • {g['metric']}: {g.get('current', '?')} → {g['target']}\n"

    return output


TOOLS = [
    log_sleep,
    log_nutrition,
    log_exercise,
    log_mood,
    log_vitals,
    health_correlations,
    set_health_goal,
    health_dashboard,
]
