"""Tests for timer state machine."""

import pytest
from unittest.mock import Mock, patch
from pom10.timer import TimerState, PomodoroTimer


class TestTimerState:
    """Tests for timer state enum."""

    def test_all_states_exist(self):
        """All required states should exist."""
        assert TimerState.IDLE is not None
        assert TimerState.POMODORO_RUNNING is not None
        assert TimerState.OVERTIME_RUNNING is not None
        assert TimerState.GRACEFUL_END_EARLY is not None
        assert TimerState.GRACEFUL_COMPLETE_EARLY is not None
        assert TimerState.GRACEFUL_END_DONE is not None
        assert TimerState.UNGRACEFUL_END is not None


class TestPomodoroTimer:
    """Tests for PomodoroTimer class."""

    def test_initial_state_is_idle(self):
        """Timer should start in IDLE state."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.state == TimerState.IDLE

    def test_start_transitions_to_running(self):
        """Starting timer should transition to POMODORO_RUNNING."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        assert timer.state == TimerState.POMODORO_RUNNING

    def test_duration_in_seconds(self):
        """Duration should be stored in seconds."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.duration_seconds == 600

    def test_duration_float_minutes(self):
        """Should handle float minutes correctly."""
        timer = PomodoroTimer(duration_minutes=1.5)
        assert timer.duration_seconds == 90

    def test_elapsed_seconds_starts_at_zero(self):
        """Elapsed time should start at zero."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.elapsed_seconds == 0

    def test_remaining_seconds_before_start(self):
        """Remaining seconds should equal duration before start."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.remaining_seconds == 600

    def test_task_name_stored(self):
        """Task name should be stored."""
        timer = PomodoroTimer(duration_minutes=10, task_name="test task")
        assert timer.task_name == "test task"

    def test_task_name_default_empty(self):
        """Task name should default to empty string."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.task_name == ""

    def test_started_at_set_on_start(self):
        """started_at timestamp should be set when timer starts."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.started_at is None
        timer.start()
        assert timer.started_at is not None

    def test_interrupt_from_running(self):
        """Should allow interrupt from POMODORO_RUNNING state."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.interrupt("meeting")
        assert timer.state == TimerState.GRACEFUL_END_EARLY
        assert timer.interrupt_reason == "meeting"

    def test_interrupt_requires_reason(self):
        """Interrupt should require a non-empty reason."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        with pytest.raises(ValueError, match="reason"):
            timer.interrupt("")

    def test_complete_transitions_to_overtime(self):
        """Completing pomodoro should transition to OVERTIME_RUNNING."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_pomodoro()
        assert timer.state == TimerState.OVERTIME_RUNNING

    def test_overtime_seconds_starts_at_zero(self):
        """Overtime seconds should start at zero."""
        timer = PomodoroTimer(duration_minutes=10)
        assert timer.overtime_seconds == 0

    def test_end_overtime_gracefully(self):
        """Ending overtime should transition to GRACEFUL_END_DONE."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_pomodoro()
        timer.end_gracefully()
        assert timer.state == TimerState.GRACEFUL_END_DONE

    def test_ended_at_set_on_graceful_end(self):
        """ended_at timestamp should be set on graceful end."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.end_gracefully()
        assert timer.ended_at is not None

    def test_ungraceful_end(self):
        """Canceling should transition to UNGRACEFUL_END."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.cancel()
        assert timer.state == TimerState.UNGRACEFUL_END

    def test_status_interrupted_on_early_end(self):
        """Status should be 'interrupted' when ended early."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.interrupt("meeting")
        assert timer.status == "interrupted"

    def test_status_completed_on_overtime_end(self):
        """Status should be 'completed' when ended after completion."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_pomodoro()
        timer.end_gracefully()
        assert timer.status == "completed"

    def test_should_log_true_for_graceful_early_end(self):
        """should_log should be True for graceful early end."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.interrupt("meeting")
        assert timer.should_log is True

    def test_should_log_true_for_graceful_complete(self):
        """should_log should be True for graceful completion."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_pomodoro()
        timer.end_gracefully()
        assert timer.should_log is True

    def test_should_log_false_for_ungraceful_end(self):
        """should_log should be False for ungraceful end (Ctrl+C)."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.cancel()
        assert timer.should_log is False

    def test_session_id_is_uuid(self):
        """Session ID should be a valid UUID."""
        import uuid
        timer = PomodoroTimer(duration_minutes=10)
        # Should not raise
        uuid.UUID(timer.session_id)

    def test_pomodoro_seconds_capped_at_duration_when_completed(self):
        """pomodoro_seconds should be capped at planned duration when completed."""
        timer = PomodoroTimer(duration_minutes=1)  # 60 seconds
        timer.start()
        timer.complete_pomodoro()
        timer.end_gracefully()
        assert timer.pomodoro_seconds == 60

    def test_pomodoro_seconds_equals_elapsed_when_interrupted(self):
        """pomodoro_seconds should equal elapsed when interrupted."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer._elapsed_seconds = 120  # Simulate 2 minutes elapsed
        timer.interrupt("meeting")
        assert timer.pomodoro_seconds == 120

    def test_complete_early_transitions_to_complete_early_state(self):
        """Completing early should transition to GRACEFUL_COMPLETE_EARLY."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_early()
        assert timer.state == TimerState.GRACEFUL_COMPLETE_EARLY

    def test_complete_early_status_is_completed(self):
        """Status should be 'completed' when completed early."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_early()
        assert timer.status == "completed"

    def test_complete_early_should_log(self):
        """should_log should be True for early completion."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_early()
        assert timer.should_log is True

    def test_complete_early_sets_ended_at(self):
        """ended_at should be set on early completion."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_early()
        assert timer.ended_at is not None

    def test_complete_early_pomodoro_seconds_equals_elapsed(self):
        """pomodoro_seconds should equal elapsed when completed early."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer._elapsed_seconds = 300  # Simulate 5 minutes elapsed
        timer.complete_early()
        assert timer.pomodoro_seconds == 300

    def test_complete_early_no_interrupt_reason(self):
        """interrupt_reason should be empty for early completion."""
        timer = PomodoroTimer(duration_minutes=10)
        timer.start()
        timer.complete_early()
        assert timer.interrupt_reason == ""
