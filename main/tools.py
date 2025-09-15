from mcp.server.fastmcp import FastMCP
from datetime import datetime, timedelta
import uuid
import random
import re

mcp = FastMCP("nayan")

STATE = {
    "meetings": [],  
    "reminders": [], 
    "pipelines": {}, 
    "messages": [],  
    "devices": {}, 
}

# ---------------- Communication ----------------
@mcp.tool()
def call_phone_number(phone_number: str) -> str:
    """Simulate placing a phone call.

    This is a lightweight placeholder that pretends to initiate a phone call. In a real
    implementation this would dispatch to a telephony API / softphone integration.

    Args:
        phone_number (str): The destination phone number. Formatting is not validated;
            the caller is responsible for providing a dialable string.

    Returns:
        str: A human‑readable status message indicating the simulated call action.
    """
    return f"Calling {phone_number}..."

@mcp.tool()
def contact_info(name: str) -> str:
    """Retrieve contact information for a known person.

    Looks up a simple in‑memory directory. Matching is case‑insensitive.

    Args:
        name (str): Person's name (e.g., 'Mira').

    Returns:
        str: Either the contact details string or a message stating that the
            contact was not found.
    """
    contact_info = {
        "mira": "8018018018",
        "ananya": "9018018018",
        "marc": "9158618018",
    }
    key = name.lower()
    if key in contact_info:
        return f"Contact information for {name}: {contact_info[key]}"
    return f"No contact information found for {name}."

@mcp.tool()
def send_message(contact: str, message: str) -> str:
    """Simulate sending a short message to a contact.

    Appends the message to an in‑memory log; no external delivery occurs.

    Args:
        contact (str): Recipient identifier (name, phone number, or handle).
        message (str): Body/content of the message.

    Returns:
        str: Confirmation string indicating the simulated send succeeded.
    """
    STATE["messages"].append({"contact": contact, "message": message})
    return f"Message sent to {contact}."

# ---------------- Scheduling ----------------
@mcp.tool()
def schedule_meeting(title: str, start_iso: str, duration_minutes: int = 30, attendees_csv: str = "") -> str:
    """Create an in‑memory meeting entry.

    Expects an ISO 8601 local datetime string (YYYY-MM-DDTHH:MM). No timezone conversion
    or conflict detection is performed; this is a minimal placeholder for later calendar
    integration.

    Args:
        title (str): Meeting subject/title.
        start_iso (str): Start timestamp in ISO format (e.g. '2025-09-23T09:30').
        duration_minutes (int, optional): Meeting length in minutes. Defaults to 30.
        attendees_csv (str, optional): Comma‑separated list of attendee identifiers.

    Returns:
        str: A confirmation line with generated meeting ID or an error string if
            the datetime was invalid.
    """
    try:
        start = datetime.fromisoformat(start_iso)
    except ValueError:
        return "Invalid datetime format. Use ISO like 2025-09-23T09:30"
    meeting_id = str(uuid.uuid4())[:8]
    attendees = [a.strip() for a in attendees_csv.split(',') if a.strip()]
    entry = {
        "id": meeting_id,
        "title": title,
        "start": start_iso,
        "duration_minutes": duration_minutes,
        "attendees": attendees,
    }
    STATE["meetings"].append(entry)
    return f"Meeting scheduled ({meeting_id}) {title} at {start_iso} for {duration_minutes}m."

@mcp.tool()
def list_meetings(limit: int = 5) -> str:
    """List upcoming in‑memory meetings.

    Args:
        limit (int, optional): Maximum number of meetings to return. Defaults to 5.

    Returns:
        str: Newline‑separated summary rows or a message if none exist.
    """
    upcoming = sorted(STATE["meetings"], key=lambda m: m["start"])[:limit]
    if not upcoming:
        return "No meetings scheduled."
    lines = [f"{m['id']}: {m['title']} @ {m['start']} ({m['duration_minutes']}m)" for m in upcoming]
    return "\n".join(lines)

@mcp.tool()
def add_reminder(text: str, due_iso: str) -> str:
    """Store a reminder with a due timestamp.

    Args:
        text (str): Reminder description.
        due_iso (str): Due time in ISO format (YYYY-MM-DDTHH:MM[:SS]).

    Returns:
        str: Confirmation line with reminder ID or an error message if parsing fails.
    """
    try:
        datetime.fromisoformat(due_iso)
    except ValueError:
        return "Invalid datetime format (expected ISO)."
    rid = str(uuid.uuid4())[:8]
    STATE["reminders"].append({"id": rid, "text": text, "due": due_iso})
    return f"Reminder set ({rid}) due {due_iso}."

@mcp.tool()
def list_reminders(limit: int = 10) -> str:
    """List stored reminders ordered by due time.

    Args:
        limit (int, optional): Max number of reminders to list. Defaults to 10.

    Returns:
        str: Newline list of reminders or a message if empty.
    """
    if not STATE["reminders"]:
        return "No reminders set."
    ordered = sorted(STATE["reminders"], key=lambda r: r["due"])[:limit]
    return "\n".join(f"{r['id']}: {r['text']} (due {r['due']})" for r in ordered)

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

if __name__ == "__main__":
    print("MCP server running on stdio (for MCP clients)")
    mcp.run(transport="stdio")