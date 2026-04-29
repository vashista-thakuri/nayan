"""Tests for system tools."""

from __future__ import annotations


def test_get_current_time():
    """Should return IST time."""
    from nayan.tools.system_tools import get_current_time

    result = get_current_time.invoke({})
    assert "IST" in result
    assert "Asia/Kolkata" in result


def test_get_day_of_week():
    """Should return correct day for known dates."""
    from nayan.tools.system_tools import get_day_of_week

    # 2026-01-01 is a Thursday
    result = get_day_of_week.invoke({"date_string": "2026-01-01"})
    assert "Thursday" in result


def test_get_day_of_week_invalid():
    """Should return error for invalid date."""
    from nayan.tools.system_tools import get_day_of_week

    result = get_day_of_week.invoke({"date_string": "not-a-date"})
    assert "Error" in result
