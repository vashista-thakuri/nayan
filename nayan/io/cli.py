"""Terminal REPL interface for Nayan.

Supports text and voice modes with slash-commands for power users.
"""

from __future__ import annotations

import asyncio
import sys
import uuid

from nayan.observability.logging import get_logger

log = get_logger(__name__)

HELP_TEXT = """\
Commands:
  /voice     Toggle voice input mode
  /history   Show recent conversation history
  /tools     List available tools
  /ingest <path>  Ingest a file into knowledge base
  /health    Show system health
  /help      Show this help
  /quit      Exit
"""


async def run_cli(settings) -> None:
    """Run the interactive CLI REPL."""
    from nayan.agent.core import create_agent, invoke_agent
    from nayan.tools.registry import discover_tools

    # Start scheduler now that we have an event loop
    if settings.scheduler_enabled:
        from nayan.scheduler.manager import start_scheduler
        start_scheduler()

    tools = discover_tools()
    agent = create_agent(settings, tools)
    session_id = str(uuid.uuid4())

    voice_mode = "--voice" in sys.argv or "-v" in sys.argv
    voice = None

    if voice_mode:
        try:
            from nayan.io.voice_input import VoiceInput

            voice = VoiceInput()
            if not voice.test_microphone():
                print("⚠️  Microphone unavailable. Falling back to text mode.")
                voice_mode = False
        except ImportError:
            print("⚠️  Speech recognition not installed. Using text mode.")
            voice_mode = False

    mode_label = "voice" if voice_mode else "text"
    print(f"\n🤖 Nayan v2.0 — {mode_label} mode")
    print(f"   Session: {session_id[:8]}")
    print("   Type /help for commands, /quit to exit.\n")

    while True:
        try:
            if voice_mode and voice:
                try:
                    user_input = voice.listen()
                    if user_input is None:
                        continue
                except KeyboardInterrupt:
                    print("\nSwitching to text for this input...")
                    user_input = input("\nYou: ")
            else:
                user_input = input("\nYou: ")

            if not user_input or not user_input.strip():
                continue

            stripped = user_input.strip()

            # Slash commands
            if stripped.startswith("/"):
                await _handle_command(stripped, session_id, settings, tools, voice_mode)
                if stripped.lower() in ("/quit", "/exit", "/q"):
                    break
                continue

            if stripped.lower() in ("exit", "quit", "stop", "bye"):
                print("👋 Goodbye!")
                break

            # Normal conversation
            response = await invoke_agent(agent, user_input, session_id, settings)
            print(f"\n🤖 Nayan: {response}")

            # TTS (if enabled)
            from nayan.services.tts.engine import get_tts

            tts = get_tts()
            tts.speak(response)

        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as exc:
            log.error("cli_error", error=str(exc))
            print(f"\n❌ Error: {exc}")


async def _handle_command(cmd: str, session_id: str, settings, tools, voice_mode: bool) -> None:
    """Handle slash commands."""
    parts = cmd.split(maxsplit=1)
    command = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if command in ("/quit", "/exit", "/q"):
        print("👋 Goodbye!")

    elif command == "/help":
        print(HELP_TEXT)

    elif command == "/voice":
        print("Voice toggle: use --voice flag when starting.")

    elif command == "/tools":
        print(f"\n🔧 Available Tools ({len(tools)}):")
        for t in tools:
            print(f"  - {t.name}: {t.description[:80]}")

    elif command == "/history":
        from nayan.memory.conversation import get_history

        msgs = get_history(session_id, limit=10)
        if not msgs:
            print("No history yet.")
        else:
            for m in msgs:
                role_label = "You" if hasattr(m, "type") and m.type == "human" else "Nayan"
                print(f"  [{role_label}] {m.content[:100]}")

    elif command == "/ingest":
        if not arg:
            print("Usage: /ingest <file_path>")
        else:
            from nayan.rag.ingestion import ingest_file

            result = ingest_file(arg.strip())
            print(result)

    elif command == "/health":
        from nayan.tools.system_tools import system_health_check

        print(system_health_check.invoke({}))

    else:
        print(f"Unknown command: {command}. Type /help for available commands.")
