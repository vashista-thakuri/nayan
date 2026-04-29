"""Google Calendar API integration — refactored from main/google/calendar_service.py.

Changes from original:
- JSON-based token storage (replaces insecure pickle)
- Proper timezone handling via zoneinfo
- Config-driven initialisation
- Structured logging
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from nayan.observability.logging import get_logger

log = get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar"]

_service_instance: Optional["CalendarService"] = None


class CalendarService:
    """Handles Google Calendar authentication and event CRUD."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        project_id: str,
        token_path: Path | None = None,
        timezone: str = "Asia/Kolkata",
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.project_id = project_id
        self.token_path = token_path or Path.home() / ".nayan" / "google_token.json"
        self.tz = ZoneInfo(timezone)
        self.timezone_name = timezone
        self.service = None
        self._authenticate()

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------
    def _authenticate(self) -> bool:
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError:
            log.warning("google_api_libs_not_installed")
            return False

        creds = None

        # Load existing token (JSON)
        if self.token_path.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)
            except Exception as exc:
                log.warning("token_load_failed", error=str(exc))
                creds = None

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception:
                    creds = None

            if not creds:
                client_config = {
                    "installed": {
                        "client_id": self.client_id,
                        "client_secret": self.client_secret,
                        "project_id": self.project_id,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                        "redirect_uris": ["http://localhost"],
                    }
                }
                try:
                    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
                    creds = flow.run_local_server(port=0)
                except Exception as exc:
                    log.error("google_auth_failed", error=str(exc))
                    return False

            # Persist token as JSON
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_path, "w") as f:
                f.write(creds.to_json())

        try:
            self.service = build("calendar", "v3", credentials=creds)
            log.info("google_calendar_connected")
            return True
        except Exception as exc:
            log.error("calendar_build_failed", error=str(exc))
            return False

    # ------------------------------------------------------------------
    # Reminders
    # ------------------------------------------------------------------
    def create_reminder(self, text: str, due: datetime, duration_minutes: int = 15) -> Optional[str]:
        if not self.service:
            return None
        try:
            end = due + timedelta(minutes=duration_minutes)
            event = {
                "summary": f"⏰ Reminder: {text}",
                "description": text,
                "start": {"dateTime": due.isoformat(), "timeZone": self.timezone_name},
                "end": {"dateTime": end.isoformat(), "timeZone": self.timezone_name},
                "reminders": {
                    "useDefault": False,
                    "overrides": [
                        {"method": "popup", "minutes": 0},
                        {"method": "email", "minutes": 10},
                    ],
                },
                "colorId": "11",
            }
            result = self.service.events().insert(calendarId="primary", body=event).execute()
            log.info("reminder_created", event_id=result.get("id"))
            return result.get("id")
        except Exception as exc:
            log.error("reminder_create_failed", error=str(exc))
            return None

    def list_reminders(self, limit: int = 10) -> List[Dict[str, Any]]:
        if not self.service:
            return []
        try:
            now = datetime.now(ZoneInfo("UTC")).isoformat()
            result = (
                self.service.events()
                .list(
                    calendarId="primary",
                    timeMin=now,
                    maxResults=limit,
                    singleEvents=True,
                    orderBy="startTime",
                    q="⏰ Reminder:",
                )
                .execute()
            )
            reminders = []
            for ev in result.get("items", []):
                start = ev["start"].get("dateTime", ev["start"].get("date"))
                text = ev.get("summary", "").replace("⏰ Reminder: ", "")
                reminders.append({"id": ev["id"], "text": text, "due": start, "link": ev.get("htmlLink", "")})
            return reminders
        except Exception as exc:
            log.error("reminders_list_failed", error=str(exc))
            return []

    def delete_reminder(self, event_id: str) -> bool:
        if not self.service:
            return False
        try:
            self.service.events().delete(calendarId="primary", eventId=event_id).execute()
            return True
        except Exception as exc:
            log.error("reminder_delete_failed", error=str(exc))
            return False

    # ------------------------------------------------------------------
    # Meetings
    # ------------------------------------------------------------------
    def create_meeting(
        self,
        title: str,
        start: datetime,
        duration_minutes: int = 60,
        attendees: List[str] | None = None,
        description: str | None = None,
        location: str | None = None,
    ) -> Optional[str]:
        if not self.service:
            return None
        try:
            end = start + timedelta(minutes=duration_minutes)
            event: Dict[str, Any] = {
                "summary": title,
                "start": {"dateTime": start.isoformat(), "timeZone": self.timezone_name},
                "end": {"dateTime": end.isoformat(), "timeZone": self.timezone_name},
                "reminders": {
                    "useDefault": False,
                    "overrides": [{"method": "popup", "minutes": 10}, {"method": "email", "minutes": 30}],
                },
                "colorId": "9",
            }
            if description:
                event["description"] = description
            if location:
                event["location"] = location
            if attendees:
                event["attendees"] = [{"email": e.strip()} for e in attendees]

            result = (
                self.service.events()
                .insert(calendarId="primary", body=event, sendUpdates="all" if attendees else "none")
                .execute()
            )
            log.info("meeting_created", event_id=result.get("id"))
            return result.get("id")
        except Exception as exc:
            log.error("meeting_create_failed", error=str(exc))
            return None

    def list_meetings(self, limit: int = 10) -> List[Dict[str, Any]]:
        if not self.service:
            return []
        try:
            now = datetime.now(ZoneInfo("UTC")).isoformat()
            result = (
                self.service.events()
                .list(
                    calendarId="primary",
                    timeMin=now,
                    maxResults=limit,
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )
            meetings = []
            for ev in result.get("items", []):
                summary = ev.get("summary", "")
                if "⏰ Reminder:" in summary:
                    continue
                start = ev["start"].get("dateTime", ev["start"].get("date"))
                end = ev["end"].get("dateTime", ev["end"].get("date"))
                attendees = [a.get("email", "") for a in ev.get("attendees", [])]
                meetings.append(
                    {
                        "id": ev["id"],
                        "title": summary,
                        "start": start,
                        "end": end,
                        "location": ev.get("location", ""),
                        "description": ev.get("description", ""),
                        "attendees": attendees,
                        "link": ev.get("htmlLink", ""),
                    }
                )
            return meetings
        except Exception as exc:
            log.error("meetings_list_failed", error=str(exc))
            return []

    def delete_meeting(self, event_id: str) -> bool:
        if not self.service:
            return False
        try:
            self.service.events().delete(calendarId="primary", eventId=event_id, sendUpdates="all").execute()
            return True
        except Exception as exc:
            log.error("meeting_delete_failed", error=str(exc))
            return False


# ------------------------------------------------------------------
# Singleton accessor
# ------------------------------------------------------------------


def init_calendar(client_id: str, client_secret: str, project_id: str, timezone: str = "Asia/Kolkata") -> Optional[CalendarService]:
    global _service_instance
    try:
        _service_instance = CalendarService(client_id, client_secret, project_id, timezone=timezone)
        return _service_instance
    except Exception as exc:
        log.error("calendar_init_failed", error=str(exc))
        return None


def get_calendar() -> Optional[CalendarService]:
    return _service_instance
