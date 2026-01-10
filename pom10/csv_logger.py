"""CSV logging for pom10 sessions."""

import csv
import os
from pathlib import Path
from typing import Protocol


class TimerProtocol(Protocol):
    """Protocol for timer objects that can be logged."""

    session_id: str
    started_at: object  # datetime
    ended_at: object  # datetime
    task_name: str
    duration_minutes: float
    elapsed_seconds: int
    pomodoro_seconds: int
    overtime_seconds: int
    status: str
    interrupt_reason: str


CSV_COLUMNS = [
    "session_id",
    "started_at",
    "ended_at",
    "task_name",
    "planned_minutes",
    "elapsed_seconds",
    "pomodoro_seconds",
    "overtime_seconds",
    "status",
    "interrupt_reason",
]


class CSVLogger:
    """Logger for writing pomodoro sessions to CSV."""

    def __init__(self, csv_path: str):
        """Initialize the CSV logger.

        Args:
            csv_path: Path to the CSV file.
        """
        self._csv_path = csv_path

    def _ensure_file_exists(self) -> bool:
        """Ensure the CSV file and parent directories exist.

        Returns:
            True if the file was newly created, False if it existed.
        """
        path = Path(self._csv_path)

        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)

        # Check if file exists
        if not path.exists():
            return True
        return False

    def log_session(self, timer: TimerProtocol) -> None:
        """Log a timer session to the CSV file.

        Args:
            timer: Timer object with session data.
        """
        is_new_file = self._ensure_file_exists()

        with open(self._csv_path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)

            if is_new_file:
                writer.writeheader()

            row = {
                "session_id": timer.session_id,
                "started_at": timer.started_at.isoformat() if timer.started_at else "",
                "ended_at": timer.ended_at.isoformat() if timer.ended_at else "",
                "task_name": timer.task_name,
                "planned_minutes": timer.duration_minutes,
                "elapsed_seconds": timer.elapsed_seconds,
                "pomodoro_seconds": timer.pomodoro_seconds,
                "overtime_seconds": timer.overtime_seconds,
                "status": timer.status,
                "interrupt_reason": timer.interrupt_reason,
            }
            writer.writerow(row)
