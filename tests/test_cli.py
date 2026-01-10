"""Tests for CLI argument parsing."""

import pytest
from pom10.cli import parse_args


class TestParseArgs:
    """Tests for CLI argument parsing."""

    def test_default_time_is_10_minutes(self):
        """Default timer should be 10 minutes."""
        args = parse_args([])
        assert args.time == 10

    def test_custom_time_short_flag(self):
        """Should accept -t flag for custom time."""
        args = parse_args(["-t", "25"])
        assert args.time == 25

    def test_custom_time_long_flag(self):
        """Should accept --time flag for custom time."""
        args = parse_args(["--time", "25"])
        assert args.time == 25

    def test_custom_time_float(self):
        """Should accept float values for time."""
        args = parse_args(["-t", "5.5"])
        assert args.time == 5.5

    def test_invalid_time_zero(self):
        """Should reject time of 0."""
        with pytest.raises(SystemExit):
            parse_args(["-t", "0"])

    def test_invalid_time_negative(self):
        """Should reject negative time."""
        with pytest.raises(SystemExit):
            parse_args(["-t", "-5"])

    def test_task_name_short_flag(self):
        """Should accept -n flag for task name."""
        args = parse_args(["-n", "write spec"])
        assert args.name == "write spec"

    def test_task_name_long_flag(self):
        """Should accept --name flag for task name."""
        args = parse_args(["--name", "write spec"])
        assert args.name == "write spec"

    def test_default_task_name_is_empty(self):
        """Default task name should be empty string."""
        args = parse_args([])
        assert args.name == ""

    def test_csv_path_default(self):
        """Default CSV path should be ./pom10_log.csv."""
        args = parse_args([])
        assert args.csv == "./pom10_log.csv"

    def test_csv_path_custom(self):
        """Should accept custom CSV path."""
        args = parse_args(["--csv", "/tmp/my_log.csv"])
        assert args.csv == "/tmp/my_log.csv"

    def test_no_sound_flag(self):
        """Should accept --no-sound flag."""
        args = parse_args(["--no-sound"])
        assert args.no_sound is True

    def test_sound_enabled_by_default(self):
        """Sound should be enabled by default."""
        args = parse_args([])
        assert args.no_sound is False

    def test_combined_flags(self):
        """Should handle multiple flags together."""
        args = parse_args(["-t", "25", "-n", "test task", "--csv", "/tmp/log.csv", "--no-sound"])
        assert args.time == 25
        assert args.name == "test task"
        assert args.csv == "/tmp/log.csv"
        assert args.no_sound is True
