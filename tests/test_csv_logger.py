"""Tests for CSV logging functionality."""

import csv
import os
import pytest
from pathlib import Path
from unittest.mock import Mock, MagicMock
from datetime import datetime

from pom10.csv_logger import CSVLogger


@pytest.fixture
def temp_csv_path(tmp_path):
    """Provide a temporary CSV path for testing."""
    return str(tmp_path / "test_log.csv")


@pytest.fixture
def mock_timer():
    """Create a mock timer with all required attributes."""
    timer = Mock()
    timer.session_id = "550e8400-e29b-41d4-a716-446655440000"
    timer.started_at = datetime(2024, 1, 15, 10, 0, 0)
    timer.ended_at = datetime(2024, 1, 15, 10, 15, 0)
    timer.task_name = "test task"
    timer.duration_minutes = 10
    timer.elapsed_seconds = 900
    timer.pomodoro_seconds = 600
    timer.overtime_seconds = 300
    timer.status = "completed"
    timer.interrupt_reason = ""
    return timer


class TestCSVLogger:
    """Tests for CSVLogger class."""

    def test_creates_file_with_header_if_not_exists(self, temp_csv_path, mock_timer):
        """Should create file with header if it doesn't exist."""
        assert not os.path.exists(temp_csv_path)

        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        assert os.path.exists(temp_csv_path)
        with open(temp_csv_path) as f:
            reader = csv.reader(f)
            header = next(reader)
            assert "session_id" in header
            assert "started_at" in header
            assert "ended_at" in header
            assert "task_name" in header
            assert "planned_minutes" in header
            assert "elapsed_seconds" in header
            assert "pomodoro_seconds" in header
            assert "overtime_seconds" in header
            assert "status" in header
            assert "interrupt_reason" in header

    def test_appends_row_to_existing_file(self, temp_csv_path, mock_timer):
        """Should append row to existing file."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.reader(f)
            rows = list(reader)
            # Header + 2 data rows
            assert len(rows) == 3

    def test_logs_session_id(self, temp_csv_path, mock_timer):
        """Should log session_id correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["session_id"] == "550e8400-e29b-41d4-a716-446655440000"

    def test_logs_timestamps_iso8601(self, temp_csv_path, mock_timer):
        """Should log timestamps in ISO 8601 format."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            # Should be parseable as ISO 8601
            started = datetime.fromisoformat(row["started_at"])
            ended = datetime.fromisoformat(row["ended_at"])
            assert started is not None
            assert ended is not None

    def test_logs_task_name(self, temp_csv_path, mock_timer):
        """Should log task_name correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["task_name"] == "test task"

    def test_logs_empty_task_name(self, temp_csv_path, mock_timer):
        """Should handle empty task name."""
        mock_timer.task_name = ""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["task_name"] == ""

    def test_logs_planned_minutes(self, temp_csv_path, mock_timer):
        """Should log planned_minutes correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["planned_minutes"] == "10"

    def test_logs_elapsed_seconds(self, temp_csv_path, mock_timer):
        """Should log elapsed_seconds correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["elapsed_seconds"] == "900"

    def test_logs_pomodoro_seconds(self, temp_csv_path, mock_timer):
        """Should log pomodoro_seconds correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["pomodoro_seconds"] == "600"

    def test_logs_overtime_seconds(self, temp_csv_path, mock_timer):
        """Should log overtime_seconds correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["overtime_seconds"] == "300"

    def test_logs_status_completed(self, temp_csv_path, mock_timer):
        """Should log status=completed correctly."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["status"] == "completed"

    def test_logs_status_interrupted(self, temp_csv_path, mock_timer):
        """Should log status=interrupted correctly."""
        mock_timer.status = "interrupted"
        mock_timer.interrupt_reason = "meeting"
        mock_timer.overtime_seconds = 0

        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["status"] == "interrupted"

    def test_logs_interrupt_reason(self, temp_csv_path, mock_timer):
        """Should log interrupt_reason correctly."""
        mock_timer.status = "interrupted"
        mock_timer.interrupt_reason = "urgent meeting"

        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["interrupt_reason"] == "urgent meeting"

    def test_logs_empty_interrupt_reason_for_completed(self, temp_csv_path, mock_timer):
        """Should have empty interrupt_reason for completed sessions."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            reader = csv.DictReader(f)
            row = next(reader)
            assert row["interrupt_reason"] == ""

    def test_creates_parent_directories(self, tmp_path, mock_timer):
        """Should create parent directories if they don't exist."""
        deep_path = str(tmp_path / "nested" / "dirs" / "log.csv")

        logger = CSVLogger(deep_path)
        logger.log_session(mock_timer)

        assert os.path.exists(deep_path)

    def test_does_not_duplicate_header(self, temp_csv_path, mock_timer):
        """Should not duplicate header when appending to existing file."""
        logger = CSVLogger(temp_csv_path)
        logger.log_session(mock_timer)
        logger.log_session(mock_timer)
        logger.log_session(mock_timer)

        with open(temp_csv_path) as f:
            content = f.read()
            # Header should appear only once
            assert content.count("session_id") == 1
