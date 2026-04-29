"""Tests for IoT tools."""

from __future__ import annotations


def test_iot_lifecycle():
    """Create device → status → list lifecycle."""
    from nayan.tools.iot_tools import iot_device_command, iot_device_status, iot_list_devices

    # Create
    result = iot_device_command.invoke({"device": "test_light", "command": "power", "value": "on"})
    assert "power=on" in result

    # Status
    status = iot_device_status.invoke({"device": "test_light"})
    assert "power=on" in status

    # List
    listing = iot_list_devices.invoke({})
    assert "test_light" in listing


def test_iot_device_not_found():
    """Should return helpful message for unknown device."""
    from nayan.tools.iot_tools import iot_device_status

    result = iot_device_status.invoke({"device": "nonexistent_device_xyz"})
    assert "not found" in result.lower()
