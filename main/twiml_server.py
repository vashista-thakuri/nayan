"""
TwiML endpoint server for handling incoming phone calls.
Returns TwiML that connects calls to the WebSocket streaming server.
"""

from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Configuration
WEBSOCKET_URL = os.getenv("WEBSOCKET_URL", "wss://your-domain.com:8000/voice-stream")


@app.route("/voice/incoming", methods=["POST"])
def incoming_call():
    """
    Handle incoming phone calls.
    Returns TwiML that connects the call to our WebSocket server.
    """
    response = VoiceResponse()
    
    # Get caller info
    from_number = request.form.get("From", "Unknown")
    to_number = request.form.get("To", "Unknown")
    call_sid = request.form.get("CallSid", "Unknown")
    
    print(f"📞 Incoming call from {from_number} to {to_number}")
    print(f"   Call SID: {call_sid}")
    
    # Optional: Greet the caller before streaming
    # response.say("Connecting you to Nayan AI Assistant", voice="Polly.Aditi")
    
    # Connect to WebSocket for bidirectional streaming
    connect = Connect()
    stream = Stream(url=WEBSOCKET_URL)
    
    # Optional: Add custom parameters
    stream.parameter(name="caller", value=from_number)
    stream.parameter(name="callSid", value=call_sid)
    
    connect.append(stream)
    response.append(connect)
    
    # This will keep the call alive until stream ends
    response.pause(length=60)
    
    return Response(str(response), mimetype="text/xml")


@app.route("/voice/status", methods=["POST"])
def call_status():
    """
    Handle call status callbacks.
    Optional endpoint for tracking call lifecycle.
    """
    call_sid = request.form.get("CallSid")
    call_status = request.form.get("CallStatus")
    
    print(f"📊 Call status update: {call_sid} - {call_status}")
    
    return Response("OK", mimetype="text/plain")


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "nayan-voice-twiml",
        "websocket_url": WEBSOCKET_URL
    }


@app.route("/", methods=["GET"])
def index():
    """Information endpoint."""
    return """
    <html>
    <head><title>Nayan Voice Streaming</title></head>
    <body>
        <h1>🎙️ Nayan AI Voice Streaming Server</h1>
        <p>TwiML endpoint is running.</p>
        <ul>
            <li><strong>Incoming Call Endpoint:</strong> /voice/incoming</li>
            <li><strong>Status Callback:</strong> /voice/status</li>
            <li><strong>Health Check:</strong> /health</li>
        </ul>
        <p>Configure your Twilio phone number to use: <code>/voice/incoming</code></p>
    </body>
    </html>
    """


if __name__ == "__main__":
    # Fix Windows console encoding
    import sys
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    
    port = int(os.getenv("TWIML_PORT", 5000))
    
    print("[TwiML] Nayan TwiML Server")
    print("=" * 50)
    print(f"[TwiML] Starting Flask server on port {port}")
    print(f"[TwiML] WebSocket URL: {WEBSOCKET_URL}")
    print("=" * 50)
    print("\n[TwiML] Twilio Configuration:")
    print(f"   Set your phone number webhook to:")
    print(f"   https://your-domain.com:{port}/voice/incoming")
    print("=" * 50)
    
    app.run(host="0.0.0.0", port=port, debug=False)
