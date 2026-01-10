"""Tests for sound playback."""

import pytest
from unittest.mock import patch, MagicMock
from pom10.sound import play_sound, print_alert, get_sound_file


class TestPlaySound:
    """Tests for play_sound function."""

    def test_returns_false_when_disabled(self):
        """Should return False when disabled=True."""
        result = play_sound(disabled=True)
        assert result is False

    @patch("pom10.sound.subprocess.run")
    @patch("pom10.sound.sys.platform", "darwin")
    def test_uses_afplay_on_macos(self, mock_run):
        """Should use afplay on macOS."""
        mock_run.return_value = MagicMock(returncode=0)
        result = play_sound(disabled=False)
        # Should have tried to call subprocess.run
        assert mock_run.called

    @patch("pom10.sound.subprocess.run")
    @patch("pom10.sound.shutil.which")
    @patch("pom10.sound.get_sound_file")
    @patch("pom10.sound.sys.platform", "linux")
    def test_tries_ffplay_on_linux(self, mock_get_sound, mock_which, mock_run):
        """Should try ffplay on Linux for m4a files."""
        mock_get_sound.return_value = "/fake/sound.m4a"
        mock_which.return_value = "/usr/bin/ffplay"
        mock_run.return_value = MagicMock(returncode=0)
        result = play_sound(disabled=False)
        # Verify it checked for ffplay
        mock_which.assert_any_call("ffplay")
        assert result is True


class TestPrintAlert:
    """Tests for print_alert function."""

    def test_prints_done_message(self, capsys):
        """Should print *** DONE *** message."""
        print_alert()
        captured = capsys.readouterr()
        assert "*** DONE ***" in captured.out
