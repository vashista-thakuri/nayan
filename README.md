# Nayan — Personal Operating System Agent

> An AI that manages your entire life stack. Not a chatbot. Not a generic assistant.
> A Personal Operating System with persistent memory, 130+ tools across 10 life domains,
> proactive intelligence, and a continuously updated model of **you**.

Built on local LLMs (Ollama), with a modular tool system, vector-indexed memory,
RAG knowledge base, multi-model routing, and a React frontend — all running privately
on your machine.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         NAYAN — Personal OS                             │
├──────────┬──────────┬──────────┬──────────┬──────────┬─────────────────┤
│   Mind   │  Wealth  │   Body   │   Time   │  Social  │    WOW Tools    │
│ & Memory │  Intel   │ Vitality │ & Focus  │ & Comms  │  (18 uniques)   │
├──────────┴──────────┴──────────┴──────────┴──────────┴─────────────────┤
│               Intelligence Engine (Multi-Model Router)                   │
│         Groq · Ollama · Together AI · HuggingFace Inference             │
├─────────────────────────────────────────────────────────────────────────┤
│            Proactive Intelligence (Cross-Domain Signal Engine)           │
├──────────┬─────────────┬──────────────┬─────────────────────────────────┤
│  Agent   │   Memory    │     RAG      │     Tool Registry (130+)        │
│ LangGraph│  ChromaDB   │ BM25+Vector  │     Auto-discovered @tool       │
├──────────┴─────────────┴──────────────┴─────────────────────────────────┤
│                     FastAPI + React Frontend                             │
└─────────────────────────────────────────────────────────────────────────┘
```

### Directory Structure

```
nayan/
├── agent/              # LangGraph ReAct agent + dynamic system prompt
├── api/                # FastAPI server + route handlers
│   └── routes/         # chat, health, memory, tools, dashboard
├── db/                 # SQLAlchemy models (conversations, notes, tool executions)
├── io/                 # CLI REPL + voice input (SpeechRecognition)
├── memory/             # Conversation history, personalization, summarizer, vector store
├── observability/      # Structured logging (structlog) + OpenTelemetry tracing
├── rag/                # Document chunking, ingestion, hybrid retrieval
├── scheduler/          # APScheduler jobs (daily briefings, reminders)
├── services/           # External integrations
│   ├── google/         # Google Calendar OAuth2
│   ├── iot/            # Home Assistant, Alexa, Mock
│   └── tts/            # ElevenLabs text-to-speech
├── tests/              # pytest suite
└── tools/              # 130+ tools across 23 modules
    ├── system_tools.py         # Time, diagnostics
    ├── calendar_tools.py       # Google Calendar
    ├── communication.py        # Twilio calls & SMS
    ├── web_tools.py            # Web search & news
    ├── analysis_tools.py       # Code review & complexity
    ├── iot_tools.py            # Smart home devices
    ├── memory_tools.py         # Persistent semantic memory
    ├── rag_tools.py            # RAG knowledge base
    ├── filesystem_tools.py     # File operations
    ├── shell_tools.py          # Shell commands
    ├── git_tools.py            # Git operations
    ├── notes_tools.py          # Personal notes (SQLite)
    ├── clipboard_tools.py      # System clipboard
    ├── mind_tools.py           # Knowledge graph, reading, learning
    ├── intelligence_tools.py   # Multi-model routing & benchmarks
    ├── wealth_tools.py         # Portfolio, spending, currency
    ├── body_tools.py           # Sleep, nutrition, exercise, mood
    ├── time_tools.py           # Deep work, pomodoro, time audit
    ├── environment_tools.py    # Weather, AQI, space, travel
    ├── creative_tools.py       # Media library, music, taste
    ├── social_tools.py         # Relationships, drafting, actions
    ├── wow_tools.py            # 18 unique capabilities
    └── proactive_tools.py      # Cross-domain signal engine

frontend/
├── src/
│   ├── api/            # TypeScript API clients (fetch wrappers)
│   ├── components/     # Shared UI (Button, Card, Layout, Markdown, etc.)
│   └── pages/          # Dashboard, Chat, Memory, Tools, Settings
├── index.html
├── vite.config.ts
└── package.json
```

---

## Life Stack Domains

### 🧠 Mind & Memory
Manage your second brain and knowledge system.
- Living knowledge graph with semantic search (ChromaDB-backed)
- Reading list with priority scoring and highlight capture
- Learning goals with velocity tracking and deadline awareness
- arXiv & Semantic Scholar paper curation
- Serendipitous cross-domain knowledge connections
- **PROACTIVE:** "This paper you saved 3 months ago is directly relevant to what you're building."

### ⚡ Intelligence Engine
Route tasks to the right AI model for speed + quality + cost.
- **Groq (LPU)** — fast, high-volume, low-stakes inference
- **Ollama (Local)** — private, sensitive data, offline-capable
- **Together AI** — open-source models for complex tasks
- **HuggingFace** — specialized domain models (code, science)
- Multi-model benchmarking with latency/cost comparison
- Auto-routing based on task complexity and privacy requirements
- **PROACTIVE:** Benchmark model quality/cost for your specific usage patterns

### 💰 Wealth Intelligence
Real-time financial awareness without being annoying.
- Portfolio tracking with live prices (Yahoo Finance API)
- Spending analysis by category with waste detection
- Subscription audit — flags unused services
- Currency conversion with live exchange rates
- Net worth delta tracking over time
- Price alerts for stocks and crypto
- **PROACTIVE:** "Your SaaS subscription spend is up 40% this quarter. Here's what you're not using."

### 🏃 Body & Vitality
Treat health data like production metrics — measure, optimize, iterate.
- Sleep, nutrition, exercise, mood, and vitals logging
- Cross-domain correlations (sleep quality → focus score, exercise → energy)
- Personal pattern discovery (YOUR specific data, not generic advice)
- Weekly health dashboard with trend alerts
- HRV and resting heart rate monitoring
- **PROACTIVE:** "You've averaged 5.8hrs sleep this week. Your deep work quality dropped 40%."

### ⏱️ Time & Focus
Your calendar is truth. Make it reflect reality.
- Protected deep work sessions with interruption tracking
- Pomodoro timer with daily completion stats
- Shadow calendar: planned vs actual time diff reports
- Meeting load analysis with context-switch penalty calculation
- Priority alignment: behavior vs stated values audit
- Focus score calculation (0-100, color-coded)
- **PROACTIVE:** "You have 11 meetings Tuesday. You won't ship anything. Here's a reschedule proposal."

### 🌍 Environment & World
Situational awareness of your physical context.
- Weather forecasting (Open-Meteo, no API key needed)
- Air Quality Index for outdoor activity planning
- Sunrise/sunset times for schedule awareness
- ISS tracking and space events
- Travel planning with destination weather intelligence
- **PROACTIVE:** "AQI is 158 outside. Reschedule your run to tomorrow."

### 🎬 Creative & Media
Your taste deserves intelligence, not algorithms.
- Media library (movies, shows, books, games, anime, documentaries)
- Taste profiling by genre, rating, and tag analysis
- Cross-reference recommendations ("You loved Dune. Here's why you'll love X.")
- Content queue with priority scoring
- Music discovery logging with mood tagging
- **PROACTIVE:** Surface content matching your current mood and context

### 👥 Communication & Social
Relationships are worth managing deliberately.
- Contact tracking with target communication frequency
- Relationship entropy monitoring — flags cooling friendships
- Message drafting in appropriate tone (casual/professional/warm/brief/formal)
- Action item extraction from conversations and emails
- Social activity summary dashboard
- **PROACTIVE:** "You haven't talked to [name] in 47 days. Last time you had a great conversation about X."

### ✨ WOW Tools — Unique Capabilities

| Tool | What It Does |
|------|--------------|
| **Temporal Self Model** | Vector-indexed personal timeline. Query your life by time, emotion, or topic. |
| **Serendipity Engine** | Randomly connects distant knowledge nodes. Fires daily unexpected insights. |
| **Cognitive Load Forecaster** | Predicts mental fatigue curve across the week. Color-codes days: 🟢🟡🔴 |
| **Skill Decay Tracker** | Monitors skills not exercised in N days. Alerts before proficiency drops. |
| **Decision Journal** | Log decisions with reasoning. Auto-resurfaces at 1-week, 1-month, 6-month checkpoints. |
| **Information Diet Analyzer** | Pattern-mines content consumption. Flags echo chambers and rabbit holes. |
| **Anti-Goals Tracker** | Log what you say NO to and why. Celebrates strategic restraint. |
| **Dopamine Audit** | Maps which activities energize vs drain you. Designs optimal weeks. |
| **Shadow Calendar** | Planned vs actual time diff. Weekly report: what stole your deep work hours. |

### 🛡️ Proactive Intelligence Engine
Surfaces insights WITHOUT being asked when:
1. A pattern becomes statistically significant
2. A deadline approaches without visible progress
3. Two data points from different domains correlate unexpectedly
4. A relationship/skill/goal shows entropy
5. Current context matches a past decision worth revisiting
6. Stated priorities don't match actual behavior

Signal system:
- `[!]` **Urgent** — requires immediate attention
- `[~]` **Pattern** — something worth knowing
- `[?]` **Question** — you might want to reconsider
- `[*]` **Serendipity** — unexpected connection surfaced

---

## Quick Start

### Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running locally
- Node.js 18+ (for frontend development)

```bash
# Pull the default model
ollama pull llama3.2

# Verify Ollama is running
make check-ollama
```

### Installation

```bash
git clone <repo-url> && cd nayan
make install    # Installs Python + frontend dependencies
```

Or manually:
```bash
pip install -r requirements.txt
cd frontend && npm install
```

### Configuration

Create `.env` in the project root. **No variables are strictly required** — Nayan gracefully degrades when optional services aren't configured.

```env
# ── LLM (defaults shown) ──────────────────────────────────
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2

# ── Multi-Model Intelligence Engine (optional) ────────────
GROQ_API_KEY=                  # Fast cloud inference (Groq LPU)
TOGETHER_API_KEY=              # Open-source model access
HF_API_KEY=                    # HuggingFace specialized models

# ── Communication (optional) ──────────────────────────────
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=

# ── Google Calendar (optional) ────────────────────────────
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_PROJECT_ID=

# ── Web & News (optional) ─────────────────────────────────
SEARCHAPI_API_KEY=             # SearchAPI.io for web search
NEWSAPI_KEY=                   # NewsAPI for news retrieval

# ── Text-to-Speech (optional) ─────────────────────────────
ELEVEN_API_KEY=                # ElevenLabs
VOICE_ID=

# ── IoT / Smart Home (optional) ───────────────────────────
IOT_PROVIDER=mock              # "homeassistant" | "alexa" | "mock"
HOMEASSISTANT_URL=
HOMEASSISTANT_TOKEN=
```

### Running

```bash
# Development (backend @ :8000 + frontend @ :5173 with hot-reload)
make dev

# API server only (also serves built frontend as SPA)
make api
# or: python -m nayan --api

# Production (build frontend, then serve everything from FastAPI)
make start

# Interactive CLI (text mode)
python -m nayan

# Interactive CLI (voice input)
python -m nayan --voice

# Custom host/port
python -m nayan --api --host 0.0.0.0 --port 9000
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | System health and readiness check |
| `POST` | `/chat` | Send message, get full response |
| `POST` | `/chat/stream` | Send message, get SSE streaming response |
| `GET` | `/tools` | List all 130+ registered tools with descriptions |
| `GET` | `/tools/history` | Tool execution audit log |
| `GET` | `/memory/search?q=...` | Semantic memory search |
| `POST` | `/memory/store` | Store a new memory |
| `DELETE` | `/memory/{id}` | Delete a specific memory |
| `GET` | `/dashboard/stats` | Aggregated system statistics |
| `GET` | `/dashboard/sessions` | Chat session history with previews |
| `GET` | `/dashboard/settings` | Public (non-sensitive) configuration |
| `GET` | `/dashboard/life-stack` | Life stack domain statistics |

---

## CLI Commands

| Command | Description |
|---------|-------------|
| `/help` | Show available commands |
| `/voice` | Toggle voice input info |
| `/tools` | List all registered tools |
| `/history` | Show recent conversation history |
| `/ingest <path>` | Ingest a file into RAG knowledge base |
| `/health` | Show system health check |
| `/quit` | Exit the assistant |

---

## Tool Inventory (130 Tools)

| Domain | Count | Key Capabilities |
|--------|-------|-----------------|
| System | 4 | Time, diagnostics, state snapshot |
| Calendar | 6 | Google Calendar meetings & reminders |
| Communication | 4 | Twilio calls & SMS |
| Web | 2 | Search & news retrieval |
| Analysis | 2 | Code review & complexity metrics |
| IoT | 3 | Smart home device control |
| Memory | 5 | Semantic memory store & recall |
| RAG / Knowledge | 3 | Document ingestion & hybrid search |
| Files | 4 | File system read/write/search |
| Shell | 1 | Command execution |
| Git | 4 | Status, log, diff, commit |
| Notes | 4 | SQLite-backed personal notes |
| Clipboard | 2 | System clipboard access |
| **Mind & Memory** | **10** | Knowledge graph, reading list, learning goals, research papers |
| **Intelligence Engine** | **4** | Multi-model routing, benchmarking, provider stats |
| **Wealth Intelligence** | **10** | Portfolio, stock prices, spending, subscriptions, currency, alerts |
| **Body & Vitality** | **8** | Sleep, nutrition, exercise, mood, vitals, correlations |
| **Time & Focus** | **10** | Deep work, pomodoro, time audit, meeting load, priority alignment |
| **Environment & World** | **6** | Weather, AQI, sunrise/sunset, space events, travel |
| **Creative & Media** | **7** | Media library, taste analysis, recommendations, music |
| **Communication & Social** | **8** | Contacts, relationship entropy, drafting, action items |
| **WOW Tools** | **18** | Timeline, serendipity, cognitive load, skills, decisions, diet, energy |
| **Proactive Intelligence** | **5** | Session briefing, cross-domain signals, life stack overview |
| **TOTAL** | **130** | |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| LLM | [Ollama](https://ollama.com) (local, private) + Groq / Together / HuggingFace routing |
| Agent | LangGraph ReAct Agent with middleware (call limits, retries) |
| API | FastAPI + Uvicorn + SSE Streaming |
| Frontend | React 18 + TypeScript + Vite + TailwindCSS |
| Database | SQLAlchemy 2.0 + SQLite |
| Vector Store | ChromaDB (persistent, cosine similarity) |
| Embeddings | SentenceTransformers (`all-MiniLM-L6-v2`) |
| Hybrid Search | Vector + BM25 with Reciprocal Rank Fusion |
| Scheduler | APScheduler (AsyncIO + SQLite job store) |
| Logging | structlog (structured JSON or colored console) |
| Tracing | OpenTelemetry (optional) |
| Voice Input | SpeechRecognition + PyAudio |
| TTS | ElevenLabs |
| Communication | Twilio (voice calls + SMS) |
| Calendar | Google Calendar API (OAuth2) |
| Weather | Open-Meteo (free, no API key) |
| Finance | Yahoo Finance + ExchangeRate API |
| Research | arXiv API + Semantic Scholar API |
| Config | Pydantic Settings v2 + `.env` |
| Testing | pytest + pytest-asyncio |

---

## Data Storage

```
~/.nayan/
├── nayan.db            # SQLite (conversations, notes, tool executions, contacts)
├── chromadb/           # ChromaDB vector store (semantic memory, knowledge graph embeddings)
└── google_token.json   # Google OAuth2 token (auto-created on first auth)
```

**Persistence model:**
- ✅ **Persistent (survives restart):** Conversations, notes, tool execution history, semantic memories, RAG documents, knowledge graph embeddings
- ⏳ **Session-scoped (resets on restart):** Portfolio holdings, health logs, time blocks, media library, social contacts, decisions, skills, proactive signals

> Life stack session data is designed for active-session use and is also committed to ChromaDB vector memory for long-term recall. Full SQLite persistence for all domains is planned for v2.

---

## How It All Connects

```
User (Chat / CLI / Voice)
        │
        ▼
   FastAPI Server ──────────┬── GET /tools → Tool Registry (130 tools auto-discovered)
        │                   ├── GET /dashboard/life-stack → Cross-domain stats
        │                   └── POST /memory/store → ChromaDB vector memory
        ▼
   LangGraph ReAct Agent
        │
        ├── System Prompt (all 10 life stack domains documented)
        ├── Conversation Memory (SQLite + sliding window + compaction)
        └── Tool Invocation ──► Any of 130 tools
                                    │
                    ┌───────────────┼────────────────┐
                    ▼               ▼                ▼
              External APIs    Local Compute    In-Memory Stores
              (Yahoo, Meteo,   (Ollama, files,  (portfolios, health,
               arXiv, Groq)    git, shell)      time, signals)
                    │               │                │
                    └───────────────┼────────────────┘
                                    ▼
                            ChromaDB (long-term semantic memory)
                                    │
                                    ▼
                          Proactive Intelligence Engine
                          (cross-domain signal detection)
```

**Key integration points:**
1. **Tool Registry** (`registry.py`) auto-discovers all 23 modules at startup
2. **Agent** receives all tools and the system prompt documenting when to use each
3. **Chat endpoint** lazy-initializes the agent on first request, then reuses it
4. **Frontend** calls `GET /tools` to dynamically list all available capabilities
5. **Dashboard** calls `GET /dashboard/life-stack` for cross-domain stats
6. **Memory tools** commit important data to ChromaDB for cross-session persistence
7. **Proactive tools** cross-reference data from ALL other tool modules

---

## Design Principles

1. **Auto-Discovery** — Tools are found at startup from `nayan/tools/*.py`. Each module exports a `TOOLS` list. Adding a new tool = `@tool` function + append to list. Zero config.

2. **Graceful Degradation** — Every external service checks config at startup. Missing credentials? Skipped silently. The assistant is fully functional offline with just Ollama.

3. **Privacy First** — Sensitive tasks auto-route to local Ollama. No data leaves your machine unless you explicitly configure cloud APIs.

4. **Proactive Intelligence** — Cross-domain pattern detection without being asked. Uses priority signals (`[!]` `[~]` `[?]` `[*]`) with categorical awareness.

5. **Conversation Compaction** — After N messages, conversations are automatically summarized to keep context windows manageable while preserving key context.

6. **Hybrid RAG** — Ingested documents are chunked, embedded in ChromaDB, AND indexed with BM25. Queries use reciprocal rank fusion for optimal retrieval.

7. **Agent Safety** — Model call limits (50), tool call limits (30), automatic retries with exponential backoff, and confirmation prompts for destructive actions.

8. **Serendipity by Design** — The system deliberately creates random connections between knowledge nodes to surface non-obvious insights.

9. **Zero-Annoyance Finance** — Financial tools track but don't nag. Alerts only fire on statistically significant pattern changes.

10. **Your Data, Your Patterns** — Health correlations use YOUR specific data to find YOUR patterns — not generic advice derived from population averages.

---

## Example Interactions

```
You: What was I working on last week?
Nayan: [Uses query_timeline → searches temporal self model]
       Shows full context: projects, mood, events, topics from that period.

You: How's my AAPL doing?
Nayan: [Uses get_stock_price → Yahoo Finance live data]
       Shows price, change, and P&L against your portfolio cost basis.

You: I slept 5 hours last night
Nayan: [Uses log_sleep → triggers health_correlations]
       Logs it, shows weekly average, correlates with focus scores.
       [!] "Your 7-day average is 5.4h. Expect 30%+ cognitive deficit today."

You: Start a 90-minute deep work session on the auth module
Nayan: [Uses start_deep_work with protection]
       "🎯 Deep Work Session Started. Protected until 16:30 UTC."

You: Who haven't I talked to in a while?
Nayan: [Uses relationship_entropy_check]
       Shows cold/cooling/healthy relationships with context and topics.

You: Surprise me with a connection
Nayan: [Uses trigger_serendipity]
       "✨ These two things from different contexts may be the same insight
        from different angles. Reflect on the connection."

You: Log decision: switching from React to Svelte for the dashboard
Nayan: [Uses log_decision with checkpoints set]
       Decision logged. Will auto-resurface at 1w/1m/6m for outcome tracking.

You: What's my focus score today?
Nayan: [Uses focus_score_today]
       "🟡 Focus Score: 62/100 (MODERATE). 47m deep work, 3 pomodoros.
        Distractions: 22m. Meetings stole 2h."
```

---

## Makefile Targets

```bash
make help          # Show all available targets
make install       # Install Python + frontend dependencies
make dev           # Start backend + frontend in development mode
make api           # Start only the API server
make cli           # Start interactive CLI mode
make build         # Build frontend for production (→ nayan/static/)
make start         # Build frontend + start production server
make test          # Run pytest suite
make clean         # Remove build artifacts and caches
make check-ollama  # Verify Ollama is running
```

---

## Testing

```bash
pip install pytest pytest-asyncio
make test
# or: pytest nayan/tests/ -v
```

---

## Roadmap

- [ ] Full SQLite persistence for all life stack domains
- [ ] Frontend dashboard widgets per domain (health charts, portfolio sparklines, focus heatmaps)
- [ ] Webhook-based proactive notifications (Telegram, Discord, push)
- [ ] Wearable data import (Apple Health, Fitbit, Garmin)
- [ ] Bank/broker API integration (Plaid, Zerodha)
- [ ] Spotify/Last.fm integration for music taste profiling
- [ ] Automated daily review + weekly report generation
- [ ] Mobile companion app (React Native)
- [ ] Multi-user support with isolated memory spaces
- [ ] Plugin system for community-contributed tool modules

---

## License

MIT
