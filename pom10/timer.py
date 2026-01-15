"""Timer state machine for pom10."""

import uuid
from datetime import datetime
from enum import Enum, auto


class TimerState(Enum):
    """States for the pomodoro timer."""

    IDLE = auto()
    POMODORO_RUNNING = auto()
    OVERTIME_RUNNING = auto()
    GRACEFUL_END_EARLY = auto()  # Interrupted with reason
    GRACEFUL_COMPLETE_EARLY = auto()  # Completed early (no reason needed)
    GRACEFUL_END_DONE = auto()
    UNGRACEFUL_END = auto()


class PomodoroTimer:
    """Pomodoro timer with state machine."""

    def __init__(self, duration_minutes: float, task_name: str = ""):
        """Initialize timer.

        Args:
            duration_minutes: Duration of pomodoro in minutes.
            task_name: Optional task name.
        """
        self._session_id = str(uuid.uuid4())
        self._duration_minutes = duration_minutes
        self._duration_seconds = int(duration_minutes * 60)
        self._task_name = task_name
        self._state = TimerState.IDLE
        self._started_at: datetime | None = None
        self._ended_at: datetime | None = None
        self._elapsed_seconds: int = 0
        self._overtime_seconds: int = 0
        self._interrupt_reason: str = ""
        self._pomodoro_completed: bool = False

    @property
    def session_id(self) -> str:
        """Get session UUID."""
        return self._session_id

    @property
    def state(self) -> TimerState:
        """Get current timer state."""
        return self._state

    @property
    def duration_seconds(self) -> int:
        """Get duration in seconds."""
        return self._duration_seconds

    @property
    def duration_minutes(self) -> float:
        """Get duration in minutes."""
        return self._duration_minutes

    @property
    def task_name(self) -> str:
        """Get task name."""
        return self._task_name

    @property
    def started_at(self) -> datetime | None:
        """Get start timestamp."""
        return self._started_at

    @property
    def ended_at(self) -> datetime | None:
        """Get end timestamp."""
        return self._ended_at

    @property
    def elapsed_seconds(self) -> int:
        """Get total elapsed seconds (pomodoro + overtime)."""
        return self._elapsed_seconds + self._overtime_seconds

    @property
    def remaining_seconds(self) -> int:
        """Get remaining seconds in pomodoro phase."""
        return max(0, self._duration_seconds - self._elapsed_seconds)

    @property
    def overtime_seconds(self) -> int:
        """Get overtime seconds."""
        return self._overtime_seconds

    @property
    def interrupt_reason(self) -> str:
        """Get interrupt reason."""
        return self._interrupt_reason

    @property
    def status(self) -> str:
        """Get session status: 'completed' or 'interrupted'."""
        if self._state == TimerState.GRACEFUL_END_EARLY:
            return "interrupted"
        return "completed"

    @property
    def should_log(self) -> bool:
        """Check if this session should be logged to CSV."""
        return self._state in (
            TimerState.GRACEFUL_END_EARLY,
            TimerState.GRACEFUL_COMPLETE_EARLY,
            TimerState.GRACEFUL_END_DONE,
        )

    @property
    def pomodoro_seconds(self) -> int:
        """Get pomodoro seconds for logging.

        If interrupted or completed early: equals elapsed seconds.
        If completed normally: capped at planned duration.
        """
        if self._state in (TimerState.GRACEFUL_END_EARLY, TimerState.GRACEFUL_COMPLETE_EARLY):
            return self._elapsed_seconds
        return self._duration_seconds

    def start(self) -> None:
        """Start the timer."""
        if self._state != TimerState.IDLE:
            raise RuntimeError("Timer can only be started from IDLE state")
        self._started_at = datetime.now()
        self._state = TimerState.POMODORO_RUNNING

    def tick(self, elapsed_seconds: int) -> None:
        """Update elapsed time.

        Args:
            elapsed_seconds: Total elapsed seconds since start.
        """
        self._elapsed_seconds = elapsed_seconds

    def tick_overtime(self, overtime_seconds: int) -> None:
        """Update overtime time.

        Args:
            overtime_seconds: Total overtime seconds since completion.
        """
        self._overtime_seconds = overtime_seconds

    def complete_pomodoro(self) -> None:
        """Transition from POMODORO_RUNNING to OVERTIME_RUNNING."""
        if self._state != TimerState.POMODORO_RUNNING:
            raise RuntimeError("Can only complete pomodoro from POMODORO_RUNNING state")
        self._pomodoro_completed = True
        self._state = TimerState.OVERTIME_RUNNING

    def interrupt(self, reason: str) -> None:
        """Interrupt the pomodoro with a reason.

        Args:
            reason: Non-empty reason for interruption.

        Raises:
            ValueError: If reason is empty.
        """
        if not reason.strip():
            raise ValueError("Interrupt reason cannot be empty")
        if self._state != TimerState.POMODORO_RUNNING:
            raise RuntimeError("Can only interrupt from POMODORO_RUNNING state")
        self._interrupt_reason = reason
        self._ended_at = datetime.now()
        self._state = TimerState.GRACEFUL_END_EARLY

    def complete_early(self) -> None:
        """Complete the pomodoro early (no reason needed, status=completed)."""
        if self._state != TimerState.POMODORO_RUNNING:
            raise RuntimeError("Can only complete early from POMODORO_RUNNING state")
        self._ended_at = datetime.now()
        self._state = TimerState.GRACEFUL_COMPLETE_EARLY

    def interrupt_overtime(self, reason: str) -> None:
        """Interrupt from overtime with a reason.

        Args:
            reason: Non-empty reason for interruption.

        Raises:
            ValueError: If reason is empty.
        """
        if not reason.strip():
            raise ValueError("Interrupt reason cannot be empty")
        if self._state != TimerState.OVERTIME_RUNNING:
            raise RuntimeError("Can only interrupt overtime from OVERTIME_RUNNING state")
        self._interrupt_reason = reason
        self._ended_at = datetime.now()
        self._state = TimerState.GRACEFUL_END_EARLY

    def end_gracefully(self) -> None:
        """End the session gracefully."""
        self._ended_at = datetime.now()
        if self._state == TimerState.OVERTIME_RUNNING:
            self._state = TimerState.GRACEFUL_END_DONE
        elif self._state == TimerState.POMODORO_RUNNING:
            # This shouldn't happen without interrupt reason, but handle it
            self._state = TimerState.GRACEFUL_END_DONE

    def cancel(self) -> None:
        """Cancel the session (ungraceful exit, no logging)."""
        self._state = TimerState.UNGRACEFUL_END
