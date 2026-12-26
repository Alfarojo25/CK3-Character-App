"""
Application paths.

Two kinds of folders are used:
- Resources (locales, icons): read-only, shipped with the program.
- User data (config, logs, databases): written while the program runs.

From source (python app.py) user data stays in the project folder, as before.
When packaged (PyInstaller), user data goes to the per-user data folder, because
the program folder may be read-only (for example under Program Files).
"""

import os
import sys
from pathlib import Path

APP_NAME = "CK3CharacterManager"


def is_frozen() -> bool:
    """True when running from a packaged build (PyInstaller)."""
    return bool(getattr(sys, "frozen", False))


if is_frozen():
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
else:
    # src/paths.py -> src -> project root
    RESOURCE_DIR = Path(__file__).resolve().parents[1]


def _user_data_dir() -> Path:
    if not is_frozen():
        return RESOURCE_DIR
    exe_dir = Path(sys.executable).resolve().parent
    # Portable build: a portable.txt file next to the program keeps all data in its folder
    if (exe_dir / "portable.txt").exists():
        return exe_dir / "data"
    # The installer writes the folder chosen by the user next to the program
    chosen = exe_dir / "data_location.txt"
    if chosen.exists():
        saved = chosen.read_text(encoding="utf-8").strip()
        if saved:
            return Path(saved)
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / APP_NAME


DATA_DIR = _user_data_dir()
LOCALES_DIR = RESOURCE_DIR / "locales"
CONFIG_FILE = DATA_DIR / "config.json"
LOG_FILE = DATA_DIR / "log" / "log.txt"
DEFAULT_DB_DIR = DATA_DIR / "databases"
