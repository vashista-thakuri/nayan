"""Home Assistant IoT provider — real device control via HA REST API.

Requires:
  - HOMEASSISTANT_URL: e.g. http://192.168.1.100:8123
  - HOMEASSISTANT_TOKEN: Long-lived access token from HA

Setup:
  1. Go to your Home Assistant instance → Profile → Long-Lived Access Tokens
  2. Create a token and set it in your .env file
  3. Set IOT_PROVIDER=homeassistant in .env
"""

from __future__ import annotations

from typing import Optional

import httpx

from nayan.observability.logging import get_logger

log = get_logger(__name__)


class HomeAssistantProvider:
    """Real Home Assistant integration via REST API."""

    def __init__(self, url: str, token: str):
        self._url = url.rstrip("/")
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def _api(self, method: str, path: str, json: dict | None = None) -> dict | list | None:
        """Make an authenticated request to HA API."""
        try:
            resp = httpx.request(
                method,
                f"{self._url}/api{path}",
                headers=self._headers,
                json=json,
                timeout=10,
            )
            resp.raise_for_status()
            return resp.json() if resp.content else None
        except httpx.HTTPStatusError as e:
            log.error("ha_api_error", status=e.response.status_code, path=path)
            return None
        except Exception as e:
            log.error("ha_connection_error", error=str(e))
            return None

    def send_command(self, device: str, command: str, value: str = "") -> str:
        """Send a command to a Home Assistant entity.

        Maps common commands to HA service calls:
        - power on/off → homeassistant.turn_on / turn_off
        - brightness → light.turn_on with brightness
        - temperature → climate.set_temperature
        """
        entity_id = device if "." in device else f"switch.{device}"

        if command in ("power", "toggle"):
            service = "turn_on" if value in ("on", "1", "") else "turn_off"
            domain = entity_id.split(".")[0]
            result = self._api("POST", f"/services/{domain}/{service}", {"entity_id": entity_id})
            if result is not None:
                return f"✅ {entity_id}: {service}"
            return f"❌ Failed to {service} {entity_id}. Check entity ID."

        elif command == "brightness" and entity_id.startswith("light."):
            brightness = int(value) if value.isdigit() else 128
            result = self._api("POST", "/services/light/turn_on", {
                "entity_id": entity_id,
                "brightness": brightness,
            })
            if result is not None:
                return f"✅ {entity_id}: brightness={brightness}"
            return f"❌ Failed to set brightness on {entity_id}."

        elif command in ("temperature", "temp") and entity_id.startswith("climate."):
            temp = float(value) if value else 22.0
            result = self._api("POST", "/services/climate/set_temperature", {
                "entity_id": entity_id,
                "temperature": temp,
            })
            if result is not None:
                return f"✅ {entity_id}: temperature={temp}°C"
            return f"❌ Failed to set temperature on {entity_id}."

        else:
            # Generic service call attempt
            domain = entity_id.split(".")[0]
            result = self._api("POST", f"/services/{domain}/{command}", {
                "entity_id": entity_id,
                **({"value": value} if value else {}),
            })
            if result is not None:
                return f"✅ {entity_id}: {command}={value or 'executed'}"
            return f"❌ Failed: {domain}/{command} on {entity_id}."

    def list_devices(self) -> str:
        """List all HA entities."""
        states = self._api("GET", "/states")
        if not states or not isinstance(states, list):
            return "❌ Could not fetch devices from Home Assistant."

        # Group by domain
        domains: dict[str, list] = {}
        for entity in states:
            eid = entity.get("entity_id", "")
            domain = eid.split(".")[0]
            if domain in ("light", "switch", "climate", "fan", "cover", "media_player"):
                domains.setdefault(domain, []).append(entity)

        if not domains:
            return "No controllable devices found in Home Assistant."

        lines = ["🏠 Home Assistant Devices:"]
        for domain, entities in sorted(domains.items()):
            lines.append(f"\n**{domain.title()}s** ({len(entities)}):")
            for e in entities[:10]:  # Limit per domain
                name = e.get("attributes", {}).get("friendly_name", e["entity_id"])
                state = e.get("state", "unknown")
                lines.append(f"  - {name} (`{e['entity_id']}`): {state}")
            if len(entities) > 10:
                lines.append(f"  ... and {len(entities) - 10} more")

        return "\n".join(lines)

    def get_status(self, device: str) -> str:
        """Get status of a specific HA entity."""
        entity_id = device if "." in device else f"switch.{device}"
        state = self._api("GET", f"/states/{entity_id}")
        if not state:
            return f"❌ Entity '{entity_id}' not found or unreachable."

        name = state.get("attributes", {}).get("friendly_name", entity_id)
        current = state.get("state", "unknown")
        attrs = state.get("attributes", {})

        info = [f"**{name}** (`{entity_id}`): {current}"]
        for key in ("brightness", "temperature", "current_temperature", "hvac_action"):
            if key in attrs:
                info.append(f"  - {key}: {attrs[key]}")

        return "\n".join(info)
