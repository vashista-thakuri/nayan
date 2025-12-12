from mcp.server.fastmcp import FastMCP
from datetime import datetime, timedelta
import uuid
import random
import re
import os
import sys
import requests
from typing import Dict, List
from twilio.rest import Client
from twilio.http.http_client import TwilioHttpClient
from dotenv import load_dotenv
import urllib3

# Suppress SSL warnings for corporate network environments
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv(".env")

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Helper Packages
from main.google.calendar_service import get_calendar_service

mcp = FastMCP("nayan")

account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
twilio_phone_number = os.environ.get("TWILIO_PHONE_NUMBER")

if account_sid and auth_token:
    http_client = TwilioHttpClient()
    http_client.session.verify = False
    twilio_client = Client(account_sid, auth_token, http_client=http_client)
else:
    twilio_client = None

# News API Configuration - NewsAPI.org (Free tier: 100 requests/day)
newsapi_key = os.environ.get("NEWSAPI_KEY")
newsapi_endpoint = "https://newsapi.org/v2/everything"

# Web Search API Configuration - SearchAPI.io
searchapi_key = os.environ.get("SEARCHAPI_API_KEY")
searchapi_endpoint = "https://www.searchapi.io/api/v1/search"

STATE = {
    "meetings": [],  
    "reminders": [], 
    "pipelines": {}, 
    "messages": [],  
    "devices": {}, 
}

# ---------------- Utilities ----------------
@mcp.tool()
def get_current_time() -> str:
    """Get the current date and time in IST (Indian Standard Time).

    Returns the current system time formatted for India timezone.
    Use this when you need to calculate reminder times or schedule events.

    Returns:
        str: Current date and time in ISO format with timezone info.
    """
    now = datetime.now()
    return f"Current time: {now.strftime('%Y-%m-%d %H:%M:%S')} IST (Asia/Kolkata)"

@mcp.tool()
def get_day_of_week(date_string: str) -> str:
    """Get the day of the week for any date.
    
    Use this tool to accurately determine what day of the week a specific date falls on.
    This is essential for calendar operations and scheduling tasks.
    
    Args:
        date_string (str): Date in YYYY-MM-DD format (e.g., '2026-01-05')
    
    Returns:
        str: The day of the week with full date (e.g., 'Monday, January 5, 2026')
    """
    try:
        date_obj = datetime.strptime(date_string, '%Y-%m-%d')
        return date_obj.strftime('%A, %B %d, %Y')
    except ValueError as e:
        return f"Error: Invalid date format. Please use YYYY-MM-DD format. Error: {str(e)}"

# ---------------- Communication ----------------
@mcp.tool()
def call_phone_number(phone_number: str, message: str = "Hello, this is a call from Nayan AI assistant.") -> str:
    """Place a phone call using Twilio.

    Initiates an actual phone call through Twilio API. The call will use text-to-speech
    to deliver the specified message.

    Args:
        phone_number (str): The destination phone number in E.164 format (e.g., +919876543210).
        message (str): The message to speak during the call. Defaults to a greeting.

    Returns:
        str: A status message with the call SID if successful, or an error message.
    """
    if not twilio_client:
        return "Error: Twilio is not configured. Please check your environment variables."
    
    if not twilio_phone_number:
        return "Error: TWILIO_PHONE_NUMBER not set in environment variables."
    
    try:
        twiml = f"<Response><Say>{message}</Say></Response>"
        call = twilio_client.calls.create(
            twiml=twiml,
            to=phone_number,
            from_=twilio_phone_number,
        )
        return f"Call initiated successfully to {phone_number}. Call SID: {call.sid}"
    except Exception as e:
        return f"Failed to place call to {phone_number}: {str(e)}"

@mcp.tool()
def call_contact(name: str, message: str = "Hello, this is a call from Nayan AI assistant.") -> str:
    """Call a contact from your contact list using Twilio.

    Looks up the contact by name and places a phone call using Twilio.

    Args:
        name (str): Contact's name (e.g., 'Mira'). Case-insensitive.
        message (str): The message to speak during the call. Defaults to a greeting.

    Returns:
        str: Status message indicating call success or failure.
    """
    contacts = {
        "vashista": "+918016893838",
        "ananya": "+919018018018",
        "marc": "+919158618018",
    }
    key = name.lower()
    if key not in contacts:
        return f"No contact information found for {name}. Available contacts: {', '.join(c.capitalize() for c in contacts.keys())}"
    
    phone_number = contacts[key]
    return call_phone_number(phone_number, message)

@mcp.tool()
def list_contacts() -> str:
    """List all available contacts in the directory.

    Returns:
        str: Formatted list of all contacts with their information.
    """
    contacts = {
        "Vashista": "+8016893838",
        "ananya": "+919018018018",
        "marc": "+919158618018",
    }
    if not contacts:
        return "No contacts available."
    lines = [f"- {name.capitalize()}: {phone}" for name, phone in contacts.items()]
    return "Available Contacts:\n" + "\n".join(lines)

@mcp.tool()
def send_message(contact: str, message: str) -> str:
    """Send an SMS message to a contact using Twilio.

    Sends an actual SMS through Twilio API. Also logs the message to in-memory state.

    Args:
        contact (str): Recipient identifier (name, phone number, or handle). 
                      Can be a contact name or phone number in E.164 format.
        message (str): Body/content of the message.

    Returns:
        str: Confirmation string with message SID if successful, or error message.
    """
    if not twilio_client:
        return "Error: Twilio is not configured. Please check your environment variables."
    
    if not twilio_phone_number:
        return "Error: TWILIO_PHONE_NUMBER not set in environment variables."
    
    # Check if contact is a name in contacts list
    contacts = {
        "vashista": "+918016893838",
        "ananya": "+919018018018",
        "marc": "+919158618018",
    }
    
    # Resolve contact name to phone number if needed
    phone_number = contact
    if contact.lower() in contacts:
        phone_number = contacts[contact.lower()]
    elif not contact.startswith('+'):
        return f"Contact '{contact}' not found. Use a phone number in E.164 format (e.g., +919876543210) or a known contact name."
    
    try:
        sms = twilio_client.messages.create(
            body=message,
            from_=twilio_phone_number,
            to=phone_number
        )
        STATE["messages"].append({"contact": contact, "message": message, "sid": sms.sid})
        return f"Message sent to {contact} ({phone_number}). Message SID: {sms.sid}"
    except Exception as e:
        return f"Failed to send message to {contact}: {str(e)}"

# ---------------- Scheduling ----------------
@mcp.tool()
def schedule_meeting(
    title: str, 
    start_iso: str, 
    duration_minutes: int = 60, 
    attendees: str = "",
    description: str = "",
    location: str = ""
) -> str:
    """Schedule a meeting in Google Calendar with attendees.

    Creates a meeting event in your Google Calendar and automatically sends
    invitations to all attendees. Supports physical locations or video call links.

    Args:
        title (str): Meeting title/subject (e.g., "Team Standup", "Project Review").
        start_iso (str): Start time in ISO format (YYYY-MM-DDTHH:MM[:SS]).
                        Example: "2025-12-13T14:30" for Dec 13, 2025 at 2:30 PM.
        duration_minutes (int, optional): Meeting duration in minutes. Defaults to 60.
        attendees (str, optional): Comma-separated email addresses of attendees.
                                   Example: "john@example.com, jane@company.com".
        description (str, optional): Meeting description, agenda, or notes.
        location (str, optional): Meeting location (room name, address, or video link).

    Returns:
        str: Success message with meeting details and attendee notifications,
             or error message if scheduling fails.
    """
    try:
        start_datetime = datetime.fromisoformat(start_iso)
    except ValueError:
        return "❌ Invalid datetime format. Use ISO format: YYYY-MM-DDTHH:MM (e.g., 2025-12-13T14:30)"
    
    # Parse attendees
    attendee_list = []
    if attendees.strip():
        attendee_list = [email.strip() for email in attendees.split(",") if email.strip()]
    
    # Try Google Calendar
    calendar = get_calendar_service()
    if calendar:
        event_id = calendar.create_meeting_event(
            title=title,
            start_datetime=start_datetime,
            duration_minutes=duration_minutes,
            attendees=attendee_list if attendee_list else None,
            description=description if description else None,
            location=location if location else None
        )
        
        if event_id:
            end_time = start_datetime + timedelta(minutes=duration_minutes)
            response = f"✅ **Meeting scheduled in Google Calendar!**\n\n"
            response += f"📅 **{title}**\n"
            response += f"⏰ {start_datetime.strftime('%B %d, %Y at %I:%M %p')} - {end_time.strftime('%I:%M %p')}\n"
            response += f"⏱️  Duration: {duration_minutes} minutes\n"
            
            if location:
                response += f"📍 Location: {location}\n"
            
            if attendee_list:
                response += f"👥 Attendees ({len(attendee_list)}):\n"
                for email in attendee_list:
                    response += f"   • {email}\n"
                response += f"\n📧 Calendar invitations sent to all attendees!\n"
            
            if description:
                response += f"\n📝 Description: {description}\n"
            
            response += f"\n🔑 Event ID: {event_id[:12]}"
            return response
        else:
            # Fallback to local storage
            meeting_id = str(uuid.uuid4())[:8]
            entry = {
                "id": meeting_id,
                "title": title,
                "start": start_iso,
                "duration_minutes": duration_minutes,
                "attendees": attendee_list,
                "description": description,
                "location": location,
            }
            STATE["meetings"].append(entry)
            return f"⚠️ Calendar API unavailable. Meeting stored locally ({meeting_id}).\nTitle: {title}\nStart: {start_iso}\nDuration: {duration_minutes}m\nAttendees: {', '.join(attendee_list) if attendee_list else 'None'}"
    else:
        # Fallback to local storage
        meeting_id = str(uuid.uuid4())[:8]
        entry = {
            "id": meeting_id,
            "title": title,
            "start": start_iso,
            "duration_minutes": duration_minutes,
            "attendees": attendee_list,
            "description": description,
            "location": location,
        }
        STATE["meetings"].append(entry)
        return f"⚠️ Google Calendar not configured. Meeting stored locally ({meeting_id}).\nSet up Calendar API for proper scheduling and invitations."

@mcp.tool()
def list_meetings(limit: int = 10) -> str:
    """List upcoming meetings from Google Calendar.

    Retrieves scheduled meetings from your Google Calendar with full details
    including attendees, location, and descriptions.

    Args:
        limit (int, optional): Max number of meetings to return. Defaults to 10.

    Returns:
        str: Formatted list of upcoming meetings with all details,
             or message if none found.
    """
    # Try Google Calendar first
    calendar = get_calendar_service()
    if calendar:
        meetings = calendar.list_upcoming_meetings(limit)
        if meetings:
            lines = []
            for m in meetings:
                # Format datetime
                try:
                    start_dt = datetime.fromisoformat(m['start'].replace('Z', '+00:00'))
                    end_dt = datetime.fromisoformat(m['end'].replace('Z', '+00:00'))
                    time_str = f"{start_dt.strftime('%b %d, %Y at %I:%M %p')} - {end_dt.strftime('%I:%M %p')}"
                except:
                    time_str = f"{m['start']} - {m['end']}"
                
                meeting_info = f"📅 **{m['title']}**\n"
                meeting_info += f"   ⏰ {time_str}\n"
                
                if m['location']:
                    meeting_info += f"   📍 {m['location']}\n"
                
                if m['attendees']:
                    meeting_info += f"   👥 Attendees: {', '.join(m['attendees'])}\n"
                
                if m['description']:
                    desc_preview = m['description'][:100] + '...' if len(m['description']) > 100 else m['description']
                    meeting_info += f"   📝 {desc_preview}\n"
                
                meeting_info += f"   🔗 {m['link']}"
                lines.append(meeting_info)
            
            return f"📆 **Upcoming Meetings from Google Calendar:**\n\n" + "\n\n".join(lines)
        else:
            # Check local storage
            if STATE["meetings"]:
                upcoming = sorted(STATE["meetings"], key=lambda m: m["start"])[:limit]
                return "⚠️ Google Calendar: No meetings found.\n\n**Local meetings:**\n" + "\n".join(
                    f"{m['id']}: {m['title']} @ {m['start']} ({m['duration_minutes']}m) - Attendees: {', '.join(m.get('attendees', []))}" 
                    for m in upcoming
                )
            else:
                return "No meetings scheduled. Use schedule_meeting to create one!"
    else:
        # Use local storage
        if not STATE["meetings"]:
            return "No meetings scheduled."
        upcoming = sorted(STATE["meetings"], key=lambda m: m["start"])[:limit]
        lines = [f"{m['id']}: {m['title']} @ {m['start']} ({m['duration_minutes']}m)" for m in upcoming]
        return "⚠️ Google Calendar not configured. Showing local meetings:\n" + "\n".join(lines)

@mcp.tool()
def add_reminder(text: str, due_iso: str) -> str:
    """Store a reminder with a due timestamp in Google Calendar.

    Creates an actual calendar event in your Google Calendar that will send
    notifications at the specified time. Works across all devices synced to your
    Google account (phone, computer, tablet).

    Args:
        text (str): Reminder description (e.g., "Drink water", "Team meeting").
        due_iso (str): Due time in ISO format (YYYY-MM-DDTHH:MM[:SS]).
                      Example: "2025-12-13T14:30" for Dec 13, 2025 at 2:30 PM.

    Returns:
        str: Confirmation with event ID, or error message if creation fails.
    """
    try:
        due_datetime = datetime.fromisoformat(due_iso)
    except ValueError:
        return "Invalid datetime format (expected ISO: YYYY-MM-DDTHH:MM[:SS])."
    
    # Try Google Calendar first
    calendar = get_calendar_service()
    if calendar:
        event_id = calendar.create_reminder_event(text, due_datetime)
        if event_id:
            return f"✅ Reminder added to Google Calendar!\n📅 '{text}' due {due_iso}\n🔔 You'll get notifications on all your devices.\nEvent ID: {event_id[:8]}"
        else:
            # Fallback to local storage if Calendar API fails
            rid = str(uuid.uuid4())[:8]
            STATE["reminders"].append({"id": rid, "text": text, "due": due_iso})
            return f"⚠️ Calendar API unavailable. Reminder stored locally ({rid}) due {due_iso}.\nNote: This won't sync across devices."
    else:
        # Fallback to local storage if Calendar not configured
        rid = str(uuid.uuid4())[:8]
        STATE["reminders"].append({"id": rid, "text": text, "due": due_iso})
        return f"⚠️ Google Calendar not configured. Reminder stored locally ({rid}) due {due_iso}.\nSet up Calendar API for cross-platform sync."

@mcp.tool()
def list_reminders(limit: int = 10) -> str:
    """List upcoming reminders from Google Calendar.

    Retrieves reminder events from your Google Calendar, ordered by due time.
    Shows reminders synced across all your devices.

    Args:
        limit (int, optional): Max number of reminders to list. Defaults to 10.

    Returns:
        str: Formatted list of upcoming reminders with times and links,
             or message if none found.
    """
    # Try Google Calendar first
    calendar = get_calendar_service()
    if calendar:
        reminders = calendar.list_upcoming_reminders(limit)
        if reminders:
            lines = []
            for r in reminders:
                # Format datetime nicely
                try:
                    dt = datetime.fromisoformat(r['due'].replace('Z', '+00:00'))
                    time_str = dt.strftime('%b %d, %Y at %I:%M %p')
                except:
                    time_str = r['due']
                
                lines.append(f"📌 {r['text']}\n   ⏰ {time_str}\n   🔗 {r['link']}")
            
            return f"📅 **Upcoming Reminders from Google Calendar:**\n\n" + "\n\n".join(lines)
        else:
            # Check local storage as fallback
            if STATE["reminders"]:
                ordered = sorted(STATE["reminders"], key=lambda r: r["due"])[:limit]
                return "⚠️ Google Calendar: No reminders found.\n\n**Local reminders:**\n" + "\n".join(f"{r['id']}: {r['text']} (due {r['due']})" for r in ordered)
            else:
                return "No reminders set. Use add_reminder to create one!"
    else:
        # Fallback to local storage if Calendar not configured
        if not STATE["reminders"]:
            return "No local reminders set. Configure Google Calendar for cross-platform reminders."
        ordered = sorted(STATE["reminders"], key=lambda r: r["due"])[:limit]
        return "⚠️ Google Calendar not configured. Showing local reminders:\n" + "\n".join(f"{r['id']}: {r['text']} (due {r['due']})" for r in ordered)

# ---------------- CI / CD ----------------
@mcp.tool()
def ci_trigger_pipeline(pipeline: str, wait: bool = False) -> str:
    """Trigger (simulate) a CI/CD pipeline run.

    If wait=True the pipeline immediately transitions to a terminal state chosen randomly.
    This stub can later be wired into a real CI service API (e.g. GitHub Actions, Jenkins).

    Args:
        pipeline (str): Logical pipeline identifier.
        wait (bool, optional): Whether to simulate completion immediately. Defaults to False.

    Returns:
        str: Status line reflecting current (or final) pipeline state.
    """
    STATE["pipelines"][pipeline] = "running"
    if wait:
        STATE["pipelines"][pipeline] = random.choice(["succeeded", "failed"])  
    return f"Pipeline {pipeline} status: {STATE['pipelines'][pipeline]}"

@mcp.tool()
def ci_pipeline_status(pipeline: str) -> str:
    """Fetch last known status for a pipeline.

    Args:
        pipeline (str): Pipeline identifier previously used with ci_trigger_pipeline.

    Returns:
        str: Status string (running/succeeded/failed/unknown).
    """
    status = STATE["pipelines"].get(pipeline, "unknown")
    return f"Pipeline {pipeline} status: {status}"

@mcp.tool()
def ci_list_pipelines() -> str:
    """List all registered pipelines and their current status.

    Returns:
        str: Formatted list of all pipelines with their status or a message if none exist.
    """
    if not STATE["pipelines"]:
        return "No pipelines have been triggered yet."
    lines = [f"- {name}: {status}" for name, status in STATE["pipelines"].items()]
    return "Pipeline Status:\n" + "\n".join(lines)

# ---------------- Code Review ----------------
@mcp.tool()
def code_review_summary(diff: str) -> str:
    """Heuristic static review of a unified diff snippet.

    Scans added lines for simple patterns: debug prints, potential secret mentions,
    trailing whitespace. This is intentionally naive and intended as a quick hint layer.

    Args:
        diff (str): A textual diff (e.g. git unified diff) or any content with lines
            starting with '+' to denote additions.

    Returns:
        str: A summary report listing unique findings, or a clean bill message.
    """
    findings = []
    lines = diff.splitlines()
    for ln in lines:
        if ln.strip().startswith("+") and 'print(' in ln:
            findings.append("Debug print added; consider logging.")
        if 'password' in ln.lower():
            findings.append("Potential secret reference: 'password'.")
        if ln.rstrip().endswith(" "):
            findings.append("Trailing whitespace detected.")
    if not findings:
        return "No obvious issues found (heuristic)."
    uniq = []
    for f in findings:
        if f not in uniq:
            uniq.append(f)
    return "Code Review Notes:\n- " + "\n- ".join(uniq)

@mcp.tool()
def analyze_code_complexity(code: str) -> str:
    """Analyze code complexity metrics including line count, function count, and nesting depth.

    Provides basic metrics to assess code maintainability.

    Args:
        code (str): Source code to analyze.

    Returns:
        str: Analysis report with complexity metrics.
    """
    lines = code.splitlines()
    total_lines = len(lines)
    non_empty = sum(1 for line in lines if line.strip())
    function_defs = sum(1 for line in lines if line.strip().startswith('def '))
    class_defs = sum(1 for line in lines if line.strip().startswith('class '))
    
    max_indent = 0
    for line in lines:
        if line.strip():
            indent = len(line) - len(line.lstrip())
            max_indent = max(max_indent, indent // 4)
    
    return f"""Code Complexity Analysis:
- Total lines: {total_lines}
- Non-empty lines: {non_empty}
- Functions: {function_defs}
- Classes: {class_defs}
- Max nesting depth: {max_indent} levels"""

# ---------------- Research & Summarization ----------------
@mcp.tool()
def summarize_text(text: str, max_words: int = 120) -> str:
    """Produce a crude extractive summary by truncating sentences.

    DOES NOT perform semantic ranking—simply collects sentences until the word
    ceiling is reached.

    Args:
        text (str): Source text block to summarize.
        max_words (int, optional): Maximum words to include. Defaults to 120.

    Returns:
        str: Concise excerpt staying under the requested word budget.
    """
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    out = []
    count = 0
    for s in sentences:
        w = len(s.split())
        if count + w > max_words:
            break
        out.append(s)
        count += w
    return " ".join(out)

@mcp.tool()
def summarize_documentation(doc_text: str, focus_area: str = "") -> str:
    """Summarize technical documentation with optional focus on specific topics.

    Args:
        doc_text (str): Documentation text to summarize.
        focus_area (str, optional): Specific topic to focus on (e.g., 'API', 'setup', 'deployment').

    Returns:
        str: Focused summary of the documentation.
    """
    if focus_area:
        # Try to extract sections related to focus area
        lines = doc_text.split('\n')
        relevant_lines = []
        in_section = False
        for line in lines:
            if focus_area.lower() in line.lower():
                in_section = True
            if in_section:
                relevant_lines.append(line)
                if line.startswith('#') and focus_area.lower() not in line.lower() and len(relevant_lines) > 5:
                    break
        if relevant_lines:
            doc_text = '\n'.join(relevant_lines[:50])
    
    return summarize_text(doc_text, max_words=150)

@mcp.tool()
def research_stub(query: str, max_results: int = 5) -> str:
    """Placeholder research lookup.

    Intended to be replaced by a web search / knowledge base connector.

    Args:
        query (str): Natural language search query.
        max_results (int, optional): Maximum number of external results to retrieve
            in a future implementation. Currently unused.

    Returns:
        str: Placeholder string describing intended future behavior.
    """
    return f"Research placeholder for '{query}'. Implement external search integration later."

# ---------------- IoT Control ----------------
@mcp.tool()
def iot_device_command(device: str, command: str, value: str = "") -> str:
    """Mutate (simulate) state for a virtual IoT device.

    Creates the device entry if absent, then sets/overwrites a command key.

    Args:
        device (str): Device identifier (e.g. 'ac_living_room').
        command (str): Command or attribute name (e.g. 'power', 'temp').
        value (str, optional): Desired value. If omitted, defaults to '1'.

    Returns:
        str: A confirmation string describing the new stored state.
    """
    STATE["devices"].setdefault(device, {})
    STATE["devices"][device][command] = value or "1"
    return f"Device {device}: set {command}={STATE['devices'][device][command]}"

@mcp.tool()
def iot_list_devices() -> str:
    """List all registered IoT devices and their current state.

    Returns:
        str: Formatted list of all devices with their current settings.
    """
    if not STATE["devices"]:
        return "No IoT devices registered."
    lines = []
    for device, commands in STATE["devices"].items():
        status = ", ".join(f"{k}={v}" for k, v in commands.items())
        lines.append(f"- {device}: {status}")
    return "IoT Devices:\n" + "\n".join(lines)

@mcp.tool()
def iot_device_status(device: str) -> str:
    """Get the current status of a specific IoT device.

    Args:
        device (str): Device identifier to query.

    Returns:
        str: Current state of the device or not found message.
    """
    if device not in STATE["devices"]:
        return f"Device '{device}' not found. Use iot_list_devices to see available devices."
    status = STATE["devices"][device]
    if not status:
        return f"Device '{device}' has no commands set."
    commands = ", ".join(f"{k}={v}" for k, v in status.items())
    return f"Device '{device}' status: {commands}"

# ---------------- News & Information ----------------
@mcp.tool()
def get_darjeeling_news(max_articles: int = 5) -> str:
    """Fetch and summarize the latest news from Darjeeling.

    Retrieves recent news articles about Darjeeling covering politics, culture, 
    tourism, local issues, and events using NewsAPI.org.

    Args:
        max_articles (int, optional): Maximum number of articles to fetch. Defaults to 5.

    Returns:
        str: Formatted summary of recent Darjeeling news with article titles, 
             sources, and links, or error message if API is not configured.
    """
    if not newsapi_key:
        return """❌ NewsAPI not configured.

**Setup Instructions:**
   • Get free API key: https://newsapi.org/register
   • 100 requests/day on free tier
   • Add to .env: NEWSAPI_KEY=your_key_here
   • Restart the app"""
    
    try:
        params = {
            "q": "Darjeeling",
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": max_articles
        }
        headers = {"X-Api-Key": newsapi_key}
        
        response = requests.get(newsapi_endpoint, headers=headers, params=params, timeout=10, verify=False)
        response.raise_for_status()
        
        data = response.json()
        articles = data.get("articles", [])
        
        if not articles:
            return "No recent news found for Darjeeling."
        
        result = f"📰 **Latest News from Darjeeling** ({len(articles)} articles)\n\n"
        
        for idx, article in enumerate(articles, 1):
            title = article.get("title", "Untitled")
            source = article.get("source", {}).get("name", "Unknown Source")
            url = article.get("url", "")
            published = article.get("publishedAt", "")
            description = article.get("description", "")
            
            date_str = ""
            if published:
                try:
                    dt = datetime.fromisoformat(published.replace('Z', '+00:00'))
                    date_str = dt.strftime('%b %d, %Y')
                except:
                    date_str = published
            
            result += f"{idx}. **{title}**\n"
            result += f"   📅 {date_str} | 📰 {source}\n"
            
            if description:
                desc_preview = description[:150] + '...' if len(description) > 150 else description
                result += f"   {desc_preview}\n"
            
            result += f"   🔗 {url}\n\n"
        
        return result
            
    except requests.RequestException as e:
        return f"Error fetching news from NewsAPI: {str(e)}"

@mcp.tool()
def search_web_news(query: str, max_articles: int = 5, location: str = "en-IN") -> str:
    """Search for news articles on any topic.

    Generic news search tool that can fetch recent news on any topic or location
    using NewsAPI.org. Useful for staying updated on current events, researching 
    topics, or monitoring news.

    Args:
        query (str): Search query (e.g., "climate change", "tech industry", "Nepal politics").
        max_articles (int, optional): Maximum number of articles to return. Defaults to 5.
        location (str, optional): Market/location code for localized results. Defaults to "en-IN".

    Returns:
        str: Formatted list of news articles with titles, sources, summaries and links,
             or error message if API fails.
    """
    if not newsapi_key:
        return """❌ NewsAPI not configured.

**Setup Instructions:**
   • Get free API key: https://newsapi.org/register
   • 100 requests/day on free tier
   • Add to .env: NEWSAPI_KEY=your_key_here
   • Restart the app"""
    

    try:
        params = {
            "q": query,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": max_articles
        }
        headers = {"X-Api-Key": newsapi_key}
        
        response = requests.get(newsapi_endpoint, headers=headers, params=params, timeout=10, verify=False)
        response.raise_for_status()
        
        data = response.json()
        articles = data.get("articles", [])
        
        if not articles:
            return f"No recent news found for query: '{query}'"
        
        result = f"📰 **News Search: '{query}'** ({len(articles)} articles)\n\n"
        
        for idx, article in enumerate(articles, 1):
            title = article.get("title", "Untitled")
            source = article.get("source", {}).get("name", "Unknown Source")
            url = article.get("url", "")
            published = article.get("publishedAt", "")
            description = article.get("description", "")
            
            date_str = ""
            if published:
                try:
                    dt = datetime.fromisoformat(published.replace('Z', '+00:00'))
                    date_str = dt.strftime('%b %d, %Y')
                except:
                    date_str = published
            
            result += f"{idx}. **{title}**\n"
            result += f"   📅 {date_str} | 📰 {source}\n"
            
            if description:
                desc_preview = description[:150] + '...' if len(description) > 150 else description
                result += f"   {desc_preview}\n"
            
            result += f"   🔗 {url}\n\n"
        
        return result
        
    except requests.RequestException as e:
        return f"Error fetching news from NewsAPI: {str(e)}"

@mcp.tool()
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using SearchAPI.io and return structured results.

    Performs a general web search to find information on any topic. Returns
    organic search results with titles, URLs, snippets, and rankings from Google.
    Useful for research, fact-checking, finding information, or answering questions.

    Args:
        query (str): Search query (e.g., "Python best practices", "Darjeeling weather", "latest AI news").
        max_results (int, optional): Maximum number of search results to return. Defaults to 5.

    Returns:
        str: Formatted list of search results with titles, URLs, and snippets,
             or error message if API is not configured or fails.
    """
    if not searchapi_key:
        return """❌ SearchAPI not configured.

**Setup Instructions:**
   • Get free API key: https://www.searchapi.io/
   • Sign up for free tier (100 searches/month)
   • Add to .env: SEARCHAPI_API_KEY=your_key_here
   • Restart the app"""
    
    try:
        params = {
            "engine": "google",
            "q": query,
            "num": max_results,
            "api_key": searchapi_key
        }
        
        response = requests.get(
            searchapi_endpoint,
            params=params,
            timeout=15,
            verify=False
        )
        response.raise_for_status()
        
        data = response.json()
        organic_results = data.get("organic_results", [])
        
        if not organic_results:
            return f"No search results found for query: '{query}'"
        
        result = f"🔍 **Web Search: '{query}'** ({len(organic_results)} results)\n\n"
        
        for item in organic_results:
            position = item.get("position", "?")
            title = item.get("title", "Untitled")
            url = item.get("link", "")
            snippet = item.get("snippet", "No description available")
            
            result += f"{position}. **{title}**\n"
            result += f"   {snippet}\n"
            result += f"   🔗 {url}\n\n"
        
        return result
        
    except requests.RequestException as e:
        return f"Error performing web search: {str(e)}"
    except Exception as e:
        return f"Unexpected error during web search: {str(e)}"

# ---------------- Diagnostic ----------------
@mcp.tool()
def system_state_snapshot() -> str:
    """Return compact counts of in‑memory collections.

    Useful for quick health/introspection calls while developing.

    Returns:
        str: Semi‑colon separated key=count summary line.
    """
    return (
        f"meetings={len(STATE['meetings'])}; reminders={len(STATE['reminders'])}; "
        f"pipelines={len(STATE['pipelines'])}; messages={len(STATE['messages'])}; devices={len(STATE['devices'])}"
    )

@mcp.tool()
def system_health_check() -> str:
    """Perform a comprehensive system health check.

    Checks all subsystems and reports their operational status.

    Returns:
        str: Detailed health report of all system components.
    """
    health = []
    
    # Check meetings
    upcoming_meetings = [m for m in STATE["meetings"] if m["start"] >= datetime.now().isoformat()]
    health.append(f"✓ Meetings: {len(upcoming_meetings)} upcoming, {len(STATE['meetings'])} total")
    
    # Check reminders
    active_reminders = [r for r in STATE["reminders"] if r["due"] >= datetime.now().isoformat()]
    health.append(f"✓ Reminders: {len(active_reminders)} active, {len(STATE['reminders'])} total")
    
    # Check pipelines
    running_pipelines = sum(1 for status in STATE["pipelines"].values() if status == "running")
    failed_pipelines = sum(1 for status in STATE["pipelines"].values() if status == "failed")
    health.append(f"✓ Pipelines: {running_pipelines} running, {failed_pipelines} failed, {len(STATE['pipelines'])} total")
    
    # Check devices
    health.append(f"✓ IoT Devices: {len(STATE['devices'])} registered")
    
    # Check messages
    health.append(f"✓ Messages: {len(STATE['messages'])} sent")
    
    return "System Health Check:\n" + "\n".join(health)

if __name__ == "__main__":
    print("MCP server running on stdio (for MCP clients)")
    mcp.run(transport="stdio")