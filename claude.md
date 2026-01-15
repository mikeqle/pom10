# Claude Development Notes

## Virtual Environment

This project uses a Python virtual environment located in `.venv/`.

**Important:** Always activate the virtual environment before running or testing scripts:

```bash
source .venv/bin/activate
```

### Running the Application

After activating the virtual environment, you can run the application using:

```bash
python3 -m pom10 [options]
```

Examples:
- `python3 -m pom10` - Start a 10-minute pomodoro
- `python3 -m pom10 -r` - Start a 5-minute rest timer
- `python3 -m pom10 -t 25 -n "My task"` - Start a 25-minute pomodoro with a task name
- `python3 -m pom10 -s` - Show today's stats

### Testing

When running tests or any Python scripts in this project, ensure the virtual environment is activated first:

```bash
source .venv/bin/activate
pytest
```

### Deactivating

To deactivate the virtual environment when done:

```bash
deactivate
```
