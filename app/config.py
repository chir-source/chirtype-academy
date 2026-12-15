"""Application constants, XDG paths and setting defaults.

Paths follow the XDG base-directory spec on Linux. Tests (and anyone
who wants a portable data folder) can override the data directory with
the ``TYPING_ACADEMY_DATA_DIR`` environment variable; the state/log
directory follows it in that case so nothing leaks into the real home.
"""

from __future__ import annotations

import os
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
        for directory in (self.data_dir, self.state_dir):
            try:
                directory.chmod(0o700)   # private: profiles + logs
            except OSError:
                pass


def _xdg_dir(env_var: str, fallback: Path) -> Path:
    value = os.environ.get(env_var, "").strip()
    if value:
        return Path(value).expanduser() / APP_ID
    return fallback / APP_ID


def get_paths() -> AppPaths:
    override = os.environ.get(ENV_DATA_DIR, "").strip()
    if override:
        base = Path(override).expanduser()
        return AppPaths(data_dir=base, state_dir=base / "state")
    home = Path.home()
    return AppPaths(
        data_dir=_xdg_dir("XDG_DATA_HOME", home / ".local" / "share"),
        state_dir=_xdg_dir("XDG_STATE_HOME", home / ".local" / "state"),
    )
