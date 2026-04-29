"""IoT provider protocol — all providers implement this interface."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class IoTProvider(Protocol):
    """Abstract interface for IoT device control."""

    def send_command(self, device: str, command: str, value: str = "") -> str:
        """Send a command to a device. Returns status message."""
        ...

    def list_devices(self) -> str:
        """List all available devices and their states."""
        ...

    def get_status(self, device: str) -> str:
        """Get current status of a specific device."""
        ...
