#!/usr/bin/env python3
"""
Quick start script for Nayan Voice Streaming.
Runs both TwiML and WebSocket servers concurrently.
"""

import subprocess
import sys
import os
import threading
import time
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(".env")

def check_env():
    """Check if required environment variables are set."""
    required_vars = [
        "DATABRICKS_TOKEN",
        "DATABRICKS_HOST",
        "ELEVEN_API_KEY",
        "VOICE_ID",
        "DEEPGRAM_API_KEY",
        "TWILIO_ACCOUNT_SID",
        "TWILIO_AUTH_TOKEN",
        "TWILIO_PHONE_NUMBER"
    ]
    
    missing = []
    for var in required_vars:
        if not os.getenv(var):
            missing.append(var)
    
    if missing:
        print("❌ Missing required environment variables:")
        for var in missing:
            print(f"   - {var}")
        print("\n📝 Please update your .env file")
        return False
    
    print("✅ All environment variables configured")
    return True


def stream_output(proc, name):
    """Stream output from a subprocess."""
    try:
        for line in iter(proc.stdout.readline, ''):
            if line:
                print(f"[{name}] {line.rstrip()}")
    except Exception as e:
        print(f"[{name}] Error reading output: {e}")


def main():
    """Start both servers."""
    print("🎙️ Starting Nayan Voice Streaming Servers")
    print("=" * 50)
    
    # Check environment
    if not check_env():
        sys.exit(1)
    
    # Get script directory
    script_dir = Path(__file__).parent
    
    # Server paths
    twiml_server = script_dir / "main" / "twiml_server.py"
    ws_server = script_dir / "main" / "voice_stream_server.py"
    
    if not twiml_server.exists():
        print(f"❌ TwiML server not found: {twiml_server}")
        sys.exit(1)
    
    if not ws_server.exists():
        print(f"❌ WebSocket server not found: {ws_server}")
        sys.exit(1)
    
    print("\n🚀 Starting servers...")
    print("   📞 TwiML Server: http://localhost:5000")
    print("   🎙️ WebSocket Server: ws://localhost:8000")
    print("\n⚠️  Press Ctrl+C to stop both servers\n")
    
    twiml_proc = None
    ws_proc = None
    
    try:
        # Start both servers as subprocesses
        twiml_proc = subprocess.Popen(
            [sys.executable, str(twiml_server)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        ws_proc = subprocess.Popen(
            [sys.executable, str(ws_server)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # Create threads to read output from both processes
        twiml_thread = threading.Thread(target=stream_output, args=(twiml_proc, "TwiML"), daemon=True)
        ws_thread = threading.Thread(target=stream_output, args=(ws_proc, "WebSocket"), daemon=True)
        
        twiml_thread.start()
        ws_thread.start()
        
        # Monitor both processes
        while True:
            time.sleep(0.5)
            
            # Check if processes are still running
            twiml_status = twiml_proc.poll()
            ws_status = ws_proc.poll()
            
            if twiml_status is not None:
                print(f"\n❌ TwiML server stopped unexpectedly (exit code: {twiml_status})")
                if ws_proc:
                    ws_proc.terminate()
                break
            
            if ws_status is not None:
                print(f"\n❌ WebSocket server stopped unexpectedly (exit code: {ws_status})")
                if twiml_proc:
                    twiml_proc.terminate()
                break
    
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down servers...")
        if twiml_proc:
            twiml_proc.terminate()
        if ws_proc:
            ws_proc.terminate()
        
        if twiml_proc:
            twiml_proc.wait(timeout=5)
        if ws_proc:
            ws_proc.wait(timeout=5)
        
        print("✅ Servers stopped")
    
    except Exception as e:
        print(f"❌ Error: {e}")
        if twiml_proc:
            twiml_proc.terminate()
        if ws_proc:
            ws_proc.terminate()
        sys.exit(1)
        sys.exit(1)


if __name__ == "__main__":
    main()
