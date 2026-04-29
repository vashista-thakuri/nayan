"""Alexa Smart Home stub — placeholder with setup instructions.

Real Alexa Smart Home integration requires:
1. An AWS Lambda function to handle Smart Home skill directives
2. An Alexa Smart Home Skill linked to your Amazon account
3. Account linking via OAuth2

This module provides a stub that returns helpful instructions.
For actual Alexa control, consider using Home Assistant's Alexa integration
(which exposes HA devices to Alexa) rather than controlling Alexa FROM your app.

Alternative approach:
  Use Home Assistant + Alexa Media Player custom component to send TTS
  commands and control Alexa devices via HA. Then use the HA provider above.
"""

from __future__ import annotations


class AlexaProvider:
    """Alexa stub — returns instructions instead of controlling devices."""

    def send_command(self, device: str, command: str, value: str = "") -> str:
        return (
            "⚠️ Alexa integration is not configured.\n\n"
            "**To enable Alexa control:**\n"
            "1. Use Home Assistant with the Alexa Media Player component\n"
            "2. Set IOT_PROVIDER=homeassistant in your .env\n"
            "3. Your Alexa devices will appear as HA media_player entities\n\n"
            "Direct Alexa API control requires an AWS Lambda + Smart Home Skill."
        )

    def list_devices(self) -> str:
        return self.send_command("", "")

    def get_status(self, device: str) -> str:
        return self.send_command(device, "status")
