# Nayan – Action‑Oriented Personal AI Assistant

Nayan is a terminal‑based personal assistant that combines LangChain + LangGraph (ReAct agent), Databricks hosted Claude model endpoint, and an MCP (Model Context Protocol) tool server to execute real actions: scheduling placeholders, reminders, simulated CI/CD, lightweight code review heuristics, IoT state simulation, messaging stubs, and summarization. Features voice input support and optional ElevenLabs TTS for voice responses.

---
## Key Features
- **Voice Input** - Speak commands naturally using speech recognition (optional)
- ReAct agent loop (LangGraph) with Databricks `ChatDatabricks` LLM
- MCP stdio tool server (FastMCP) exposing modular @mcp.tool() functions
- Structured system prompt enforcing output discipline & tool usage reasoning
- In‑memory state for meetings, reminders, pipelines, messages, IoT devices
- Simple diff heuristic code review helper
- Summarization + research placeholder
- Optional streaming Text‑to‑Speech (ElevenLabs)

---
## High‑Level Architecture
```
┌────────────┐     launches      ┌────────────────────┐   stdio (MCP)   ┌──────────────┐
│  app.py    │ ───────────────▶ │ tools.py (FastMCP) │ ◀──────────────▶ │  @mcp.tools  │
└────┬───────┘                   └─────────┬──────────┘                 └──────────────┘
     │                                     │
     │ loads prompt.md                     │ registers tools
     ▼                                     │
 create_react_agent (LangGraph)            │
     │                                     │
     ▼                                     │
 Databricks Claude endpoint <─────────────┘ (tool invocations decided by agent)
```
The interactive loop accumulates `messages` (LangChain message objects). When the agent returns a function message, the tool is resolved and executed via MCP; the result is appended back for subsequent reasoning turns.

---
## Requirements
- Python 3.11+ (3.13 compatible)
- Databricks workspace credentials (for `databricks_langchain`)
- (Optional) Microphone for voice input
- (Optional) ElevenLabs API key for TTS

### Python Dependencies
Listed in `requirements.txt`:
```
langchain
langchain_community
langchain_mcp_adapters
langgraph
mlflow
databricks_langchain
pygame
SpeechRecognition
PyAudio
```
Install via pip after creating a virtual environment.

---
## Environment Variables
Create a `.env` file (only needed for TTS + Databricks if not already configured globally):
```
# Databricks (standard pattern – adjust to your environment)
DATABRICKS_HOST=https://<your-workspace-host>
DATABRICKS_TOKEN=pat-or-workspace-token

# ElevenLabs (optional TTS)
ELEVEN_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
VOICE_ID=<voice_id>
```
If you skip TTS, leave the ElevenLabs variables unset and keep the `stream_tts` call commented in `app.py`.

---
## Setup & Run
### Windows (PowerShell)
```
py -3.12 -m venv venv
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
venv/Scripts/Activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main/app.py
python main/app.py --voice
```
### macOS / Linux
```
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main/app.py
```
You will see: `Connecting to MCP server...` then an interactive `You:` prompt.
Type `exit` or `quit` to leave.

---
## Usage Flow (Example)
```
You: Schedule a design sync tomorrow at 10am for 45 minutes with Ananya
Agent: (decides to call schedule_meeting tool) -> returns confirmation lines
You: List my meetings
You: Add a reminder to follow up with Marc in 2 hours
You: Review this diff for issues: <paste unified diff>
You: Trigger the nightly pipeline and wait
You: What is the current system state?
```
The agent prints reasoning outputs (LangGraph verbose) plus final formatted responses from the LLM.

---
## Available Tools (MCP)
Each function is exposed via FastMCP and can be invoked by the agent when relevant.

| Tool | Purpose | Key Args |
|------|---------|----------|
| call_phone_number | Simulated outbound call placeholder | phone_number |
| contact_info | Lookup simple contact directory | name |
| send_message | Log a message to in‑memory store | contact, message |
| schedule_meeting | Create meeting entry | title, start_iso, duration_minutes, attendees_csv |
| list_meetings | List upcoming meetings | limit |
| add_reminder | Add a reminder with due time | text, due_iso |
| list_reminders | List reminders | limit |
| ci_trigger_pipeline | Start (simulated) pipeline | pipeline, wait |
| ci_pipeline_status | Fetch last pipeline status | pipeline |
| code_review_summary | Heuristic scan for issues in added lines | diff |
| summarize_text | Truncate sentences up to word budget | text, max_words |
| research_stub | Placeholder research output | query, max_results |
| iot_device_command | Simulate IoT device state mutation | device, command, value |
| system_state_snapshot | Snapshot counts of in‑memory collections | (none) |

State is stored in the `STATE` dict inside `tools.py` and persists only for the runtime session.

---
## System Prompt
`main/prompt.md` defines behavioral rules: structured tool call JSON, reply shape (summary + bullets + optional question), safety, error handling. Modify it to adjust tone or policies.

---
## Adding a New Tool
1. Open `main/tools.py`
2. Define a function and decorate with `@mcp.tool()`
3. Return concise, human‑readable strings (the LLM will summarize)
4. Restart `app.py` to load the new tool

Example:
```python
@mcp.tool()
def github_repo_count(org: str) -> str:
    return f"Placeholder: would list repos for {org}."
```

---
## Enabling Text‑to‑Speech
1. Install & configure audio (pygame uses mixer) on your OS
2. Set ELEVEN_API_KEY and VOICE_ID in `.env`

The current implementation streams the entire response after retrieval (not incremental chunk playback).

---
## Security & Privacy Notes
- No persistence: all data lost on process exit
- Do not paste secrets into the terminal (no redaction logic beyond what prompt enforces)
- Databricks token loaded from environment; never hardcode
- ElevenLabs request disables SSL verification (`verify=False`) – consider removing that for production security

---
## Troubleshooting
| Symptom | Possible Cause | Fix |
|---------|----------------|-----|
| ImportError: databricks_langchain | Missing dependency | Re-run `pip install -r requirements.txt` |
| LLM call fails / auth error | Missing Databricks env vars | Export `DATABRICKS_HOST` & `DATABRICKS_TOKEN` |
| Tools never load | MCP server not starting | Ensure `python main/tools.py` runs standalone; check FastMCP install |
| Unicode errors in prompt | Encoding issues | Ensure file saved UTF‑8 |
| No audio playback | Pygame mixer failure | Confirm audio device & remove headless environment |
| TTS exception TSS failed | Invalid ElevenLabs key / voice | Verify `.env` values |

---
## Roadmap Ideas
- Real calendar & messaging integrations (Google / Slack / Twilio)
- Persistent backing store (SQLite or Redis)
- Rich diff analysis (AST / secret scanning)
- Web search connector replacing `research_stub`
- Multi‑modal (image -> text) assistance
- Streaming partial tool results

---
## Contributing
Small personal project—open to iterative enhancements. Keep additions:
- Deterministic, minimal side effects
- Clear tool docstring
- Human‑readable outputs

---
## Quick Start (TL;DR)
```
python -m venv venv
venv\\Scripts\\Activate   # or source venv/bin/activate
pip install -r requirements.txt
# set DATABRICKS_HOST / DATABRICKS_TOKEN (and optional ElevenLabs vars)
python main/app.py
```
Type your requests; use `exit` to quit.

---