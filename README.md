# Pom10

A 10-minute Pomodoro CLI timer with sound and CSV logging.

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd ten-min

# Install with uv
uv sync
```

## Usage

```bash
# Run a default 10-minute pomodoro
uv run pom10

# Custom duration (in minutes)
uv run pom10 -t 25

# With a task name
uv run pom10 -n "write documentation"

# Combine options
uv run pom10 -t 25 -n "deep work session"

# Disable sound
uv run pom10 --no-sound

# Custom CSV log path
uv run pom10 --csv ~/my_pomodoro_log.csv
```

## Global Installation (Optional)

To use `pom10` directly without `uv run`:

**Option 1: Install globally with pipx**
```bash
pipx install .
pom10 -n "my task"
```

**Option 2: Add shell alias**
```bash
# Add to ~/.bashrc or ~/.zshrc
alias pom10="uv run --project /path/to/ten-min pom10"
```

**Option 3: Install in current environment**
```bash
uv pip install -e .
# Then run directly (while venv is active)
pom10 -n "my task"
```

## Options

| Option | Description |
|--------|-------------|
| `-t, --time <minutes>` | Custom pomodoro length in minutes (default: 10) |
| `-n, --name <string>` | Task name, stored in CSV |
| `--csv <path>` | CSV log file path (default: ./pom10_log.csv) |
| `--no-sound` | Disable completion sound |

## How It Works

1. **Pomodoro Phase**: Timer counts down from the specified duration
2. **Completion**: Plays a sound (or shows visual alert) when time is up
3. **Overtime Phase**: Timer counts up, tracking time after completion
4. **End Session**: Press `e` to end gracefully and log the session

## Key Controls

| Key | During Countdown | During Overtime |
|-----|------------------|-----------------|
| `e` | End early (prompts for reason) | End session gracefully |
| `q` | - | End session gracefully |
| `Ctrl+C` | Exit without logging | Exit without logging |

## CSV Log Format

Sessions are logged to a CSV file with the following columns:

| Column | Description |
|--------|-------------|
| `session_id` | Unique UUID for the session |
| `started_at` | ISO 8601 timestamp when session started |
| `ended_at` | ISO 8601 timestamp when session ended |
| `task_name` | Task name (if provided) |
| `planned_minutes` | Planned pomodoro duration |
| `elapsed_seconds` | Total time spent |
| `pomodoro_seconds` | Time in pomodoro phase |
| `overtime_seconds` | Time in overtime phase |
| `status` | `completed` or `interrupted` |
| `interrupt_reason` | Reason for interruption (if applicable) |

## Running Tests

```bash
uv run pytest tests/ -v
```

## Requirements

- Python 3.12+
- macOS, Linux, or Windows

### Sound Playback

A completion sound plays when the pomodoro ends. Platform requirements:

| Platform | Required |
|----------|----------|
| macOS | None (uses built-in `afplay`) |
| Linux | `ffmpeg` or `mpv` |
| Windows | None (uses built-in `winsound`) |

If no sound player is available, a visual `*** DONE ***` alert is shown instead.
