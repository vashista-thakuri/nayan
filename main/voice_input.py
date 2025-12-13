import speech_recognition as sr
from typing import Optional

class VoiceInput:
    """Handle voice input using speech recognition."""
    
    def __init__(self):
        """Initialize the speech recognizer."""
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        
    def listen(self, timeout: int = 5, phrase_time_limit: int = 10) -> Optional[str]:
        """
        Listen for voice input and convert to text.
        
        Args:
            timeout (int): Maximum seconds to wait for speech to start
            phrase_time_limit (int): Maximum seconds for the phrase
            
        Returns:
            Optional[str]: Recognized text or None if failed
        """
        try:
            with sr.Microphone() as source:
                print("Listening. (speak now)")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                print("Processing speech. Please wait.")
                text = self.recognizer.recognize_google(audio)
                print(f"Recognized: {text}")
                return text
                
        except sr.WaitTimeoutError:
            print("No speech detected within timeout period")
            return None
        except sr.UnknownValueError:
            print("Could not understand audio")
            return None
        except sr.RequestError as e:
            print(f"Could not request results; {e}")
            return None
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def test_microphone(self) -> bool:
        """
        Test if microphone is working properly.
        
        Returns:
            bool: True if microphone is accessible
        """
        try:
            with sr.Microphone() as source:
                print("✓ Microphone is accessible")
                return True
        except Exception as e:
            print(f"✗ Microphone error: {e}")
            return False

def get_voice_input(use_voice: bool = True) -> Optional[str]:
    """
    Get input either from voice or text.
    
    Args:
        use_voice (bool): Whether to use voice input
        
    Returns:
        Optional[str]: User input or None
    """
    if use_voice:
        voice = VoiceInput()
        return voice.listen()
    else:
        return input("\nYou: ")
