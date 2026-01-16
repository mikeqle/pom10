"""Sound playback for pom10."""

import shutil
import subprocess
import sys
from pathlib import Path


def get_sound_file() -> Path | None:
    """Get the path to the bundled sound file.

    Returns:
        Path to sound file, or None if not found.
    """
    # Look for sound file in package directory
    package_dir = Path(__file__).parent
    sound_file = package_dir / "sounds" / "complete.m4a"
    if sound_file.exists():
        return sound_file

    # Fallback: look in current directory
    local_sound = Path("complete.m4a")
    if local_sound.exists():
        return local_sound

    return None


def play_sound(disabled: bool = False) -> bool:
    """Play completion sound.

    Args:
        disabled: If True, skip sound playback.

    Returns:
        True if sound was played successfully, False otherwise.
    """
    if disabled:
        return False

    sound_file = get_sound_file()

    # Try platform-specific sound commands
    if sys.platform == "darwin":  # macOS
        if sound_file:
            try:
                subprocess.run(
                    ["afplay", str(sound_file)],
                    check=True,
                    capture_output=True,
                )
                return True
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass
        # Fall back to system sound
        try:
            subprocess.run(
                ["afplay", "/System/Library/Sounds/Funk.aiff"],
                check=True,
                capture_output=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    elif sys.platform.startswith("linux"):
        if sound_file:
            # Try ffplay first (supports m4a)
            if shutil.which("ffplay"):
                try:
                    subprocess.run(
                        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(sound_file)],
                        check=True,
                        capture_output=True,
                    )
                    return True
                except (subprocess.CalledProcessError, FileNotFoundError):
                    pass

            # Try mpv (supports m4a)
            if shutil.which("mpv"):
                try:
                    subprocess.run(
                        ["mpv", "--no-video", "--really-quiet", str(sound_file)],
                        check=True,
                        capture_output=True,
                    )
                    return True
                except (subprocess.CalledProcessError, FileNotFoundError):
                    pass

    elif sys.platform == "win32":
        # Windows: use winsound if available
        try:
            import winsound

            if sound_file:
                winsound.PlaySound(str(sound_file), winsound.SND_FILENAME)
            else:
                winsound.Beep(1000, 500)  # 1000Hz for 500ms
            return True
        except (ImportError, RuntimeError):
            pass

    return False


def play_simple_notification(disabled: bool = False) -> bool:
    """Play a simple notification sound (for rest timer).

    Args:
        disabled: If True, skip sound playback.

    Returns:
        True if sound was played successfully, False otherwise.
    """
    if disabled:
        return False

    # Try platform-specific simple notification sounds
    if sys.platform == "darwin":  # macOS
        try:
            subprocess.run(
                ["afplay", "/System/Library/Sounds/Funk.aiff"],
                check=True,
                capture_output=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    elif sys.platform.startswith("linux"):
        # Try a simple beep sound
        try:
            subprocess.run(
                ["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
                check=True,
                capture_output=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    elif sys.platform == "win32":
        try:
            import winsound
            winsound.Beep(800, 300)  # 800Hz for 300ms
            return True
        except (ImportError, RuntimeError):
            pass

    return False


def play_system_sound(sound_path: str, disabled: bool = False) -> bool:
    """Play a system sound file.

    Args:
        sound_path: Path to the sound file.
        disabled: If True, skip sound playback.

    Returns:
        True if sound was played successfully, False otherwise.
    """
    if disabled:
        return False

    if sys.platform == "darwin":  # macOS
        try:
            subprocess.run(
                ["afplay", sound_path],
                check=True,
                capture_output=True,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass

    return False


def print_alert() -> None:
    """Print a visible alert as fallback when sound is unavailable."""
    print("\n*** DONE ***\n")
