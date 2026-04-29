"""Mock IoT provider — in-memory simulation for testing/demo.

All device state lives in memory and resets on restart.
Clearly labeled as simulated for transparency.
"""

from __future__ import annotations


class MockIoTProvider:
    """In-memory IoT simulation. No real devices are controlled."""

    def __init__(self):
        self._devices: dict[str, dict[str, str]] = {}

    def send_command(self, device: str, command: str, value: str = "") -> str:
        """Simulate sending a command. State persists in memory only."""
        self._devices.setdefault(device, {})
        self._devices[device][command] = value or "on"
        return f"[MOCK] Device '{device}': {command}={self._devices[device][command]}"

    def list_devices(self) -> str:
        """List all simulated devices."""
        if not self._devices:
            return "[MOCK] No devices registered. Send a command to create one."
        lines = []
        for dev, cmds in self._devices.items():
            status = ", ".join(f"{k}={v}" for k, v in cmds.items())
            lines.append(f"- {dev}: {status}")
        return "🏠 IoT Devices [MOCK]:\n" + "\n".join(lines)

    def get_status(self, device: str) -> str:
        """Get simulated device status."""
        if device not in self._devices:
            return f"[MOCK] Device '{device}' not found. Use list_devices to see available."
        cmds = self._devices[device]
        if not cmds:
            return f"[MOCK] Device '{device}' has no state set."
        status = ", ".join(f"{k}={v}" for k, v in cmds.items())
        return f"[MOCK] {device}: {status}"
