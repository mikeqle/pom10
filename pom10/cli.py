"""CLI argument parsing for pom10."""

import argparse
import sys
from pathlib import Path

# Default CSV path in user's home directory
DEFAULT_CSV_PATH = str(Path.home() / ".pom10_log.csv")


def parse_args(args: list[str] | None = None) -> argparse.Namespace:
    """Parse command line arguments.

    Args:
        args: List of arguments to parse. If None, uses sys.argv[1:].

    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        prog="pom10",
        description="A 10-minute Pomodoro CLI timer with sound and CSV logging.",
    )

    parser.add_argument(
        "-t",
        "--time",
        type=float,
        default=10,
        metavar="<minutes>",
        help="Custom pomodoro length in minutes. Default: 10.",
    )

    parser.add_argument(
        "-n",
        "--name",
        type=str,
        default="",
        metavar="<string>",
        help="Task name, stored in CSV.",
    )

    parser.add_argument(
        "--csv",
        type=str,
        default=DEFAULT_CSV_PATH,
        metavar="<path>",
        help=f"CSV log file path. Default: {DEFAULT_CSV_PATH}",
    )

    parser.add_argument(
        "--no-sound",
        action="store_true",
        help="Disable sound on completion.",
    )

    parser.add_argument(
        "-R",
        "--no-reminder",
        action="store_true",
        help="Disable periodic reminder sounds during focus and pause.",
    )

    parser.add_argument(
        "-s",
        "--stats",
        type=str,
        nargs="?",
        const="today",
        choices=["today", "yesterday", "week", "all"],
        metavar="<period>",
        help="Show session stats. Options: today, yesterday, week, all. Default: today.",
    )

    parser.add_argument(
        "-r",
        "--rest",
        type=float,
        nargs="?",
        const=5,
        metavar="<minutes>",
        help="Start a rest timer. Default: 5 minutes.",
    )

    parsed = parser.parse_args(args)

    # Validate time > 0 (only if not showing stats or rest mode)
    if parsed.stats is None and parsed.rest is None and parsed.time <= 0:
        parser.error("Time must be greater than 0.")

    # Validate rest time > 0 if rest mode is active
    if parsed.rest is not None and parsed.rest <= 0:
        parser.error("Rest time must be greater than 0.")

    return parsed


def main():
    """Main entry point for the CLI."""
    from pom10.app import run_app, run_rest_timer
    from pom10.stats import print_stats, TimeFilter

    args = parse_args()

    # If stats flag is set, show stats and exit
    if args.stats is not None:
        filter_map = {
            "today": TimeFilter.TODAY,
            "yesterday": TimeFilter.YESTERDAY,
            "week": TimeFilter.LAST_7_DAYS,
            "all": TimeFilter.ALL_TIME,
        }
        print_stats(args.csv, filter_map[args.stats])
        sys.exit(0)

    # If rest flag is set, run rest timer and exit
    if args.rest is not None:
        exit_code = run_rest_timer(args.rest, no_sound=args.no_sound)
        sys.exit(exit_code)

    exit_code = run_app(args)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
