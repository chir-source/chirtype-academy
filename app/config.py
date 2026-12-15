"""Application constants, per-platform paths and setting defaults.

Linux: XDG base directories (``~/.local/share/linux-typing-academy``
and ``~/.local/state/linux-typing-academy``) — unchanged since 0.1.0.
Windows: ``%LOCALAPPDATA%\\ChirTypeAcademy`` with logs/lock in its
``state`` subfolder (per-user, no admin rights, survives upgrades
and uninstall). macOS: ``~/Library/Application Support/ChirTypeAcademy``.
Tests (and anyone who wants a portable data folder) can override the
data directory with ``TYPING_ACADEMY_DATA_DIR`` on every platform;
the state/log directory follows it so nothing leaks into the real home.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path

from app import APP_NAME, __version__  # noqa: F401  (re-exported)

APP_ID = "linux-typing-academy"
DB_FILENAME = "typing-academy.db"
ENV_DATA_DIR = "TYPING_ACADEMY_DATA_DIR"

# Per-profile setting keys and their defaults. Values are stored
# JSON-encoded in the settings table (see DATABASE_DESIGN.md).
SETTING_DEFAULTS: dict[str, object] = {
    "theme": "dark",          # dark|light|ocean|forest|sunset|violet
    "font_size": 11,          # points, UI base font
    "sound_on": False,        # key sounds arrive in Phase 2
    "cursor_style": "block",  # "block" | "underline" | "bar" (Phase 2)
    "layout_en": "qwerty",
    "layout_bn": "probhat",
    "headline_wpm": "net",    # "net" | "gross"
    "language": "en",         # preferred training language
    "test_duration": 60,      # default test duration, seconds
    "reduce_motion": False,   # finger-guide animation: no pulsing
}


@dataclass(frozen=True)
class AppPaths:
    data_dir: Path
    state_dir: Path

    @property
    def db_path(self) -> Path:
        return self.data_dir / DB_FILENAME

    @property
    def log_path(self) -> Path:
        return self.state_dir / "typing-academy.log"

    @property
    def lock_path(self) -> Path:
        return self.state_dir / "typing-academy.lock"

    def ensure(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            return  # Windows ACLs on %LOCALAPPDATA% already per-user;
            # chmod there only toggles the read-only bit.
        for directory in (self.data_dir, self.state_dir):
            try:
                directory.chmod(0o700)   # private: profiles + logs
            except OSError:
                pass


def _xdg_dir(env_var: str, environ, fallback: Path) -> Path:
    value = environ.get(env_var, "").strip()
    if value:
        return Path(value).expanduser() / APP_ID
    return fallback / APP_ID


WINDOWS_APP_DIR = "ChirTypeAcademy"


def get_paths(platform: str | None = None, environ=None,
              home: Path | None = None) -> AppPaths:
    """Resolve data/state folders. Parameters are injectable so the
    Windows/macOS layouts are unit-tested on Linux CI too."""
    platform = sys.platform if platform is None else platform
    environ = os.environ if environ is None else environ
    override = environ.get(ENV_DATA_DIR, "").strip()
    if override:
        base = Path(override).expanduser()
        return AppPaths(data_dir=base, state_dir=base / "state")
    home = Path.home() if home is None else Path(home)
    if platform == "win32":
        local = environ.get("LOCALAPPDATA", "").strip()
        base = Path(local).expanduser() if local \
            else home / "AppData" / "Local"
        data = base / WINDOWS_APP_DIR
        return AppPaths(data_dir=data, state_dir=data / "state")
    if platform == "darwin":
        data = home / "Library" / "Application Support" / WINDOWS_APP_DIR
        return AppPaths(data_dir=data, state_dir=data / "state")
    return AppPaths(
        data_dir=_xdg_dir("XDG_DATA_HOME", environ,
                          home / ".local" / "share"),
        state_dir=_xdg_dir("XDG_STATE_HOME", environ,
                           home / ".local" / "state"),
    )
