"""Tests for the main application."""

import pytest
from pom10.app import format_time


class TestFormatTime:
    """Tests for format_time function."""

    def test_formats_zero(self):
        """Should format 0 as 00:00."""
        assert format_time(0) == "00:00"

    def test_formats_seconds_only(self):
        """Should format 45 seconds as 00:45."""
        assert format_time(45) == "00:45"

    def test_formats_minutes_and_seconds(self):
        """Should format 90 seconds as 01:30."""
        assert format_time(90) == "01:30"

    def test_formats_ten_minutes(self):
        """Should format 600 seconds as 10:00."""
        assert format_time(600) == "10:00"

    def test_formats_large_values(self):
        """Should format large values correctly."""
        assert format_time(3661) == "61:01"

    def test_handles_negative_values(self):
        """Should handle negative values using absolute value."""
        assert format_time(-60) == "01:00"
