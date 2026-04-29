"""Voice input module (refactored from main/voice_input.py)."""

from __future__ import annotations

from typing import Optional

from nayan.observability.logging import get_logger

log = get_logger(__name__)


class VoiceInput:
    """Voice input via speech recognition."""

    def __init__(self):
        import speech_recognition as sr

        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        self._sr = sr

    def listen(self, timeout: int = 5, phrase_time_limit: int = 10) -> Optional[str]:
        """Listen and transcribe.  Returns text or None."""
        try:
            with self._sr.Microphone() as source:
                print("🎤 Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
                print("⏳ Processing...")
                text = self.recognizer.recognize_google(audio)
                print(f"✓ Heard: {text}")
                return text
        except self._sr.WaitTimeoutError:
            print("No speech detected.")
            return None
        except self._sr.UnknownValueError:
            print("Could not understand audio.")
            return None
        except self._sr.RequestError as e:
            log.error("speech_recognition_error", error=str(e))
            print(f"Speech service error: {e}")
            return None
        except Exception as e:
            log.error("voice_input_error", error=str(e))
            return None

    def test_microphone(self) -> bool:
        try:
            with self._sr.Microphone():
                print("✓ Microphone accessible")
                return True
        except Exception as e:
            print(f"✗ Microphone error: {e}")
            return False
