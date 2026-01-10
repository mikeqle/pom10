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
from pom10.sound import play_sound, print_alert
from pom10.timer import PomodoroTimer, TimerState


# Exit codes
EXIT_SUCCESS = 0
EXIT_INVALID_ARGS = 2
EXIT_SIGINT = 130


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
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


def display_timer(timer: PomodoroTimer, is_overtime: bool = False) -> None:
    """Display the timer on the current line.

    Args:
        timer: The timer to display.
        is_overtime: Whether we're in overtime mode.
    """
    clear_line()

    if is_overtime:
        time_str = format_time(timer.overtime_seconds)
        status = "OVERTIME"
        prefix = "+"
    else:
        time_str = format_time(timer.remaining_seconds)
        status = "FOCUS"
        prefix = ""

    task_info = f" [{timer.task_name}]" if timer.task_name else ""
    if is_overtime:
        sys.stdout.write(f"\r{status}: {prefix}{time_str}{task_info} (press 'e' to end)")
    else:
        sys.stdout.write(f"\r{status}: {prefix}{time_str}{task_info} ('c'=complete, 'e'=interrupt)")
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


def run_pomodoro_phase(timer: PomodoroTimer, keyboard: KeyboardHandler) -> bool:
    """Run the pomodoro countdown phase.

    Args:
        timer: The timer object.
        keyboard: Keyboard handler for input.

    Returns:
        True if timer reached zero (go to overtime), False otherwise.
    """
    start_time = time.monotonic()

    while timer.remaining_seconds > 0:
        elapsed = int(time.monotonic() - start_time)
        timer.tick(elapsed)
        display_timer(timer, is_overtime=False)

        key = keyboard.get_key(timeout=0.1)
        if key == "c":
            # Complete early - no reason needed
            timer.complete_early()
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


def run_overtime_phase(timer: PomodoroTimer, keyboard: KeyboardHandler) -> None:
    """Run the overtime counting phase.

    Args:
        timer: The timer object.
        keyboard: Keyboard handler for input.
    """
    timer.complete_pomodoro()
    start_time = time.monotonic()

    while True:
        overtime = int(time.monotonic() - start_time)
        timer.tick_overtime(overtime)
        display_timer(timer, is_overtime=True)

        key = keyboard.get_key(timeout=0.1)
        if key in ("e", "q"):
            timer.end_gracefully()
            return

        time.sleep(0.1)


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
            completed = run_pomodoro_phase(timer, keyboard)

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
                    run_overtime_phase(timer, keyboard2)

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
