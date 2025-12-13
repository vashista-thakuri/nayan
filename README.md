# Nayan AI Assistant

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-active-success.svg)

**Nayan** is a Jarvis-like personal AI assistant built with LangChain, Claude Sonnet 4, and MCP (Model Context Protocol). It offers voice/text interaction, **real-time phone call streaming**, Google Calendar integration, Twilio communication, web search, news aggregation, IoT control, and CI/CD workflow automation.

> 🆕 **NEW**: Real-time voice streaming with phone calls! Talk to Nayan over the phone with live STT, AI processing, and TTS with barge-in support. See [Voice Streaming Setup Guide](VOICE_STREAMING_SETUP.md).


---

## 🌟 Features

### 🎙️ **Voice & Text Interaction**
- **Voice Mode**: Hands-free operation using speech recognition
- **Text Mode**: Traditional command-line interface
- **Text-to-Speech**: Natural voice responses via ElevenLabs
- **🆕 Real-Time Phone Streaming**: Call Nayan directly with bidirectional audio streaming
  - Live speech-to-text with Deepgram
  - Streaming responses with sub-second latency
  - Barge-in support (interrupt AI mid-sentence)
  - Full duplex communication over phone calls

### 📅 **Calendar & Scheduling**
- **Google Calendar Integration**: Sync meetings and reminders across all devices
- **Smart Meeting Scheduler**: Create meetings with attendees, descriptions, and locations
- **Cross-Platform Reminders**: Set reminders that work on phone, computer, and tablet
- **Day-of-Week Calculator**: Accurately determine dates for scheduling

### 📞 **Communication**
- **Phone Calls**: Place calls via Twilio with text-to-speech messages
- **SMS Messaging**: Send text messages to contacts or phone numbers
- **Contact Management**: Built-in contact directory with quick access

### 🌐 **Research & Information**
- **Web Search**: Powered by SearchAPI.io for general web queries
- **News Aggregation**: Real-time news via NewsAPI.org
- **Darjeeling News**: Specialized local news fetching
- **Text Summarization**: Extract key information from long documents
- **Documentation Analysis**: Focused summaries of technical docs

### 🏠 **IoT Device Control**
- **Smart Device Management**: Control virtual IoT devices
- **Device Status Monitoring**: Track device states and commands
- **Multi-Device Support**: Manage multiple devices simultaneously

### 🔧 **Developer Tools**
- **CI/CD Pipeline Management**: Trigger and monitor build pipelines
- **Code Review**: Heuristic analysis of code diffs
- **Complexity Analysis**: Metrics for code maintainability
- **System Health Checks**: Monitor assistant subsystems

---

## 🏗️ Architecture

```
nayan/
├── main/
│   ├── app.py                 # Main application entry point
│   ├── tools.py              # MCP server with 30+ tools
│   ├── prompt.md             # System prompt for AI personality
│   ├── voice_input.py        # Speech recognition module
│   ├── elevenL.py            # Text-to-speech integration
│   └── google/
│       └── calendar_service.py  # Google Calendar API wrapper
├── requirements.txt          # Python dependencies
```
nayan/
├── main/
│   ├── app.py                    # Main application entry point
│   ├── tools.py                  # MCP server with 30+ tools
│   ├── prompt.md                 # System prompt for AI personality
│   ├── voice_input.py            # Speech recognition module
│   ├── elevenL.py                # Text-to-speech integration
│   ├── twiml_server.py          # 🆕 TwiML endpoint for incoming calls
│   ├── voice_stream_server.py   # 🆕 WebSocket server for audio streaming
│   └── google/
│       └── calendar_service.py  # Google Calendar API wrapper
├── requirements.txt              # Python dependencies
├── start_voice_servers.py       # 🆕 Quick start for voice servers
├── VOICE_STREAMING_SETUP.md     # 🆕 Voice streaming deployment guide
└── README.md                     # Project documentation
```

### Technology Stack
- **LLM**: Databricks Claude Sonnet 4 (via LangChain)
- **Framework**: LangChain with MCP adapters
- **Voice**: Google Speech Recognition + ElevenLabs TTS
- **🆕 Real-Time Streaming**: Deepgram STT + WebSocket + Twilio Media Streams
- **APIs**: 
  - Google Calendar API (scheduling)
  - Twilio API (calls & SMS + Media Streams)
  - Deepgram API (streaming speech-to-text)
  - NewsAPI.org (news aggregation)
  - SearchAPI.io (web search)

---

## 🚀 Installation

### Prerequisites
- Python 3.9 or higher
- pip package manager
- Microphone (for voice mode)
- Audio output device (for TTS)

### Step 1: Clone Repository
```bash
git clone https://github.com/vashista-thakuri/nayan.git
cd nayan
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Environment Configuration
Create a `.env` file in the project root with the following variables:

```env
# Databricks LLM
DATABRICKS_HOST=your_databricks_host
DATABRICKS_TOKEN=your_databricks_token

# ElevenLabs TTS
ELEVEN_API_KEY=your_elevenlabs_api_key
VOICE_ID=your_voice_id

# Twilio (SMS & Calls)
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PHONE_NUMBER=+1234567890

# News API (100 requests/day free)
NEWSAPI_KEY=your_newsapi_key

# SearchAPI.io (100 searches/month free)
SEARCHAPI_API_KEY=your_searchapi_key

# Google Calendar (Method 1: Environment Variables)
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_PROJECT_ID=your_google_project_id

```

### Step 4: Google Calendar Setup
**Environment Variables:**
1. Visit [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable Google Calendar API
4. Create OAuth 2.0 credentials (Desktop app)
5. Add the credentials to `.env` as shown above

---

## 💻 Usage

### Text Mode (Default)
```bash
python main/app.py
```

### Voice Mode
```bash
python main/app.py --voice
# OR
python main/app.py -v
```

### 🆕 Real-Time Phone Streaming Mode
Start both streaming servers:
```bash
python start_voice_servers.py
```

Or start individually:
```bash
# Terminal 1: TwiML Server (handles incoming calls)
python main/twiml_server.py

# Terminal 2: WebSocket Server (audio streaming)
python main/voice_stream_server.py
```

Then **call your Twilio phone number** to talk to Nayan in real-time!

📖 **Full setup guide**: [VOICE_STREAMING_SETUP.md](VOICE_STREAMING_SETUP.md)

### Example Commands
```
You: Schedule a meeting with Ananya tomorrow at 2 PM for 1 hour
You: Remind me to drink water in 30 minutes
You: Send a message to Marc saying "Check the latest PR"
You: What's the news from Darjeeling?
You: Search the web for Python best practices
You: Call Vashista and say "Your code review is ready"
You: Turn on the living room AC
You: What's the status of the deployment pipeline?
```

### Exit Commands
Type any of these to quit:
- `exit`
- `quit`
- `stop`
- `bye`

---

## 🛠️ Available Tools

<details>
<summary><strong>📅 Scheduling (5 tools)</strong></summary>

- `schedule_meeting`: Create Google Calendar meetings with attendees
- `list_meetings`: View upcoming meetings with full details
- `add_reminder`: Set cross-platform reminders
- `list_reminders`: View active reminders
- `get_day_of_week`: Calculate day of week for any date
</details>

<details>
<summary><strong>📞 Communication (5 tools)</strong></summary>

- `call_phone_number`: Place phone calls via Twilio
- `call_contact`: Call saved contacts
- `send_message`: Send SMS to contacts or numbers
- `list_contacts`: View all saved contacts
- `get_current_time`: Get current IST time
</details>

<details>
<summary><strong>🌐 Research & News (5 tools)</strong></summary>

- `web_search`: Search the web with SearchAPI.io
- `get_darjeeling_news`: Fetch local Darjeeling news
- `search_web_news`: Search news on any topic
- `summarize_text`: Extract key info from text
- `summarize_documentation`: Focused doc summaries
</details>

<details>
<summary><strong>🏠 IoT Control (3 tools)</strong></summary>

- `iot_device_command`: Control smart devices
- `iot_list_devices`: View all registered devices
- `iot_device_status`: Check specific device status
</details>

<details>
<summary><strong>🔧 Developer Tools (6 tools)</strong></summary>

- `ci_trigger_pipeline`: Trigger CI/CD pipelines
- `ci_pipeline_status`: Check pipeline status
- `ci_list_pipelines`: View all pipelines
- `code_review_summary`: Analyze code diffs
- `analyze_code_complexity`: Calculate code metrics
- `research_stub`: Placeholder for research integration
</details>

<details>
<summary><strong>🔍 System Tools (2 tools)</strong></summary>

- `system_state_snapshot`: View system stats
- `system_health_check`: Comprehensive health report
</details>

---

## 🎯 Agent Middleware

Nayan uses LangChain middleware for robust operation:

- **ModelCallLimitMiddleware**: Prevents infinite loops (50 thread limit, 20 run limit)
- **ToolCallLimitMiddleware**: Manages tool invocations (30 thread limit, 10 run limit)
- **ToolRetryMiddleware**: Auto-retries failed tools (3 retries, exponential backoff)
- **TodoListMiddleware**: Task planning and tracking

---

## 🔐 API Keys & Free Tiers

| Service | Free Tier | Purpose | Get Key |
|---------|-----------|---------|---------|
| **Deepgram** 🆕 | $200 credit (~45 hrs) | Streaming STT | [console.deepgram.com](https://console.deepgram.com/) |
| **NewsAPI** | 100 requests/day | News aggregation | [newsapi.org/register](https://newsapi.org/register) |
| **SearchAPI.io** | 100 searches/month | Web search | [searchapi.io](https://www.searchapi.io/) |
| **Twilio** | Trial credits | Calls & SMS | [twilio.com/try-twilio](https://www.twilio.com/try-twilio) |
| **ElevenLabs** | 10,000 characters/month | Text-to-speech | [elevenlabs.io](https://elevenlabs.io/) |
| **Google Calendar** | Free | Calendar sync | [console.cloud.google.com](https://console.cloud.google.com/) |
| **Databricks** | Trial/Enterprise | LLM access | Contact your admin |

---

## 📝 Configuration

### Voice Settings
Adjust in `voice_input.py`:
```python
self.recognizer.energy_threshold = 4000  # Microphone sensitivity
self.recognizer.pause_threshold = 0.8    # Pause detection
```

### Agent Personality
Modify `main/prompt.md` to customize:
- Tone and style
- Response format
- Tool usage patterns
- Safety guidelines

### Contact Directory
Edit the contacts dict in `tools.py`:
```python
contacts = {
    "name": "+1234567890",
    "another": "+9876543210",
}
```

---

## 🐛 Troubleshooting

### Voice Mode Not Working
```bash
# Test microphone
python -c "from main.voice_input import VoiceInput; VoiceInput().test_microphone()"
```

### Google Calendar Authentication Issues
1. Delete `main/google/token.pickle`
2. Ensure `.env` has correct credentials
3. Run app and authenticate via browser
4. Check that Calendar API is enabled in Google Cloud Console

### Twilio SMS Failures
- Verify phone numbers are in E.164 format (+country code)
- Check Twilio account balance
- For corporate networks, SSL verification is disabled in code

### API Rate Limits
- **NewsAPI**: 100/day - cache results or upgrade
- **SearchAPI**: 100/month - use sparingly
- **ElevenLabs**: 10k chars/month - limit TTS usage

---

## 🔒 Security Notes

- Never commit `.env` or `token.pickle` to version control
- Add to `.gitignore`:
  ```
  .env
  token.pickle
  __pycache__/
  *.pyc
  ```
- For corporate networks: SSL verification is disabled for Twilio (adjust if needed)
- API keys are loaded from environment variables only

---

## 🗺️ Roadmap

- [ ] Multi-language support (Hindi, Nepali)
- [ ] Email integration (Gmail API)
- [ ] Notion/Obsidian integration for note-taking
- [ ] Real CI/CD platform integration (GitHub Actions, Jenkins)
- [ ] Actual IoT device control (Home Assistant, MQTT)
- [ ] Weather forecasting
- [ ] Task management (Todoist, Trello)
- [ ] Spotify/YouTube Music control
- [ ] Screen sharing and vision capabilities
- [ ] Long-term memory with vector database

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Vashista Thakuri**
- GitHub: [@vashista-thakuri](https://github.com/vashista-thakuri)
- Location: Hyderabad, India

---

## 🙏 Acknowledgments

- **Anthropic** - Claude Sonnet 4 LLM
- **LangChain** - Agent framework
- **Databricks** - LLM hosting
- **Google** - Calendar API & Speech Recognition
- **ElevenLabs** - Text-to-speech
- **Twilio** - Communication APIs
- **NewsAPI & SearchAPI.io** - Information retrieval

---

## 📊 Project Stats

- **Lines of Code**: ~2,000+
- **Tools Available**: 30+
- **Languages**: Python
- **APIs Integrated**: 5
- **Voice Support**: ✅
- **Cross-Platform**: ✅

---

## 🔗 Related Projects

- [LangChain MCP Adapters](https://github.com/langchain-ai/langchain-mcp-adapters)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [FastMCP](https://github.com/jlowin/fastmcp)

---

<div align="center">

**Built with ❤️ for productivity and automation**

[⭐ Star this repo](https://github.com/vashista-thakuri/nayan) | [🐛 Report Bug](https://github.com/vashista-thakuri/nayan/issues) | [💡 Request Feature](https://github.com/vashista-thakuri/nayan/issues)

</div>