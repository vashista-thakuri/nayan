"""Google Calendar API integration for cross-platform reminders."""

import os
import pickle
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

load_dotenv(".env")

# Scopes required for Calendar access
SCOPES = ['https://www.googleapis.com/auth/calendar']

# Store token in the same directory
TOKEN_PATH = os.path.join(os.path.dirname(__file__), 'token.pickle')


class CalendarService:
    """Handles Google Calendar authentication and event management."""
    
    def __init__(self):
        """Initialize the calendar service with authentication."""
        self.service = None
        self.authenticate()
    
    def authenticate(self) -> bool:
        """Authenticate with Google Calendar API.
        
        Supports two methods:
        1. Environment variables (GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_PROJECT_ID)
        2. credentials.json file
        
        Returns:
            bool: True if authentication successful, False otherwise.
        """
        creds = None
        
        # Load existing token
        if os.path.exists(TOKEN_PATH):
            with open(TOKEN_PATH, 'rb') as token:
                creds = pickle.load(token)
        
        # If no valid credentials, let user log in
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                except Exception as e:
                    print(f"Token refresh failed: {e}")
                    creds = None
            
            if not creds:
                # Try environment variables first
                client_id = os.getenv('GOOGLE_CLIENT_ID')
                client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
                project_id = os.getenv('GOOGLE_PROJECT_ID')
                
                if client_id and client_secret and project_id:
                    # Create credentials dict from environment variables
                    client_config = {
                        "installed": {
                            "client_id": client_id,
                            "client_secret": client_secret,
                            "project_id": project_id,
                            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                            "token_uri": "https://oauth2.googleapis.com/token",
                            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                            "redirect_uris": ["http://localhost"]
                        }
                    }
                    try:
                        flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
                        creds = flow.run_local_server(port=0)
                    except Exception as e:
                        print(f"Authentication with env vars failed: {e}")
                        return False
                else:
                    print("Error: No Google credentials found.")
                    print("Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_PROJECT_ID in .env")
                    print("OR place credentials.json in the main/ folder")
                    return False
            
            # Save credentials for next run
            with open(TOKEN_PATH, 'wb') as token:
                pickle.dump(creds, token)
        
        try:
            self.service = build('calendar', 'v3', credentials=creds)
            return True
        except Exception as e:
            print(f"Failed to build calendar service: {e}")
            return False
    
    def create_reminder_event(self, text: str, due_datetime: datetime, 
                             duration_minutes: int = 15) -> Optional[str]:
        """Create a calendar event as a reminder.
        
        Args:
            text: Reminder text/description
            due_datetime: When the reminder is due
            duration_minutes: Event duration (default: 15 minutes)
        
        Returns:
            Event ID if successful, None otherwise
        """
        if not self.service:
            return None
        
        try:
            # Get local timezone
            import time
            if time.daylight:
                utc_offset = -time.altzone
            else:
                utc_offset = -time.timezone
            hours, remainder = divmod(abs(utc_offset), 3600)
            minutes = remainder // 60
            tz_string = f"{'+' if utc_offset >= 0 else '-'}{hours:02d}:{minutes:02d}"
            
            # Calculate end time
            end_time = due_datetime + timedelta(minutes=duration_minutes)
            
            # Create event with proper timezone
            event = {
                'summary': f'⏰ Reminder: {text}',
                'description': text,
                'start': {
                    'dateTime': due_datetime.isoformat(),
                    'timeZone': 'Asia/Kolkata',  # Indian Standard Time
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': 0},  # Popup at event time
                        {'method': 'email', 'minutes': 10},  # Email 10 min before
                    ],
                },
                'colorId': '11',  # Red color for visibility
            }
            
            result = self.service.events().insert(
                calendarId='primary',
                body=event
            ).execute()
            
            return result.get('id')
        
        except HttpError as error:
            print(f"Calendar API error: {error}")
            return None
        except Exception as e:
            print(f"Failed to create reminder: {e}")
            return None
    
    def list_upcoming_reminders(self, limit: int = 10) -> List[Dict]:
        """List upcoming reminder events.
        
        Args:
            limit: Maximum number of reminders to return
        
        Returns:
            List of reminder dictionaries with id, text, and due time
        """
        if not self.service:
            return []
        
        try:
            # Get events from now onwards
            now = datetime.utcnow().isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=now,
                maxResults=limit,
                singleEvents=True,
                orderBy='startTime',
                q='⏰ Reminder:'  # Filter for reminder events
            ).execute()
            
            events = events_result.get('items', [])
            
            reminders = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                summary = event.get('summary', '')
                
                # Extract reminder text (remove prefix)
                text = summary.replace('⏰ Reminder: ', '')
                
                reminders.append({
                    'id': event['id'],
                    'text': text,
                    'due': start,
                    'link': event.get('htmlLink', '')
                })
            
            return reminders
        
        except HttpError as error:
            print(f"Calendar API error: {error}")
            return []
        except Exception as e:
            print(f"Failed to list reminders: {e}")
            return []
    
    def delete_reminder(self, event_id: str) -> bool:
        """Delete a reminder event.
        
        Args:
            event_id: Google Calendar event ID
        
        Returns:
            True if deleted successfully, False otherwise
        """
        if not self.service:
            return False
        
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id
            ).execute()
            return True
        except HttpError as error:
            print(f"Calendar API error: {error}")
            return False
        except Exception as e:
            print(f"Failed to delete reminder: {e}")
            return False
    
    def create_meeting_event(self, title: str, start_datetime: datetime, 
                            duration_minutes: int = 60, 
                            attendees: Optional[List[str]] = None,
                            description: Optional[str] = None,
                            location: Optional[str] = None) -> Optional[str]:
        """Create a calendar meeting event with attendees.
        
        Args:
            title: Meeting title/summary
            start_datetime: Meeting start time
            duration_minutes: Meeting duration in minutes (default: 60)
            attendees: List of attendee email addresses
            description: Meeting description/agenda
            location: Meeting location (physical or virtual link)
        
        Returns:
            Event ID if successful, None otherwise
        """
        if not self.service:
            return None
        
        try:
            # Calculate end time
            end_time = start_datetime + timedelta(minutes=duration_minutes)
            
            # Build event object
            event = {
                'summary': title,
                'start': {
                    'dateTime': start_datetime.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'popup', 'minutes': 10},
                        {'method': 'email', 'minutes': 30},
                    ],
                },
                'colorId': '9',  # Blue color for meetings
            }
            
            # Add optional fields
            if description:
                event['description'] = description
            
            if location:
                event['location'] = location
            
            if attendees:
                event['attendees'] = [{'email': email.strip()} for email in attendees]
                # Send notifications to attendees
                event['sendUpdates'] = 'all'
            
            result = self.service.events().insert(
                calendarId='primary',
                body=event,
                sendUpdates='all' if attendees else 'none'
            ).execute()
            
            return result.get('id')
        
        except HttpError as error:
            print(f"Calendar API error: {error}")
            return None
        except Exception as e:
            print(f"Failed to create meeting: {e}")
            return None
    
    def list_upcoming_meetings(self, limit: int = 10) -> List[Dict]:
        """List upcoming meeting events.
        
        Args:
            limit: Maximum number of meetings to return
        
        Returns:
            List of meeting dictionaries with details
        """
        if not self.service:
            return []
        
        try:
            # Get events from now onwards
            now = datetime.utcnow().isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=now,
                maxResults=limit,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            meetings = []
            for event in events:
                # Skip reminder events
                summary = event.get('summary', '')
                if '⏰ Reminder:' in summary:
                    continue
                
                start = event['start'].get('dateTime', event['start'].get('date'))
                end = event['end'].get('dateTime', event['end'].get('date'))
                
                attendees = []
                if 'attendees' in event:
                    attendees = [a.get('email', '') for a in event['attendees']]
                
                meetings.append({
                    'id': event['id'],
                    'title': summary,
                    'start': start,
                    'end': end,
                    'location': event.get('location', ''),
                    'description': event.get('description', ''),
                    'attendees': attendees,
                    'link': event.get('htmlLink', '')
                })
            
            return meetings
        
        except HttpError as error:
            print(f"Calendar API error: {error}")
            return []
        except Exception as e:
            print(f"Failed to list meetings: {e}")
            return []
    
    def delete_meeting(self, event_id: str) -> bool:
        """Delete a meeting event.
        
        Args:
            event_id: Google Calendar event ID
        
        Returns:
            True if deleted successfully, False otherwise
        """
        if not self.service:
            return False
        
        try:
            self.service.events().delete(
                calendarId='primary',
                eventId=event_id,
                sendUpdates='all'  # Notify attendees
            ).execute()
            return True
        except HttpError as error:
            print(f"Calendar API error: {error}")
            return False
        except Exception as e:
            print(f"Failed to delete meeting: {e}")
            return False


# Singleton instance
_calendar_service = None


def get_calendar_service() -> Optional[CalendarService]:
    """Get or create the calendar service singleton.
    
    Returns:
        CalendarService instance or None if initialization fails
    """
    global _calendar_service
    
    if _calendar_service is None:
        try:
            _calendar_service = CalendarService()
        except Exception as e:
            print(f"Failed to initialize calendar service: {e}")
            return None
    
    return _calendar_service
