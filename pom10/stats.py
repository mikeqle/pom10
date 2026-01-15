"""Stats and reporting for pom10 sessions."""

import csv
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path


class TimeFilter(Enum):
    """Time filter options for session queries."""

    TODAY = "today"
    YESTERDAY = "yesterday"
    LAST_7_DAYS = "week"
    ALL_TIME = "all"


def load_sessions(csv_path: str) -> list[dict]:
    """Load sessions from CSV file.

    Args:
        csv_path: Path to the CSV file.

    Returns:
        List of session dictionaries with parsed timestamps.
    """
    path = Path(csv_path)
    if not path.exists():
        return []

    sessions = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Parse timestamps
            row["started_at"] = datetime.fromisoformat(row["started_at"])
            row["ended_at"] = datetime.fromisoformat(row["ended_at"])
            # Parse numeric fields
            row["planned_minutes"] = float(row["planned_minutes"])
            row["pomodoro_seconds"] = int(row["pomodoro_seconds"])
            row["overtime_seconds"] = int(row["overtime_seconds"])
            # Recalculate elapsed_seconds to include overtime (fixes old data)
            row["elapsed_seconds"] = row["pomodoro_seconds"] + row["overtime_seconds"]
            sessions.append(row)

    return sessions


def get_date_range(time_filter: TimeFilter) -> tuple[datetime, datetime] | None:
    """Get the date range for a time filter.

    Args:
        time_filter: Time filter to apply.

    Returns:
        Tuple of (start_date, end_date) or None for ALL_TIME.
    """
    if time_filter == TimeFilter.ALL_TIME:
        return None

    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow = today_start + timedelta(days=1)

    ranges = {
        TimeFilter.TODAY: (today_start, tomorrow),
        TimeFilter.YESTERDAY: (today_start - timedelta(days=1), today_start),
        TimeFilter.LAST_7_DAYS: (today_start - timedelta(days=6), tomorrow),
    }
    return ranges.get(time_filter)


def filter_sessions(sessions: list[dict], time_filter: TimeFilter) -> list[dict]:
    """Filter sessions by time period.

    Args:
        sessions: List of session dictionaries.
        time_filter: Time filter to apply.

    Returns:
        Filtered list of sessions.
    """
    date_range = get_date_range(time_filter)
    if date_range is None:
        return sessions

    start_date, end_date = date_range
    return [s for s in sessions if start_date <= s["started_at"] < end_date]


def format_duration(seconds: int) -> str:
    """Format seconds as human-readable duration.

    Args:
        seconds: Number of seconds.

    Returns:
        Formatted duration string (e.g., "1h 30m" or "10m 30s").
    """
    if seconds == 0:
        return "0s"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}h {minutes}m"
    return f"{minutes}m {secs}s"


def calculate_stats(sessions: list[dict]) -> dict:
    """Calculate aggregate statistics for sessions.

    Args:
        sessions: List of session dictionaries.

    Returns:
        Dictionary with aggregate statistics.
    """
    if not sessions:
        return {
            "total_sessions": 0,
            "completed": 0,
            "interrupted": 0,
            "total_focus_seconds": 0,
            "total_overtime_seconds": 0,
            "avg_focus_seconds": 0,
        }

    completed = sum(1 for s in sessions if s["status"] == "completed")
    interrupted = sum(1 for s in sessions if s["status"] == "interrupted")
    total_focus = sum(s["pomodoro_seconds"] for s in sessions)
    total_overtime = sum(s["overtime_seconds"] for s in sessions)

    return {
        "total_sessions": len(sessions),
        "completed": completed,
        "interrupted": interrupted,
        "total_focus_seconds": total_focus,
        "total_overtime_seconds": total_overtime,
        "avg_focus_seconds": total_focus // len(sessions) if sessions else 0,
    }


def format_report(sessions: list[dict], time_filter: TimeFilter) -> str:
    """Format a report of sessions with stats.

    Args:
        sessions: List of session dictionaries.
        time_filter: The time filter that was applied.

    Returns:
        Formatted report string.
    """
    filter_labels = {
        TimeFilter.TODAY: "Today",
        TimeFilter.YESTERDAY: "Yesterday",
        TimeFilter.LAST_7_DAYS: "Last 7 Days",
        TimeFilter.ALL_TIME: "All Time",
    }

    lines = []
    lines.append("")
    lines.append(f"═══ Pom10 Sessions: {filter_labels[time_filter]} ═══")
    lines.append("")

    if not sessions:
        lines.append("No sessions found.")
        lines.append("")
        return "\n".join(lines)

    # Session table
    lines.append(f"{'Start':<17} {'Task':<35} {'Duration':<12} {'Status':<12} {'Note'}")
    lines.append("─" * 90)

    for s in sorted(sessions, key=lambda x: x["started_at"]):
        start_time = s["started_at"].strftime("%m/%d %H:%M")
        task = s["task_name"] or "(no name)"
        if len(task) > 33:
            task = task[:30] + "..."

        duration = format_duration(s["elapsed_seconds"])
        status = s["status"]
        note = s["interrupt_reason"] or ""
        if len(note) > 12:
            note = note[:9] + "..."

        lines.append(f"{start_time:<17} {task:<35} {duration:<12} {status:<12} {note}")

    # Stats
    stats = calculate_stats(sessions)
    lines.append("")
    lines.append("─" * 90)
    lines.append("")
    lines.append("Summary:")
    lines.append(f"  Sessions:    {stats['total_sessions']} ({stats['completed']} completed, {stats['interrupted']} interrupted)")
    lines.append(f"  Focus time:  {format_duration(stats['total_focus_seconds'])}")
    lines.append(f"  Overtime:    {format_duration(stats['total_overtime_seconds'])}")
    total_time = stats['total_focus_seconds'] + stats['total_overtime_seconds']
    lines.append(f"  Total time:  {format_duration(total_time)}")
    lines.append(f"  Avg session: {format_duration(stats['avg_focus_seconds'])}")
    lines.append("")

    return "\n".join(lines)


def print_stats(csv_path: str, time_filter: TimeFilter) -> None:
    """Load sessions and print formatted report.

    Args:
        csv_path: Path to CSV file.
        time_filter: Time filter to apply.
    """
    sessions = load_sessions(csv_path)
    filtered = filter_sessions(sessions, time_filter)
    report = format_report(filtered, time_filter)
    print(report)
