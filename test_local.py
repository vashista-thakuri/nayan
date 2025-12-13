"""Test local server connectivity"""
import requests
import urllib3

# Disable SSL warnings for localhost.run tunnels
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

print("🧪 Testing Local Server")
print("="*50)

# Test local server
try:
    response = requests.post("http://localhost:5000/voice/incoming")
    print(f"✅ Local server responding: {response.status_code}")
    print(f"Response preview: {response.text[:200]}")
except Exception as e:
    print(f"❌ Local server error: {e}")

print("\n🌐 Testing Public Webhook")
print("="*50)

# Test public webhook
try:
    response = requests.post("https://979abf863be1a9.lhr.life/voice/incoming", timeout=5, verify=False)
    print(f"✅ Public webhook responding: {response.status_code}")
    print(f"Response preview: {response.text[:200]}")
except requests.exceptions.Timeout:
    print("❌ Public webhook timeout - tunnel might be slow")
except requests.exceptions.ConnectionError:
    print("❌ Public webhook connection error - tunnel not forwarding")
except Exception as e:
    print(f"❌ Public webhook error: {e}")
