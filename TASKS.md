Project: Pom10 — 10-minute Pomodoro CLI (with sound + CSV logging)
1) Goal

A tiny CLI Pomodoro timer that:

Runs a focused timer (default 10 minutes).

Plays a sound when the timer completes.

Immediately starts a “post-pomodoro” clock (overtime / breakless tracking) until the user interrupts.

Logs only graceful endings (including “ended early with reason”) to a CSV file by appending rows.

Supports optional task metadata via CLI flags.

2) Primary user flows
Flow A — Complete a Pomodoro

User runs: pom10 (or pom10 -t 25 -n "write spec").

Timer counts down for T minutes.

When it hits zero:

Play completion sound.

Transition into a second phase: overtime clock that counts up from 0:00.

User stops the session gracefully (see “Graceful interruption & ending”).

A row is appended to CSV containing:

Pomodoro duration (full)

Overtime duration (time after completion until ending)

Task name (if any)

End reason (if provided / applicable)

Flow B — End early during the first timer (gracefully)

During the active countdown (before completion), user presses e.

The CLI prompts: “Reason for interruption?”

User types a reason and confirms (Enter).

The session ends and is logged with:

Actual time spent (elapsed seconds)

Interrupted flag + reason

Overtime duration = 0

Flow C — Ungraceful exit (Ctrl+C)

If the user hits Ctrl+C at any point, the program exits without logging anything for that session.

3) CLI interface
Command

pom10 [OPTIONS]

Options

-t, --time <minutes>
Custom pomodoro length in minutes. Default: 10.
Validation: integer or float (your choice), must be > 0.

-n, --name <string>
Task name, stored in CSV.

(Optional but recommended)

--csv <path> default ./pom10_log.csv (or ~/.pom10/log.csv)

--no-sound disable sound

Exit codes

0: graceful completion or graceful early end

130: Ctrl+C (standard SIGINT), no log written

2: invalid args

4) Timer states and behavior
State machine

IDLE → start command → POMODORO_RUNNING

POMODORO_RUNNING

time reaches 0 → play sound → OVERTIME_RUNNING

user presses e → prompt reason → GRACEFUL_END_EARLY

user presses Ctrl+C → UNGRACEFUL_END (no log)

OVERTIME_RUNNING

user chooses graceful end (recommend key e or q) → prompt optional reason (configurable) → GRACEFUL_END_DONE

user Ctrl+C → UNGRACEFUL_END (no log)

Key handling

During POMODORO_RUNNING:

e triggers interruption prompt (required reason).

During OVERTIME_RUNNING:

e (or q) ends session gracefully; prompt for optional “wrap-up note” OR no prompt (your call, but spec allows optional).

Ctrl+C always exits immediately with no log.

Display

Show a single-line updating timer (countdown / count-up).

Show task name if provided.

Minimal text prompts to avoid clutter.

5) Sound effects
Requirements

On pomodoro completion (transition to overtime), play a short sound.

Prefer cross-platform approaches:

macOS: afplay

Linux: paplay / aplay

Windows: PowerShell beep / simple wav playback

Fallback

If no sound backend exists, print a visible alert: *** DONE *** (still continue into overtime).

6) CSV logging
When to log

Log only when:

Pomodoro completed and user ended overtime gracefully, OR

User ended early with e and provided a reason.

Do not log on Ctrl+C or crashes.

File behavior

CSV path is configurable (default as above).

If file doesn’t exist, create it and write header.

Append exactly 1 row per session.

Columns (recommended)

session_id (uuid)

started_at (ISO 8601, local time or UTC—choose one and be consistent)

ended_at (ISO 8601)

task_name (string, may be empty)

planned_minutes (numeric)

elapsed_seconds (int) — time spent before ending (includes overtime too)

pomodoro_seconds (int) — capped at planned duration if completed; else actual elapsed within first phase

overtime_seconds (int) — 0 if ended early; else duration after completion until graceful end

status (enum: completed | interrupted)

interrupt_reason (string, required if interrupted, else empty)

Counting rules

If interrupted early:

pomodoro_seconds = elapsed_seconds

overtime_seconds = 0

status = interrupted

If completed + overtime:

pomodoro_seconds = planned_minutes * 60

overtime_seconds = elapsed_seconds - pomodoro_seconds

status = completed

7) Graceful interruption prompt
Prompt requirements

Trigger: key e while first timer is running

Must:

Pause the countdown display

Ask for a reason (non-empty)

Confirm save and exit

Reason is written to interrupt_reason.

Session must be logged.

Non-empty enforcement

If user submits empty input:

Re-prompt, or treat as “(no reason)” but spec says “prompt for a reason” — so enforce non-empty.

8) Non-functional requirements

Accuracy: use monotonic time for elapsed seconds (not wall clock), but store started/ended timestamps using wall clock.

Responsiveness: timer display updates at 1 Hz.

Portability: macOS + Linux first-class; Windows best-effort.

No dependencies: optional; but acceptable to use a small library for keypress (e.g., readchar / curses) if you want.

9) Acceptance tests

pom10 runs 10 minutes, plays sound at end, then shows overtime counting up.

Ending overtime with e writes exactly one CSV row with status=completed, overtime_seconds>0 if waited.

pom10 -t 1 -n "test" logs task_name=test, planned=1.

During countdown, press e, provide reason, and verify CSV row exists with status=interrupted, pomodoro_seconds>0, overtime_seconds=0.

Ctrl+C during countdown produces no new CSV row.

Ctrl+C during overtime produces no new CSV row.

If CSV file doesn’t exist, tool creates it with header and appends row.