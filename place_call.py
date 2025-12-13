"""
Script to place an outbound call using Twilio.
This will call a phone number and play a message or connect to your AI assistant.
"""

import os
from twilio.rest import Client
from twilio.http.http_client import TwilioHttpClient
from dotenv import load_dotenv
import urllib3

# Suppress SSL warnings for corporate networks
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()

# Twilio credentials
account_sid = os.getenv("TWILIO_ACCOUNT_SID")
auth_token = os.getenv("TWILIO_AUTH_TOKEN")
twilio_phone = os.getenv("TWILIO_PHONE_NUMBER")

# Configure Twilio client for corporate networks
http_client = TwilioHttpClient()
http_client.session.verify = False
client = Client(account_sid, auth_token, http_client=http_client)


def place_call(to_number, message=None, use_ai=False):
    """
    Place an outbound call.
    
    Args:
        to_number (str): Destination phone number in E.164 format (e.g., +919876543210)
        message (str): Message to speak (if use_ai=False)
        use_ai (bool): If True, connects to your AI voice assistant
    
    Returns:
        str: Call SID if successful
    """
    try:
        if use_ai:
            # Connect to your voice streaming AI assistant
            twiml_url = os.getenv("TWIML_WEBHOOK_URL", "https://f5de89a84ba12e.lhr.life/voice/incoming")
            
            print(f"🔗 Using webhook: {twiml_url}")
            print(f"📞 Calling {to_number}...")
            
            call = client.calls.create(
                to=to_number,
                from_=twilio_phone,
                url=twiml_url,
                method="POST",
                status_callback=twiml_url.replace("/voice/incoming", "/voice/status"),
                status_callback_event=["initiated", "ringing", "answered", "completed"],
                status_callback_method="POST"
            )
            print(f"✅ AI call initiated to {to_number}")
            print(f"📞 Call SID: {call.sid}")
            print(f"📊 Status: {call.status}")
            print(f"\n⚠️  If you hear 'application error', check:")
            print(f"   1. TwiML server is running (should see logs)")
            print(f"   2. SSH tunnel is still active")
            print(f"   3. Webhook URL is correct: {twiml_url}")
            return call.sid
            
        else:
            # Simple TTS message
            if not message:
                message = "Hello, this is a call from Nayan AI assistant."
            
            twiml = f"<Response><Say>{message}</Say></Response>"
            
            call = client.calls.create(
                to=to_number,
                from_=twilio_phone,
                twiml=twiml
            )
            print(f"✅ Call initiated to {to_number}")
            print(f"📞 Call SID: {call.sid}")
            print(f"📊 Status: {call.status}")
            print(f"💬 Message: {message}")
            return call.sid
            
    except Exception as e:
        print(f"❌ Error placing call: {e}")
        return None


def check_call_status(call_sid):
    """Check the status of a call."""
    try:
        call = client.calls(call_sid).fetch()
        print(f"📊 Call Status: {call.status}")
        print(f"⏱️  Duration: {call.duration} seconds")
        print(f"💰 Price: {call.price} {call.price_unit}")
        return call.status
    except Exception as e:
        print(f"❌ Error checking call status: {e}")
        return None


def list_recent_calls(limit=5):
    """List recent calls."""
    try:
        calls = client.calls.list(limit=limit)
        print(f"\n📞 Recent Calls (Last {limit}):\n")
        for call in calls:
            print(f"  To: {call.to}")
            print(f"  From: {call.from_}")
            print(f"  Status: {call.status}")
            print(f"  Duration: {call.duration}s")
            print(f"  SID: {call.sid}")
            print(f"  Created: {call.date_created}")
            print("-" * 50)
    except Exception as e:
        print(f"❌ Error listing calls: {e}")


if __name__ == "__main__":
    import sys
    
    print("📞 Twilio Outbound Call Script")
    print("=" * 50)
    
    # Check if Twilio is configured
    if not all([account_sid, auth_token, twilio_phone]):
        print("❌ Twilio credentials not configured in .env file")
        sys.exit(1)
    
    print(f"✅ Twilio configured")
    print(f"📱 From: {twilio_phone}")
    print("=" * 50)
    
    # Interactive mode
    if len(sys.argv) > 1:
        # Command line mode
        to_number = sys.argv[1]
        
        if len(sys.argv) > 2 and sys.argv[2].lower() == "ai":
            # AI assistant call
            place_call(to_number, use_ai=True)
        else:
            # Simple message call
            message = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else None
            place_call(to_number, message=message)
    else:
        # Interactive menu
        print("\nOptions:")
        print("1. Place call with AI assistant")
        print("2. Place call with custom message")
        print("3. Check call status")
        print("4. List recent calls")
        print("5. Exit")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == "1":
            to_number = input("Enter phone number (E.164 format, e.g., +919876543210): ").strip()
            place_call(to_number, use_ai=True)
            
        elif choice == "2":
            to_number = input("Enter phone number (E.164 format): ").strip()
            message = input("Enter message to speak: ").strip()
            place_call(to_number, message=message)
            
        elif choice == "3":
            call_sid = input("Enter Call SID: ").strip()
            check_call_status(call_sid)
            
        elif choice == "4":
            limit = input("How many recent calls? (default 5): ").strip()
            limit = int(limit) if limit else 5
            list_recent_calls(limit)
            
        elif choice == "5":
            print("👋 Goodbye!")
            sys.exit(0)
            
        else:
            print("❌ Invalid choice")

"""
Usage Examples:

1. Interactive mode:
   python place_call.py

2. Quick call with AI:
   python place_call.py +919876543210 ai

3. Quick call with message:
   python place_call.py +919876543210 "Hello, this is a test call"

4. From Python code:
   from place_call import place_call
   place_call("+919876543210", use_ai=True)
   place_call("+919876543210", message="Custom message")
"""
