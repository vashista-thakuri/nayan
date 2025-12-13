"""
Test if your TwiML webhook is accessible and responding correctly.
"""

import requests
import urllib3
from dotenv import load_dotenv
import os

# Disable SSL warnings for localhost.run tunnels
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()

def test_webhook():
    """Test the TwiML webhook endpoint."""
    
    # Get webhook URL
    webhook_url = os.getenv("TWIML_WEBHOOK_URL", "https://f5de89a84ba12e.lhr.life/voice/incoming")
    
    print("🧪 Testing Webhook Accessibility")
    print("=" * 50)
    print(f"🔗 Webhook URL: {webhook_url}")
    print()
    
    # Test 1: Check if URL is reachable
    try:
        print("1️⃣ Testing basic connectivity...")
        response = requests.get(webhook_url.replace("/voice/incoming", "/health"), timeout=10, verify=False)
        print(f"   ✅ Server is reachable!")
        print(f"   Status: {response.status_code}")
        print(f"   Response: {response.text[:100]}")
    except requests.exceptions.Timeout:
        print(f"   ❌ Timeout - Server not responding")
        return False
    except requests.exceptions.ConnectionError:
        print(f"   ❌ Connection error - Server might be down")
        print(f"   💡 Check if:")
        print(f"      - Voice servers are running (python start_voice_servers.py)")
        print(f"      - SSH tunnels are active")
        return False
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    print()
    
    # Test 2: Test the actual incoming endpoint (simulate Twilio request)
    try:
        print("2️⃣ Testing /voice/incoming endpoint...")
        
        # Simulate Twilio POST request
        data = {
            "CallSid": "TEST_CALL_SID_123",
            "From": "+919876543210",
            "To": "+18555522138",
            "CallStatus": "ringing",
            "Direction": "inbound"
        }
        
        response = requests.post(webhook_url, data=data, timeout=10, verify=False)
        print(f"   ✅ Endpoint responded!")
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            print(f"   ✅ TwiML Response received")
            print(f"\n   Response preview:")
            print(f"   {response.text[:200]}")
            
            # Check if it contains valid TwiML
            if "<Response>" in response.text and "<Connect>" in response.text:
                print(f"\n   ✅ Valid TwiML structure detected!")
                print(f"   ✅ Webhook is working correctly!")
                return True
            else:
                print(f"\n   ⚠️  Response doesn't look like TwiML")
                return False
        else:
            print(f"   ❌ Unexpected status code: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error testing endpoint: {e}")
        return False


def test_websocket_url():
    """Test if WebSocket URL is configured correctly."""
    websocket_url = os.getenv("WEBSOCKET_URL", "")
    
    print()
    print("3️⃣ Checking WebSocket configuration...")
    
    if not websocket_url:
        print("   ❌ WEBSOCKET_URL not set in .env")
        return False
    
    print(f"   WebSocket URL: {websocket_url}")
    
    if websocket_url.startswith("wss://"):
        print(f"   ✅ Using secure WebSocket (wss://)")
    elif websocket_url.startswith("ws://"):
        print(f"   ⚠️  Using unsecure WebSocket (ws://) - Twilio requires wss://")
    else:
        print(f"   ❌ Invalid WebSocket URL format")
        return False
    
    return True


if __name__ == "__main__":
    print("🎙️ Nayan Voice Webhook Testing")
    print("=" * 50)
    print()
    
    # Run tests
    webhook_ok = test_webhook()
    ws_ok = test_websocket_url()
    
    print()
    print("=" * 50)
    print("📊 Test Results:")
    print(f"   Webhook: {'✅ PASS' if webhook_ok else '❌ FAIL'}")
    print(f"   WebSocket Config: {'✅ PASS' if ws_ok else '❌ FAIL'}")
    print()
    
    if webhook_ok and ws_ok:
        print("🎉 All tests passed! You can make calls now.")
        print()
        print("To place a call:")
        print("   python place_call.py +919876543210 ai")
    else:
        print("❌ Some tests failed. Fix the issues above before making calls.")
        print()
        print("Common fixes:")
        print("   1. Restart voice servers: python start_voice_servers.py")
        print("   2. Check SSH tunnels are active")
        print("   3. Update .env with correct URLs")
