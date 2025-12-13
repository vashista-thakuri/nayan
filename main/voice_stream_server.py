"""
Real-time voice streaming server for Nayan AI Assistant.
Handles bidirectional audio streaming between Twilio and AI agent.

Architecture:
    Phone Call → Twilio Media Stream → WebSocket → STT → Agent → TTS → Audio Back
"""

import asyncio
import base64
import json
import os
import sys
from typing import Optional, Dict, Any
from datetime import datetime
from dotenv import load_dotenv
import websockets
from deepgram import (
    DeepgramClient,
    DeepgramClientOptions,
    LiveTranscriptionEvents,
    LiveOptions,
)

load_dotenv()

# Fix Windows console encoding
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

def safe_print(msg):
    """Print with fallback for Windows encoding issues."""
    try:
        print(msg)
    except UnicodeEncodeError:
        # Strip emojis and special characters for Windows
        print(msg.encode('ascii', 'ignore').decode('ascii'))

class VoiceStreamHandler:
    """Manages real-time voice streaming with barge-in support."""
    
    def __init__(self):
        self.deepgram_api_key = os.getenv("DEEPGRAM_API_KEY")
        self.elevenlabs_api_key = os.getenv("ELEVEN_API_KEY")
        self.voice_id = os.getenv("VOICE_ID")
        
        # State management
        self.call_sid: Optional[str] = None
        self.stream_sid: Optional[str] = None
        self.is_speaking = False
        self.tts_task: Optional[asyncio.Task] = None
        self.conversation_history = []
        
        # Deepgram setup
        config = DeepgramClientOptions(
            verbose=True,
            options={"keepalive": "true"}
        )
        self.deepgram = DeepgramClient(self.deepgram_api_key, config)
        self.dg_connection = None
        
        # Audio buffer for partial transcripts
        self.partial_transcript = ""
        self.last_final_time = datetime.now()
        
    async def handle_websocket(self, websocket):
        """Main WebSocket handler for Twilio Media Streams."""
        print(f"🔌 New WebSocket connection from {websocket.remote_address}")
        
        try:
            # Start Deepgram connection
            await self.start_deepgram_connection(websocket)
            
            async for message in websocket:
                await self.handle_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            print("📞 Call ended - WebSocket closed")
        except Exception as e:
            print(f"❌ Error in WebSocket handler: {e}")
        finally:
            await self.cleanup()
    
    async def start_deepgram_connection(self, websocket):
        """Initialize Deepgram streaming STT connection."""
        try:
            self.dg_connection = self.deepgram.listen.websocket.v("1")
            
            # Configure for Twilio's μ-law 8kHz audio
            options = LiveOptions(
                model="nova-2",
                language="en-IN",  # Indian English
                encoding="mulaw",
                sample_rate=8000,
                channels=1,
                interim_results=True,  # Get partial transcripts
                punctuate=True,
                smart_format=True,
                utterance_end_ms=1000,  # 1 second of silence = end
            )
            
            # Set up event handlers
            self.dg_connection.on(LiveTranscriptionEvents.Transcript, 
                                 lambda data: asyncio.create_task(
                                     self.on_transcript(websocket, data)
                                 ))
            
            self.dg_connection.on(LiveTranscriptionEvents.Error, 
                                 lambda error: print(f"❌ Deepgram error: {error}"))
            
            # Start the connection
            if await self.dg_connection.start(options):
                print("✅ Deepgram connection established")
            else:
                print("❌ Failed to start Deepgram connection")
                
        except Exception as e:
            print(f"❌ Deepgram setup error: {e}")
    
    async def handle_message(self, websocket, message: str):
        """Process incoming WebSocket messages from Twilio."""
        try:
            data = json.loads(message)
            event = data.get("event")
            
            if event == "start":
                await self.handle_start(data)
                
            elif event == "media":
                await self.handle_media(data)
                
            elif event == "stop":
                await self.handle_stop(data)
                
            elif event == "mark":
                # TTS playback completion markers
                await self.handle_mark(data)
                
        except json.JSONDecodeError:
            print(f"⚠️ Invalid JSON received: {message[:100]}")
        except Exception as e:
            print(f"❌ Error handling message: {e}")
    
    async def handle_start(self, data: Dict[str, Any]):
        """Handle stream start event."""
        self.stream_sid = data["start"]["streamSid"]
        self.call_sid = data["start"]["callSid"]
        
        print(f"📞 Call started")
        print(f"   Stream SID: {self.stream_sid}")
        print(f"   Call SID: {self.call_sid}")
        
        # Send initial greeting
        await self.send_ai_response(
            "Hello! I'm Nayan, your personal AI assistant. How can I help you today?"
        )
    
    async def handle_media(self, data: Dict[str, Any]):
        """Handle incoming audio frames."""
        try:
            # Extract audio payload (base64 encoded μ-law)
            payload = data["media"]["payload"]
            audio_bytes = base64.b64decode(payload)
            
            # Send to Deepgram for transcription
            if self.dg_connection:
                self.dg_connection.send(audio_bytes)
                
        except Exception as e:
            print(f"❌ Error processing media: {e}")
    
    async def handle_stop(self, data: Dict[str, Any]):
        """Handle stream stop event."""
        print("📞 Stream stopped")
        await self.cleanup()
    
    async def handle_mark(self, data: Dict[str, Any]):
        """Handle TTS completion markers."""
        mark_name = data.get("mark", {}).get("name")
        if mark_name:
            print(f"✅ TTS mark completed: {mark_name}")
            self.is_speaking = False
    
    async def on_transcript(self, websocket, data):
        """Handle transcription results from Deepgram."""
        try:
            transcript = data.channel.alternatives[0].transcript
            
            if not transcript.strip():
                return
            
            is_final = data.is_final
            
            if is_final:
                print(f"👤 User (final): {transcript}")
                self.last_final_time = datetime.now()
                
                # Implement barge-in: cancel ongoing TTS
                if self.is_speaking and self.tts_task:
                    print("🛑 User interrupted - canceling TTS")
                    self.tts_task.cancel()
                    self.is_speaking = False
                    await self.send_clear_audio(websocket)
                
                # Process with AI agent
                await self.process_user_input(websocket, transcript)
                
                # Clear partial transcript buffer
                self.partial_transcript = ""
                
            else:
                # Partial transcript - for barge-in detection
                self.partial_transcript = transcript
                print(f"👤 User (partial): {transcript}")
                
                # If we're playing TTS and user starts talking, interrupt
                if self.is_speaking and len(transcript.split()) > 2:
                    print("🛑 Barge-in detected - stopping TTS")
                    if self.tts_task:
                        self.tts_task.cancel()
                    self.is_speaking = False
                    await self.send_clear_audio(websocket)
                    
        except Exception as e:
            print(f"❌ Transcript handling error: {e}")
    
    async def process_user_input(self, websocket, text: str):
        """Process user input with AI agent and respond."""
        try:
            # Add to conversation history
            self.conversation_history.append({
                "role": "user",
                "content": text,
                "timestamp": datetime.now().isoformat()
            })
            
            # TODO: Integrate with your existing agent from app.py
            # For now, using a simple response
            response = await self.get_agent_response(text)
            
            # Send AI response as audio
            await self.send_ai_response(response)
            
        except Exception as e:
            print(f"❌ Error processing user input: {e}")
            await self.send_ai_response("I'm sorry, I encountered an error. Could you repeat that?")
    
    async def get_agent_response(self, user_input: str) -> str:
        """
        Get response from AI agent.
        TODO: Integrate with your existing LangChain agent from app.py
        """
        # Placeholder - replace with actual agent integration
        
        # Simple intent detection
        user_lower = user_input.lower()
        
        if "schedule" in user_lower or "meeting" in user_lower:
            return "I can help you schedule a meeting. What time works for you?"
        elif "reminder" in user_lower:
            return "I'll set a reminder for you. When would you like to be reminded?"
        elif "news" in user_lower:
            return "I can fetch the latest news for you. What topic are you interested in?"
        elif "call" in user_lower or "phone" in user_lower:
            return "I can place a call for you. Who would you like me to call?"
        else:
            return f"I heard you say: {user_input}. How can I help with that?"
    
    async def send_ai_response(self, text: str):
        """Send AI response as streaming audio to Twilio."""
        print(f"🤖 AI: {text}")
        
        # Add to conversation history
        self.conversation_history.append({
            "role": "assistant",
            "content": text,
            "timestamp": datetime.now().isoformat()
        })
        
        # Create TTS task
        self.tts_task = asyncio.create_task(self.stream_tts(text))
        
        try:
            await self.tts_task
        except asyncio.CancelledError:
            print("⚠️ TTS task was cancelled (barge-in)")
    
    async def stream_tts(self, text: str):
        """Stream TTS audio to Twilio in real-time."""
        import requests
        
        self.is_speaking = True
        
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}/stream"
            
            headers = {
                "Accept": "audio/mpeg",
                "xi-api-key": self.elevenlabs_api_key,
                "Content-Type": "application/json"
            }
            
            data = {
                "text": text,
                "model_id": "eleven_turbo_v2",  # Fastest model
                "voice_settings": {
                    "stability": 0.4,
                    "similarity_boost": 0.75,
                    "style": 0.0,
                    "use_speaker_boost": True
                },
                "optimize_streaming_latency": 4  # Maximum optimization
            }
            
            # Stream the response
            with requests.post(url, json=data, headers=headers, stream=True, verify=False) as response:
                response.raise_for_status()
                
                # Convert MP3 to μ-law and send to Twilio
                # Note: This is simplified - production needs proper audio conversion
                for chunk in response.iter_content(chunk_size=4096):
                    if chunk:
                        # Base64 encode for Twilio
                        payload = base64.b64encode(chunk).decode('utf-8')
                        
                        # Send to Twilio (this needs websocket reference)
                        # Stored in handle_websocket context
                        # await websocket.send(json.dumps({
                        #     "event": "media",
                        #     "streamSid": self.stream_sid,
                        #     "media": {
                        #         "payload": payload
                        #     }
                        # }))
                        
                        # Small delay to prevent overwhelming
                        await asyncio.sleep(0.02)
            
            self.is_speaking = False
            print("✅ TTS streaming completed")
            
        except asyncio.CancelledError:
            print("🛑 TTS streaming cancelled")
            raise
        except Exception as e:
            print(f"❌ TTS streaming error: {e}")
            self.is_speaking = False
    
    async def send_clear_audio(self, websocket):
        """Clear audio buffer on Twilio side."""
        try:
            await websocket.send(json.dumps({
                "event": "clear",
                "streamSid": self.stream_sid
            }))
        except Exception as e:
            print(f"❌ Error clearing audio: {e}")
    
    async def cleanup(self):
        """Clean up resources."""
        print("🧹 Cleaning up resources...")
        
        if self.tts_task and not self.tts_task.done():
            self.tts_task.cancel()
        
        if self.dg_connection:
            try:
                await self.dg_connection.finish()
            except:
                pass
        
        self.is_speaking = False
        print("✅ Cleanup complete")


# Global handler instance
handler = VoiceStreamHandler()


async def websocket_handler(websocket, path):
    """WebSocket endpoint handler."""
    await handler.handle_websocket(websocket)


async def start_server():
    """Start the WebSocket server."""
    # Fix Windows console encoding
    import sys
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    
    port = int(os.getenv("VOICE_STREAM_PORT", 8000))
    
    print("[WebSocket] Nayan Voice Streaming Server")
    print("=" * 50)
    print(f"[WebSocket] Starting WebSocket server on port {port}")
    print(f"[WebSocket] WebSocket URL: wss://your-domain.com:{port}/voice-stream")
    print("=" * 50)
    
    async with websockets.serve(websocket_handler, "0.0.0.0", port):
        print(f"[WebSocket] Server running on port {port}")
        print("[WebSocket] Waiting for connections...")
        await asyncio.Future()  # Run forever


if __name__ == "__main__":
    asyncio.run(start_server())
