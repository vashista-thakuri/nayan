"""Calendar & scheduling tools — meetings and reminders via Google Calendar."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from langchain_core.tools import tool

from nayan.services.google.calendar import get_calendar


# In-memory fallback for when Google Calendar isn't configured
_local_meetings: list = []
_local_reminders: list = []


@tool
def schedule_meeting(
    title: str,
    start_iso: str,
    duration_minutes: int = 60,
    attendees: str = "",
    description: str = "",
    location: str = "",
) -> str:
    """Schedule a meeting in Google Calendar with attendees.

    Args:
        title: Meeting title (e.g., "Team Standup").
        start_iso: Start time in ISO format YYYY-MM-DDTHH:MM (e.g., "2026-05-01T14:30").
        duration_minutes: Duration in minutes. Defaults to 60.
        attendees: Comma-separated email addresses (e.g., "john@co.com, jane@co.com").
        description: Meeting description or agenda.
        location: Physical location or video call link.
    """
    try:
        start_dt = datetime.fromisoformat(start_iso)
    except ValueError:
        return "❌ Invalid datetime format. Use YYYY-MM-DDTHH:MM (e.g., 2026-05-01T14:30)"

    attendee_list = [e.strip() for e in attendees.split(",") if e.strip()] if attendees.strip() else []

    cal = get_calendar()
    if cal:
        event_id = cal.create_meeting(
            title=title,
            start=start_dt,
            duration_minutes=duration_minutes,
            attendees=attendee_list or None,
            description=description or None,
            location=location or None,
        )
        if event_id:
            end_time = start_dt + timedelta(minutes=duration_minutes)
            resp = f"✅ Meeting scheduled in Google Calendar!\n"
            resp += f"📅 {title}\n"
            resp += f"⏰ {start_dt.strftime('%B %d, %Y at %I:%M %p')} – {end_time.strftime('%I:%M %p')}\n"
            resp += f"⏱️  Duration: {duration_minutes} min\n"
            if location:
                resp += f"📍 {location}\n"
            if attendee_list:
                resp += f"👥 Attendees: {', '.join(attendee_list)}\n📧 Invitations sent!\n"
            resp += f"🔑 Event ID: {event_id[:12]}"
            return resp

    # Fallback to local storage
    mid = str(uuid.uuid4())[:8]
    _local_meetings.append({"id": mid, "title": title, "start": start_iso, "duration_minutes": duration_minutes, "attendees": attendee_list})
    return f"⚠️ Calendar unavailable. Meeting stored locally ({mid}): {title} @ {start_iso}"


@tool
def list_meetings(limit: int = 10) -> str:
    """List upcoming meetings from Google Calendar.

    Args:
        limit: Maximum number of meetings to return (default 10).
    """
    cal = get_calendar()
    if cal:
        meetings = cal.list_meetings(limit)
        if meetings:
            lines = []
            for m in meetings:
                try:
                    sdt = datetime.fromisoformat(m["start"].replace("Z", "+00:00"))
                    edt = datetime.fromisoformat(m["end"].replace("Z", "+00:00"))
                    time_str = f"{sdt.strftime('%b %d, %Y %I:%M %p')} – {edt.strftime('%I:%M %p')}"
                except Exception:
                    time_str = f"{m['start']} – {m['end']}"
                info = f"📅 {m['title']}\n   ⏰ {time_str}"
                if m.get("location"):
                    info += f"\n   📍 {m['location']}"
                if m.get("attendees"):
                    info += f"\n   👥 {', '.join(m['attendees'])}"
                lines.append(info)
            return "📆 Upcoming Meetings:\n\n" + "\n\n".join(lines)

    if _local_meetings:
        lines = [f"{m['id']}: {m['title']} @ {m['start']}" for m in sorted(_local_meetings, key=lambda x: x["start"])[:limit]]
        return "⚠️ Local meetings:\n" + "\n".join(lines)
    return "No meetings scheduled."


@tool
def delete_meeting(event_id: str) -> str:
    """Delete a meeting from Google Calendar by event ID.

    Args:
        event_id: The Google Calendar event ID (partial or full).
    """
    cal = get_calendar()
    if cal and cal.delete_meeting(event_id):
        return f"✅ Meeting {event_id} deleted."
    return f"❌ Could not delete meeting {event_id}."


@tool
def add_reminder(text: str, due_iso: str) -> str:
    """Create a reminder in Google Calendar.

    Args:
        text: Reminder description (e.g., "Drink water", "Review PR").
        due_iso: Due time in ISO format YYYY-MM-DDTHH:MM (e.g., "2026-05-01T09:00").
    """
    try:
        due_dt = datetime.fromisoformat(due_iso)
    except ValueError:
        return "❌ Invalid datetime. Use YYYY-MM-DDTHH:MM."

    cal = get_calendar()
    if cal:
        event_id = cal.create_reminder(text, due_dt)
        if event_id:
            return f"✅ Reminder set in Google Calendar!\n📅 '{text}' due {due_iso}\n🔔 Notifications on all devices.\nID: {event_id[:8]}"

    rid = str(uuid.uuid4())[:8]
    _local_reminders.append({"id": rid, "text": text, "due": due_iso})
    return f"⚠️ Calendar unavailable. Reminder stored locally ({rid}): {text} @ {due_iso}"


@tool
def list_reminders(limit: int = 10) -> str:
    """List upcoming reminders from Google Calendar.

    Args:
        limit: Maximum reminders to return (default 10).
    """
    cal = get_calendar()
    if cal:
        reminders = cal.list_reminders(limit)
        if reminders:
            lines = []
            for r in reminders:
                try:
                    dt = datetime.fromisoformat(r["due"].replace("Z", "+00:00"))
                    time_str = dt.strftime("%b %d, %Y at %I:%M %p")
                except Exception:
                    time_str = r["due"]
                lines.append(f"📌 {r['text']}\n   ⏰ {time_str}")
            return "📅 Upcoming Reminders:\n\n" + "\n\n".join(lines)

    if _local_reminders:
        lines = [f"{r['id']}: {r['text']} (due {r['due']})" for r in sorted(_local_reminders, key=lambda x: x["due"])[:limit]]
        return "⚠️ Local reminders:\n" + "\n".join(lines)
    return "No reminders set."


@tool
def delete_reminder(event_id: str) -> str:
    """Delete a reminder from Google Calendar by event ID.

    Args:
        event_id: The Google Calendar event ID.
    """
    cal = get_calendar()
    if cal and cal.delete_reminder(event_id):
        return f"✅ Reminder {event_id} deleted."
    return f"❌ Could not delete reminder {event_id}."


TOOLS = [schedule_meeting, list_meetings, delete_meeting, add_reminder, list_reminders, delete_reminder]
