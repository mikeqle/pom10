"""Tests for the main application."""

import pytest
from pom10.app import format_time, truncate_task_name, build_timer_line, get_timer_mode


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


class TestTruncateTaskName:
    """Tests for truncate_task_name function."""

    def test_empty_string(self):
        """Should return empty string for empty input."""
        assert truncate_task_name("") == ""

    def test_short_name_unchanged(self):
        """Should not truncate short names."""
        assert truncate_task_name("test") == "test"

    def test_exact_max_length(self):
        """Should not truncate name exactly at max length."""
        name = "a" * 20
        assert truncate_task_name(name) == name

    def test_truncates_long_name(self):
        """Should truncate long names with ellipsis."""
        name = "create a new dashboard api mobile app"
        result = truncate_task_name(name)
        assert len(result) == 20
        assert result.endswith("...")

    def test_truncates_to_custom_length(self):
        """Should respect custom max length."""
        name = "this is a long task name"
        result = truncate_task_name(name, max_len=10)
        assert len(result) == 10
        assert result.endswith("...")
        assert result == "this is..."

    def test_preserves_content_before_ellipsis(self):
        """Should preserve as much content as possible."""
        name = "abcdefghijklmnopqrstuvwxyz1234567890"
        result = truncate_task_name(name, max_len=20)
        assert result == "abcdefghijklmnopq..."


class TestBuildTimerLine:
    """Tests for build_timer_line function."""

    def test_focus_mode_no_task(self):
        """Should build focus line without task."""
        line = build_timer_line("10:00", "", is_overtime=False)
        assert "FOCUS:" in line
        assert "10:00" in line
        assert "c=done" in line
        assert "e=stop" in line
        assert "[" not in line

    def test_focus_mode_with_task(self):
        """Should build focus line with task."""
        line = build_timer_line("10:00", "my task", is_overtime=False)
        assert "FOCUS:" in line
        assert "[my task]" in line

    def test_overtime_mode(self):
        """Should build overtime line."""
        line = build_timer_line("05:30", "my task", is_overtime=True)
        assert "OVERTIME:" in line
        assert "+05:30" in line
        assert "p=pause" in line
        assert "c=done" in line
        assert "e=stop" in line

    def test_long_task_name_truncated(self):
        """Should truncate long task names."""
        long_name = "create a new dashboard api mobile app"
        line = build_timer_line("10:00", long_name, is_overtime=False)
        assert "..." in line
        assert long_name not in line

    def test_line_never_exceeds_79_chars(self):
        """Line should never exceed 79 characters."""
        # Test with very long task name
        long_name = "a" * 100
        line = build_timer_line("10:00", long_name, is_overtime=False)
        assert len(line) <= 79

        # Test with empty task
        line = build_timer_line("10:00", "", is_overtime=False)
        assert len(line) <= 79

        # Test overtime with long name
        line = build_timer_line("99:59", long_name, is_overtime=True)
        assert len(line) <= 79

    def test_focus_line_max_length_with_max_task(self):
        """Focus line with 20-char task should be under 79 chars."""
        task = "a" * 20  # Max allowed task length
        line = build_timer_line("10:00", task, is_overtime=False)
        assert len(line) <= 79

    def test_paused_mode(self):
        """Should build paused line."""
        line = build_timer_line("05:30", "my task", is_paused=True)
        assert "PAUSED:" in line
        assert "05:30" in line
        assert "[my task]" in line
        assert "p=resume" in line

    def test_paused_mode_no_plus_prefix(self):
        """Paused line should not have + prefix."""
        line = build_timer_line("05:30", "my task", is_paused=True)
        assert "+05:30" not in line

    def test_paused_line_under_79_chars(self):
        """Paused line should be under 79 characters."""
        task = "a" * 20
        line = build_timer_line("10:00", task, is_paused=True)
        assert len(line) <= 79

    def test_overtime_paused_mode(self):
        """Should build overtime paused line."""
        line = build_timer_line("05:30", "my task", is_overtime=True, is_paused=True)
        assert "PAUSED:" in line
        assert "+05:30" in line
        assert "[my task]" in line
        assert "p=resume" in line
        assert "c=done" in line
        assert "e=stop" in line

    def test_overtime_paused_line_under_79_chars(self):
        """Overtime paused line should be under 79 characters."""
        task = "a" * 20
        line = build_timer_line("99:59", task, is_overtime=True, is_paused=True)
        assert len(line) <= 79


class TestGetTimerMode:
    """Tests for get_timer_mode function."""

    def test_focus_mode(self):
        """Should return focus when not overtime and not paused."""
        assert get_timer_mode(is_overtime=False, is_paused=False) == "focus"

    def test_paused_mode(self):
        """Should return paused when paused during focus."""
        assert get_timer_mode(is_overtime=False, is_paused=True) == "paused"

    def test_overtime_mode(self):
        """Should return overtime when in overtime and not paused."""
        assert get_timer_mode(is_overtime=True, is_paused=False) == "overtime"

    def test_overtime_paused_mode(self):
        """Should return overtime_paused when paused during overtime."""
        assert get_timer_mode(is_overtime=True, is_paused=True) == "overtime_paused"
