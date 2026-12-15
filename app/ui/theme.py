"""Dark/light palettes and the application stylesheet.

One stylesheet generated from a palette keeps every page consistent
and theme-aware, including the custom-painted charts (which read the
same palette object).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str
    surface: str
    surface_alt: str
    border: str
    text: str
    muted: str
    accent: str
    accent_text: str
    danger: str
    sidebar_bg: str
    sidebar_text: str
    sidebar_selected: str


DARK = Palette(
    name="dark", bg="#16181d", surface="#1f222a", surface_alt="#262a34",
    border="#333947", text="#e8eaef", muted="#9aa3b2", accent="#2563eb",
    accent_text="#ffffff", danger="#e5534b", sidebar_bg="#1a1d24",
    sidebar_text="#c6ccd8", sidebar_selected="#2b3242",
)
LIGHT = Palette(
    name="light", bg="#f4f5f7", surface="#ffffff", surface_alt="#eceef2",
    border="#d4d9e2", text="#1c2027", muted="#5c6575", accent="#2563eb",
    accent_text="#ffffff", danger="#c0392b", sidebar_bg="#eceef3",
    sidebar_text="#333a47", sidebar_selected="#d7e3fb",
)

PALETTES = {"dark": DARK, "light": LIGHT}


def palette_for(theme: str) -> Palette:
    return PALETTES.get(theme, DARK)


def stylesheet(p: Palette, font_size: int = 11) -> str:
    return f"""
    QWidget {{
        background: {p.bg}; color: {p.text};
        font-family: "Noto Sans", "DejaVu Sans", sans-serif;
        font-size: {font_size}pt;
    }}
    QLabel {{ background: transparent; }}
    QLabel#pageTitle {{ font-size: {font_size + 9}pt; font-weight: 700; }}
    QLabel#pageSubtitle {{ color: {p.muted}; }}
    QLabel#sectionTitle {{ font-size: {font_size + 2}pt; font-weight: 700; }}
    QLabel#muted {{ color: {p.muted}; }}
    QFrame#card, QFrame#statCard {{
        background: {p.surface}; border: 1px solid {p.border};
        border-radius: 10px;
    }}
    QFrame#card QLabel, QFrame#statCard QLabel {{ background: transparent; }}
    QLabel#statValue {{ font-size: {font_size + 11}pt; font-weight: 700; }}
    QLabel#statLabel {{ color: {p.muted}; font-size: {max(font_size - 1, 8)}pt;
                        font-weight: 600; }}
    QLabel#statHint {{ color: {p.muted}; font-size: {max(font_size - 2, 8)}pt; }}
    QListWidget#sidebar {{
        background: {p.sidebar_bg}; color: {p.sidebar_text};
        border: none; outline: none; padding: 8px 6px;
    }}
    QListWidget#sidebar::item {{
        padding: 10px 12px; border-radius: 8px; margin: 2px 0;
    }}
    QListWidget#sidebar::item:selected {{
        background: {p.sidebar_selected}; color: {p.text}; font-weight: 600;
    }}
    QListWidget#sidebar::item:hover:!selected {{ background: {p.surface_alt}; }}
    QListWidget#plainList {{
        background: {p.surface}; border: 1px solid {p.border};
        border-radius: 10px; padding: 6px; outline: none;
    }}
    QListWidget#plainList::item {{ padding: 8px 10px; border-radius: 6px; }}
    QListWidget#plainList::item:selected {{
        background: {p.sidebar_selected}; color: {p.text};
    }}
    QPushButton {{
        background: {p.surface_alt}; color: {p.text};
        border: 1px solid {p.border}; border-radius: 8px;
        padding: 7px 16px; font-weight: 600;
    }}
    QPushButton:hover {{ border-color: {p.accent}; }}
    QPushButton:disabled {{ color: {p.muted}; }}
    QPushButton#primary {{
        background: {p.accent}; color: {p.accent_text}; border-color: {p.accent};
    }}
    QPushButton#danger {{ color: {p.danger}; }}
    QPushButton#danger:hover {{ border-color: {p.danger}; }}
    QComboBox, QSpinBox, QLineEdit {{
        background: {p.surface}; color: {p.text};
        border: 1px solid {p.border}; border-radius: 8px; padding: 6px 10px;
    }}
    QComboBox QAbstractItemView {{
        background: {p.surface}; color: {p.text};
        selection-background-color: {p.sidebar_selected};
        selection-color: {p.text}; border: 1px solid {p.border};
    }}
    QCheckBox {{ background: transparent; spacing: 8px; }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 10px; }}
    QScrollBar::handle:vertical {{
        background: {p.border}; border-radius: 5px; min-height: 30px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QPushButton:focus, QComboBox:focus, QSpinBox:focus, QLineEdit:focus,
    QListWidget:focus, QCheckBox:focus {{
        border: 2px solid {p.accent}; outline: none;
    }}
    QDialog {{ background: {p.bg}; }}
    QMessageBox {{ background: {p.bg}; }}
    """
