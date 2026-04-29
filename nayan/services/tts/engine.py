"""TTS provider protocol and factory."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from nayan.observability.logging import get_logger

log = get_logger(__name__)


@runtime_checkable
class TTSProvider(Protocol):
    """Interface for text-to-speech providers."""

    def speak(self, text: str) -> None:
        """Synthesise and play audio for the given text."""
        ...


class ElevenLabsProvider:
    """ElevenLabs cloud TTS provider."""

    def __init__(self, api_key: str, voice_id: str):
        self.api_key = api_key
        self.voice_id = voice_id

    def speak(self, text: str) -> None:
        import io

        import httpx
        import pygame

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}/stream"
        headers = {"Accept": "audio/mpeg", "xi-api-key": self.api_key, "Content-Type": "application/json"}
        data = {
            "text": text,
            "model_id": "eleven_multilingual_v1",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
        }

        resp = httpx.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code != 200:
            raise RuntimeError(f"TTS failed: {resp.text}")

        audio_data = io.BytesIO(resp.content)
        pygame.mixer.init()
        pygame.mixer.music.load(audio_data)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)


class NoopProvider:
    """Silent provider when TTS is disabled."""

    def speak(self, text: str) -> None:
        pass


_provider: TTSProvider | None = None


def init_tts(provider_name: str, **kwargs) -> None:
    """Initialise the TTS provider based on config."""
    global _provider
    if provider_name == "elevenlabs":
        _provider = ElevenLabsProvider(api_key=kwargs["api_key"], voice_id=kwargs["voice_id"])
        log.info("tts_initialised", provider="elevenlabs")
    elif provider_name == "none":
        _provider = NoopProvider()
    else:
        log.warning("unknown_tts_provider", provider=provider_name)
        _provider = NoopProvider()


def get_tts() -> TTSProvider:
    if _provider is None:
        return NoopProvider()
    return _provider
