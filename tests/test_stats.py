"""Tests for CSV stats and reporting."""

import csv
import pytest
from datetime import datetime, timedelta
from pathlib import Path

from pom10.stats import (
    load_sessions,
    filter_sessions,
    format_duration,
    calculate_stats,
    format_report,
    TimeFilter,
)


@pytest.fixture
def temp_csv(tmp_path):
    """Create a temporary CSV file with test data."""
    csv_path = tmp_path / "test_log.csv"

    now = datetime.now()
    today = now.replace(hour=10, minute=0, second=0, microsecond=0)
    yesterday = today - timedelta(days=1)
    three_days_ago = today - timedelta(days=3)
    ten_days_ago = today - timedelta(days=10)

    rows = [
        {
            "session_id": "id1",
            "started_at": today.isoformat(),
            "ended_at": (today + timedelta(minutes=10)).isoformat(),
            "task_name": "morning focus",
            "planned_minutes": "10",
            "elapsed_seconds": "900",
            "pomodoro_seconds": "600",
            "overtime_seconds": "300",
            "status": "completed",
            "interrupt_reason": "",
        },
        {
            "session_id": "id2",
            "started_at": today.replace(hour=14).isoformat(),
            "ended_at": (today.replace(hour=14) + timedelta(minutes=5)).isoformat(),
            "task_name": "afternoon task",
            "planned_minutes": "10",
            "elapsed_seconds": "300",
            "pomodoro_seconds": "300",
            "overtime_seconds": "0",
            "status": "interrupted",
            "interrupt_reason": "phone call",
        },
        {
            "session_id": "id3",
            "started_at": yesterday.isoformat(),
            "ended_at": (yesterday + timedelta(minutes=25)).isoformat(),
            "task_name": "deep work",
            "planned_minutes": "25",
            "elapsed_seconds": "1500",
            "pomodoro_seconds": "1500",
            "overtime_seconds": "0",
            "status": "completed",
            "interrupt_reason": "",
        },
        {
            "session_id": "id4",
            "started_at": three_days_ago.isoformat(),
            "ended_at": (three_days_ago + timedelta(minutes=10)).isoformat(),
            "task_name": "planning",
            "planned_minutes": "10",
            "elapsed_seconds": "600",
            "pomodoro_seconds": "600",
            "overtime_seconds": "0",
            "status": "completed",
            "interrupt_reason": "",
        },
        {
            "session_id": "id5",
            "started_at": ten_days_ago.isoformat(),
            "ended_at": (ten_days_ago + timedelta(minutes=10)).isoformat(),
            "task_name": "old task",
            "planned_minutes": "10",
            "elapsed_seconds": "600",
            "pomodoro_seconds": "600",
            "overtime_seconds": "0",
            "status": "completed",
            "interrupt_reason": "",
        },
    ]

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    return csv_path


class TestLoadSessions:
    """Tests for load_sessions function."""

    def test_loads_all_sessions(self, temp_csv):
        """Should load all sessions from CSV."""
        sessions = load_sessions(str(temp_csv))
        assert len(sessions) == 5

    def test_returns_empty_list_for_missing_file(self, tmp_path):
        """Should return empty list if file doesn't exist."""
        sessions = load_sessions(str(tmp_path / "nonexistent.csv"))
        assert sessions == []

    def test_parses_timestamps(self, temp_csv):
        """Should parse timestamps as datetime objects."""
        sessions = load_sessions(str(temp_csv))
        assert isinstance(sessions[0]["started_at"], datetime)
        assert isinstance(sessions[0]["ended_at"], datetime)


class TestFilterSessions:
    """Tests for filter_sessions function."""

    def test_filter_today(self, temp_csv):
        """Should filter sessions from today."""
        sessions = load_sessions(str(temp_csv))
        filtered = filter_sessions(sessions, TimeFilter.TODAY)
        assert len(filtered) == 2

    def test_filter_yesterday(self, temp_csv):
        """Should filter sessions from yesterday."""
        sessions = load_sessions(str(temp_csv))
        filtered = filter_sessions(sessions, TimeFilter.YESTERDAY)
        assert len(filtered) == 1
        assert filtered[0]["task_name"] == "deep work"

    def test_filter_last_7_days(self, temp_csv):
        """Should filter sessions from last 7 days."""
        sessions = load_sessions(str(temp_csv))
        filtered = filter_sessions(sessions, TimeFilter.LAST_7_DAYS)
        assert len(filtered) == 4  # excludes 10-day-old session

    def test_filter_all_time(self, temp_csv):
        """Should return all sessions for all-time filter."""
        sessions = load_sessions(str(temp_csv))
        filtered = filter_sessions(sessions, TimeFilter.ALL_TIME)
        assert len(filtered) == 5


class TestFormatDuration:
    """Tests for format_duration function."""

    def test_formats_seconds(self):
        """Should format seconds as MM:SS."""
        assert format_duration(90) == "1m 30s"

    def test_formats_hours(self):
        """Should format hours correctly."""
        assert format_duration(3661) == "1h 1m"

    def test_formats_zero(self):
        """Should format zero as 0s."""
        assert format_duration(0) == "0s"

    def test_formats_minutes_only(self):
        """Should format minutes without seconds when even."""
        assert format_duration(600) == "10m 0s"


class TestCalculateStats:
    """Tests for calculate_stats function."""

    def test_calculates_total_sessions(self, temp_csv):
        """Should count total sessions."""
        sessions = load_sessions(str(temp_csv))
        stats = calculate_stats(sessions)
        assert stats["total_sessions"] == 5

    def test_calculates_completed_sessions(self, temp_csv):
        """Should count completed sessions."""
        sessions = load_sessions(str(temp_csv))
        stats = calculate_stats(sessions)
        assert stats["completed"] == 4

    def test_calculates_interrupted_sessions(self, temp_csv):
        """Should count interrupted sessions."""
        sessions = load_sessions(str(temp_csv))
        stats = calculate_stats(sessions)
        assert stats["interrupted"] == 1

    def test_calculates_total_focus_time(self, temp_csv):
        """Should sum total pomodoro seconds."""
        sessions = load_sessions(str(temp_csv))
        stats = calculate_stats(sessions)
        # 600 + 300 + 1500 + 600 + 600 = 3600
        assert stats["total_focus_seconds"] == 3600

    def test_calculates_total_overtime(self, temp_csv):
        """Should sum total overtime seconds."""
        sessions = load_sessions(str(temp_csv))
        stats = calculate_stats(sessions)
        assert stats["total_overtime_seconds"] == 300

    def test_handles_empty_sessions(self):
        """Should handle empty session list."""
        stats = calculate_stats([])
        assert stats["total_sessions"] == 0
        assert stats["total_focus_seconds"] == 0


class TestFormatReport:
    """Tests for format_report function."""

    def test_includes_header(self, temp_csv):
        """Should include a header in the report."""
        sessions = load_sessions(str(temp_csv))
        report = format_report(sessions, TimeFilter.ALL_TIME)
        assert "Sessions" in report or "SESSIONS" in report.upper()

    def test_includes_task_names(self, temp_csv):
        """Should include task names in the report."""
        sessions = load_sessions(str(temp_csv))
        report = format_report(sessions, TimeFilter.ALL_TIME)
        assert "morning focus" in report
        assert "deep work" in report

    def test_includes_interrupt_reason(self, temp_csv):
        """Should include interrupt reasons."""
        sessions = load_sessions(str(temp_csv))
        report = format_report(sessions, TimeFilter.ALL_TIME)
        assert "phone call" in report

    def test_includes_stats(self, temp_csv):
        """Should include aggregate stats."""
        sessions = load_sessions(str(temp_csv))
        report = format_report(sessions, TimeFilter.ALL_TIME)
        assert "Summary" in report
        assert "Sessions:" in report
        assert "Focus time:" in report

    def test_handles_empty_sessions(self):
        """Should handle empty session list gracefully."""
        report = format_report([], TimeFilter.TODAY)
        assert "No sessions" in report or "0" in report
