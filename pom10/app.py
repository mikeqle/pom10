"""Main application logic for pom10."""

import argparse
import select
import signal
import sys
import termios
import time
import tty
from typing import Callable

from pom10.csv_logger import CSVLogger
from pom10.sound import play_sound, play_simple_notification, play_system_sound, print_alert
from pom10.timer import PomodoroTimer, TimerState


# Exit codes
EXIT_SUCCESS = 0
EXIT_INVALID_ARGS = 2
EXIT_SIGINT = 130

# Sound paths
FOCUS_SOUND = "/System/Library/Sounds/Hero.aiff"
PAUSE_SOUND = "/System/Library/Sounds/Sosumi.aiff"
FOCUS_REMINDER_INTERVAL = 120  # 2 minutes in seconds
PAUSE_REMINDER_INTERVAL = 120  # 2 minutes in seconds


class KeyboardHandler:
    """Handle raw keyboard input."""

    def __init__(self):
        self._old_settings = None

    def __enter__(self):
        """Set terminal to raw mode."""
        if sys.stdin.isatty():
            self._old_settings = termios.tcgetattr(sys.stdin)
            tty.setcbreak(sys.stdin.fileno())
        return self

    def __exit__(self, *args):
        """Restore terminal settings."""
        if self._old_settings is not None:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self._old_settings)

    def get_key(self, timeout: float = 0.1) -> str | None:
        """Get a key press without blocking.

        Args:
            timeout: Time to wait for input in seconds.

        Returns:
            The key pressed, or None if no key was pressed.
        """
        if not sys.stdin.isatty():
            return None

        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        if rlist:
            return sys.stdin.read(1)
        return None


def format_time(seconds: int) -> str:
    """Format seconds as MM:SS.

    Args:
        seconds: Number of seconds.

    Returns:
        Formatted time string.
    """
    minutes = abs(seconds) // 60
    secs = abs(seconds) % 60
    return f"{minutes:02d}:{secs:02d}"


def clear_line() -> None:
    """Clear the current line."""
    # Use carriage return and spaces to overwrite, avoiding ANSI codes
    sys.stdout.write("\r" + " " * 80 + "\r")
    sys.stdout.flush()


def truncate_task_name(task_name: str, max_len: int = 20) -> str:
    """Truncate task name to fit display width.

    Args:
        task_name: The task name to truncate.
        max_len: Maximum length (default 20).

    Returns:
        Truncated task name with '...' if needed.
    """
    if not task_name:
        return ""
    if len(task_name) <= max_len:
        return task_name
    return task_name[:max_len - 3] + "..."


# Timer display modes: (status, prefix, suffix)
TIMER_MODES = {
    "paused": ("PAUSED", "", "(p=resume c=done e=stop)"),
    "overtime": ("OVERTIME", "+", "(p=pause c=done e=stop)"),
    "overtime_paused": ("PAUSED", "+", "(p=resume c=done e=stop)"),
    "focus": ("FOCUS", "", "(p=pause c=done e=stop)"),
}


def get_timer_mode(is_overtime: bool, is_paused: bool) -> str:
    """Determine the timer display mode.

    Args:
        is_overtime: Whether in overtime mode.
        is_paused: Whether the timer is paused.

    Returns:
        Mode key: 'paused', 'overtime_paused', 'overtime', or 'focus'.
    """
    if is_paused:
        return "overtime_paused" if is_overtime else "paused"
    if is_overtime:
        return "overtime"
    return "focus"


def build_timer_line(
    time_str: str,
    task_name: str,
    is_overtime: bool = False,
    is_paused: bool = False,
) -> str:
    """Build the timer display line.

    Args:
        time_str: Formatted time string (MM:SS).
        task_name: Task name (will be truncated if too long).
        is_overtime: Whether in overtime mode.
        is_paused: Whether the timer is paused.

    Returns:
        Display line (guaranteed <= 79 chars).
    """
    mode = get_timer_mode(is_overtime, is_paused)
    status, prefix, suffix = TIMER_MODES[mode]

    truncated_name = truncate_task_name(task_name)
    task_info = f" [{truncated_name}]" if truncated_name else ""

    return f"{status}: {prefix}{time_str}{task_info} {suffix}"


def display_timer(
    timer: PomodoroTimer,
    is_overtime: bool = False,
    is_paused: bool = False,
) -> None:
    """Display the timer on the current line.

    Args:
        timer: The timer to display.
        is_overtime: Whether we're in overtime mode.
        is_paused: Whether the timer is paused.
    """
    if is_overtime:
        time_str = format_time(timer.overtime_seconds)
    else:
        time_str = format_time(timer.remaining_seconds)

    line = build_timer_line(time_str, timer.task_name, is_overtime, is_paused)

    # Pad to 79 chars to overwrite previous content, stay under typical terminal width
    sys.stdout.write(f"\r{line:<79}")
    sys.stdout.flush()


def prompt_interrupt_reason() -> str:
    """Prompt the user for an interrupt reason.

    Returns:
        The non-empty reason entered by the user.
    """
    print()  # New line
    while True:
        reason = input("Reason for interruption: ").strip()
        if reason:
            return reason
        print("Please enter a reason (cannot be empty).")


def run_pomodoro_phase(
    timer: PomodoroTimer,
    keyboard: KeyboardHandler,
    no_sound: bool = False,
    no_reminder: bool = False,
) -> bool:
    """Run the pomodoro countdown phase.

    Args:
        timer: The timer object.
        keyboard: Keyboard handler for input.
        no_sound: Whether to disable sound playback.
        no_reminder: Whether to disable periodic reminder sounds.

    Returns:
        True if timer reached zero (go to overtime), False otherwise.
    """
    start_time = time.monotonic()
    is_paused = False
    total_paused_time = 0.0
    pause_start_time = 0.0
    next_pause_reminder_at = 0.0  # When to play next pause reminder
    next_focus_reminder_at = 0.0  # When to play next focus reminder

    # Play focus sound at start
    play_system_sound(FOCUS_SOUND, disabled=no_sound)
    # Schedule first focus reminder
    next_focus_reminder_at = time.monotonic() + FOCUS_REMINDER_INTERVAL

    while timer.remaining_seconds > 0:
        current_time = time.monotonic()

        if is_paused:
            # While paused, don't update elapsed time
            display_timer(timer, is_overtime=False, is_paused=True)

            # Play reminder sound every 2 minutes while paused
            if not no_reminder and current_time >= next_pause_reminder_at:
                play_system_sound(PAUSE_SOUND, disabled=no_sound)
                next_pause_reminder_at = current_time + PAUSE_REMINDER_INTERVAL
        else:
            # Calculate elapsed excluding paused time
            elapsed = int(current_time - start_time - total_paused_time)
            timer.tick(elapsed)
            display_timer(timer, is_overtime=False, is_paused=False)

            # Play focus reminder sound every 2 minutes while focused
            if not no_reminder and current_time >= next_focus_reminder_at:
                play_system_sound(FOCUS_SOUND, disabled=no_sound)
                next_focus_reminder_at = current_time + FOCUS_REMINDER_INTERVAL

        key = keyboard.get_key(timeout=0.1)
        if key == "p":
            if is_paused:
                # Resume - add paused duration to total
                total_paused_time += current_time - pause_start_time
                is_paused = False
                # Play focus sound when resuming
                play_system_sound(FOCUS_SOUND, disabled=no_sound)
                # Schedule next focus reminder
                next_focus_reminder_at = current_time + FOCUS_REMINDER_INTERVAL
            else:
                # Pause - record when we paused
                pause_start_time = current_time
                is_paused = True
                # Schedule first pause reminder for 2 minutes from now
                next_pause_reminder_at = current_time + PAUSE_REMINDER_INTERVAL
        elif key == "c":
            # Complete early - no reason needed
            timer.complete_early()
            clear_line()
            if not play_sound(disabled=no_sound):
                print_alert()
            return False
        elif key == "e":
            # Restore terminal for input
            keyboard.__exit__()
            reason = prompt_interrupt_reason()
            timer.interrupt(reason)
            return False

        # Sleep to target ~1Hz updates
        time.sleep(0.1)

    return True


OVERTIME_REMINDER_INTERVAL = 15 * 60  # 15 minutes in seconds


def run_overtime_phase(
    timer: PomodoroTimer,
    keyboard: KeyboardHandler,
    no_sound: bool = False,
) -> None:
    """Run the overtime counting phase.

    Args:
        timer: The timer object.
        keyboard: Keyboard handler for input.
        no_sound: Whether to disable sound reminders.
    """
    timer.complete_pomodoro()
    start_time = time.monotonic()
    last_reminder_at = 0  # Track when we last played reminder sound
    is_paused = False
    total_paused_time = 0.0
    pause_start_time = 0.0

    while True:
        current_time = time.monotonic()

        if is_paused:
            # While paused, don't update overtime
            display_timer(timer, is_overtime=True, is_paused=True)
        else:
            overtime = int(current_time - start_time - total_paused_time)
            timer.tick_overtime(overtime)
            display_timer(timer, is_overtime=True, is_paused=False)

            # Play reminder sound every 15 minutes (only when not paused)
            if overtime > 0 and overtime // OVERTIME_REMINDER_INTERVAL > last_reminder_at // OVERTIME_REMINDER_INTERVAL:
                last_reminder_at = overtime
                play_sound(disabled=no_sound)

        key = keyboard.get_key(timeout=0.1)
        if key == "p":
            if is_paused:
                # Resume - add paused duration to total
                total_paused_time += current_time - pause_start_time
                is_paused = False
            else:
                # Pause - record when we paused
                pause_start_time = current_time
                is_paused = True
        elif key == "c":
            # Complete - end gracefully
            timer.end_gracefully()
            clear_line()
            if not play_sound(disabled=no_sound):
                print_alert()
            return
        elif key == "e":
            # Interrupt - restore terminal for input
            keyboard.__exit__()
            reason = prompt_interrupt_reason()
            timer.interrupt_overtime(reason)
            return

        time.sleep(0.1)


def run_rest_timer(duration_minutes: float, no_sound: bool = False) -> int:
    """Run a simple rest timer.

    Args:
        duration_minutes: Duration of rest timer in minutes.
        no_sound: Whether to disable sound playback.

    Returns:
        Exit code.
    """
    duration_seconds = int(duration_minutes * 60)
    ungraceful_exit = False

    def handle_sigint(signum, frame):
        """Handle Ctrl+C."""
        nonlocal ungraceful_exit
        ungraceful_exit = True
        print()  # New line after ^C
        sys.exit(EXIT_SIGINT)

    # Set up signal handler
    old_handler = signal.signal(signal.SIGINT, handle_sigint)

    try:
        print(f"Rest timer: {duration_minutes} minute break started")
        print()

        start_time = time.monotonic()

        while True:
            current_time = time.monotonic()
            elapsed = int(current_time - start_time)
            remaining = duration_seconds - elapsed

            if remaining <= 0:
                # Timer complete
                clear_line()
                print("\rRest complete!")
                if not play_simple_notification(disabled=no_sound):
                    print_alert()
                return EXIT_SUCCESS

            # Display remaining time
            time_str = format_time(remaining)
            line = f"REST: {time_str}"
            sys.stdout.write(f"\r{line:<79}")
            sys.stdout.flush()

            time.sleep(0.1)

    except KeyboardInterrupt:
        print()
        return EXIT_SIGINT

    finally:
        # Restore signal handler
        signal.signal(signal.SIGINT, old_handler)


def run_app(args: argparse.Namespace) -> int:
    """Run the pomodoro timer application.

    Args:
        args: Parsed command line arguments.

    Returns:
        Exit code.
    """
    timer = PomodoroTimer(
        duration_minutes=args.time,
        task_name=args.name,
    )
    logger = CSVLogger(args.csv)
    ungraceful_exit = False

    def handle_sigint(signum, frame):
        """Handle Ctrl+C."""
        nonlocal ungraceful_exit
        ungraceful_exit = True
        timer.cancel()
        print()  # New line after ^C
        sys.exit(EXIT_SIGINT)

    # Set up signal handler
    old_handler = signal.signal(signal.SIGINT, handle_sigint)

    try:
        timer.start()

        print(f"Pom10: {args.time} minute pomodoro started")
        if args.name:
            print(f"Task: {args.name}")
        print()

        with KeyboardHandler() as keyboard:
            # Phase 1: Pomodoro countdown
            completed = run_pomodoro_phase(timer, keyboard, no_sound=args.no_sound, no_reminder=args.no_reminder)

            if completed:
                # Play completion sound
                clear_line()
                print("\rPomodoro complete!")

                if not play_sound(disabled=args.no_sound):
                    print_alert()

                print("Starting overtime tracking...")
                print()

                # Re-enter raw mode for overtime
                with KeyboardHandler() as keyboard2:
                    # Phase 2: Overtime
                    run_overtime_phase(timer, keyboard2, no_sound=args.no_sound)

        # Log the session
        clear_line()
        if timer.should_log:
            logger.log_session(timer)
            print(f"\rSession logged to {args.csv}")
            if timer.status == "interrupted":
                print(f"Status: interrupted after {timer.pomodoro_seconds}s")
                print(f"Reason: {timer.interrupt_reason}")
            else:
                print(f"Status: completed")
                print(f"Pomodoro: {format_time(timer.pomodoro_seconds)}")
                print(f"Overtime: {format_time(timer.overtime_seconds)}")

        return EXIT_SUCCESS

    except KeyboardInterrupt:
        print()
        return EXIT_SIGINT

    finally:
        # Restore signal handler
        signal.signal(signal.SIGINT, old_handler)
