"""Typing Academy — offline typing tutor (Linux and Windows)."""

import sys

__version__ = "0.4.0"


def app_name_for_platform(platform: str) -> str:
    """Display name: "Typing Academy" on Windows, where the Linux
    branding would confuse; "Linux Typing Academy" elsewhere (the
    Linux package, desktop file and data paths keep that name)."""
    return "Typing Academy" if platform == "win32" else "Linux Typing Academy"


APP_NAME = app_name_for_platform(sys.platform)
