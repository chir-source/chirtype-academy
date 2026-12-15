"""Font families with per-platform fallbacks.

Linux: Noto Sans (+ Noto Sans Bengali). Windows ships Segoe UI for
Latin and Nirmala UI for Bengali/Indic scripts; naming them
explicitly keeps Bengali shaping correct on Windows machines that
have no Noto fonts. Qt falls back through the list per character.
"""

from __future__ import annotations

from PySide6.QtGui import QFont

FONT_FAMILIES = [
    "Noto Sans", "Segoe UI", "Nirmala UI", "Noto Sans Bengali",
    "DejaVu Sans", "sans-serif",
]
FONT_FAMILY_CSS = ", ".join(f'"{name}"' for name in FONT_FAMILIES[:-1]) \
    + ", sans-serif"


def app_font(point_size: int, bold: bool = False) -> QFont:
    font = QFont()
    font.setFamilies(FONT_FAMILIES)
    font.setPointSize(point_size)
    font.setBold(bold)
    return font
