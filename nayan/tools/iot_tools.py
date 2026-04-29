"""IoT device control tools — delegates to configured provider.

Supports Home Assistant (real), Alexa (stub), or Mock (in-memory).
Set IOT_PROVIDER in .env: "homeassistant" | "alexa" | "mock" (default).
"""

from __future__ import annotations

from typing import Optional

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# Lazy-initialized provider instance
_provider = None


def _get_provider():
    """Get or create the IoT provider based on config."""
    global _provider
    if _provider is not None:
        return _provider

    from nayan.config import get_settings
    settings = get_settings()
    provider_name = getattr(settings, "iot_provider", "mock")

    if provider_name == "homeassistant":
        url = getattr(settings, "homeassistant_url", "")
        token = getattr(settings, "homeassistant_token", "")
        if url and token:
            from nayan.services.iot.homeassistant import HomeAssistantProvider
            _provider = HomeAssistantProvider(url=url, token=token)
            log.info("iot_provider_init", provider="homeassistant", url=url)
        else:
            log.warning("iot_ha_not_configured", msg="Missing HOMEASSISTANT_URL or HOMEASSISTANT_TOKEN, falling back to mock")
            from nayan.services.iot.mock import MockIoTProvider
            _provider = MockIoTProvider()
    elif provider_name == "alexa":
        from nayan.services.iot.alexa import AlexaProvider
        _provider = AlexaProvider()
        log.info("iot_provider_init", provider="alexa")
    else:
        from nayan.services.iot.mock import MockIoTProvider
        _provider = MockIoTProvider()
        log.info("iot_provider_init", provider="mock")

    return _provider


@tool
def iot_device_command(device: str, command: str, value: str = "") -> str:
    """Send a command to an IoT device.

    Args:
        device: Device identifier (e.g., "light.bedroom", "switch.ac_living").
               For Home Assistant, use entity_id format (domain.name).
        command: Command to execute (e.g., "power", "brightness", "temperature").
        value: Desired value (e.g., "on", "off", "128", "22.5").
    """
    provider = _get_provider()
    return provider.send_command(device, command, value)


@tool
def iot_list_devices() -> str:
    """List all available IoT devices and their current state."""
    provider = _get_provider()
    return provider.list_devices()


@tool
def iot_device_status(device: str) -> str:
    """Get the current status of a specific IoT device.

    Args:
        device: Device identifier (e.g., "light.bedroom", "switch.ac").
    """
    provider = _get_provider()
    return provider.get_status(device)


TOOLS = [iot_device_command, iot_list_devices, iot_device_status]
