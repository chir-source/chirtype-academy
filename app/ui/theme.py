"""Colour themes and the application stylesheet.

One stylesheet generated from a palette keeps every page consistent
and theme-aware, including the custom-painted charts/keyboard (which
read the same palette object).

v0.3.0: six named colour themes (Midnight, Daylight, Deep Ocean,
Forest, Sunset, Royal Violet) with gradient sidebar/primary buttons,
shaded stat cards in different hues, phase colours for the schedule
and success/warning/info accents. Every palette is checked for WCAG
contrast in the test suite: body text, muted text, sidebar text and
button text must stay readable (>= 4.5:1) on their backgrounds, and
correct/incorrect typing feedback never relies on colour alone
(underlines/marks are painted too — see typing_view.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field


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
    label: str = ""
    description: str = ""
    is_dark: bool = True
    accent2: str = "#7c3aed"
    success: str = "#34d399"
    warning: str = "#fbbf24"
    info: str = "#38bdf8"
    sidebar_gradient_end: str = ""
    card_tints: tuple[str, ...] = ()
    phase_tints: tuple[str, ...] = ()
    phase_accents: tuple[str, ...] = field(default_factory=tuple)

    @property
    def sidebar_end(self) -> str:
        return self.sidebar_gradient_end or self.sidebar_bg

    def tint(self, index: int) -> str:
        return self.card_tints[index % len(self.card_tints)] \
            if self.card_tints else self.surface

    def phase_tint(self, index: int) -> str:
        return self.phase_tints[index % len(self.phase_tints)] \
            if self.phase_tints else self.surface_alt

    def phase_accent(self, index: int) -> str:
        return self.phase_accents[index % len(self.phase_accents)] \
            if self.phase_accents else self.accent


DARK = Palette(
    name="dark", label="Midnight Dark",
    description="Deep charcoal with blue-violet accents",
    bg="#16181d", surface="#1f222a", surface_alt="#262a34",
    border="#3a4152", text="#e8eaef", muted="#aeb7c6", accent="#2563eb",
    accent_text="#ffffff", danger="#f87171", sidebar_bg="#191c23",
    sidebar_text="#ccd3e0", sidebar_selected="#2e3a56",
    accent2="#7c3aed", success="#34d399", warning="#fbbf24",
    info="#38bdf8", sidebar_gradient_end="#26304d",
    card_tints=("#1d2a4d", "#123a33", "#3a2c10", "#35204a",
                "#123240", "#40222b", "#1d3a1e", "#33241a"),
    phase_tints=("#1d2a4d", "#123a33", "#3a2c10", "#35204a", "#40222b"),
    phase_accents=("#60a5fa", "#2dd4bf", "#fbbf24", "#c084fc", "#fb7185"),
)
LIGHT = Palette(
    name="light", label="Daylight Light", is_dark=False,
    description="Bright and clean with blue-teal accents",
    bg="#f4f5f7", surface="#ffffff", surface_alt="#eceef2",
    border="#c9d1de", text="#1c2027", muted="#4d5869", accent="#1d4ed8",
    accent_text="#ffffff", danger="#b91c1c", sidebar_bg="#e6ecf8",
    sidebar_text="#263248", sidebar_selected="#c3d7fb",
    accent2="#0f766e", success="#15803d", warning="#b45309",
    info="#0369a1", sidebar_gradient_end="#d7e6fd",
    card_tints=("#dbeafe", "#d1fae5", "#fef3c7", "#ede9fe",
                "#e0f2fe", "#ffe4e6", "#dcfce7", "#ffedd5"),
    phase_tints=("#dbeafe", "#d1fae5", "#fef3c7", "#ede9fe", "#ffe4e6"),
    phase_accents=("#1d4ed8", "#0f766e", "#b45309", "#6d28d9", "#be123c"),
)
OCEAN = Palette(
    name="ocean", label="Deep Ocean",
    description="Dark teal depths with cyan and blue",
    bg="#071e26", surface="#0c2b36", surface_alt="#123845",
    border="#20586b", text="#e6f4f8", muted="#a9cbd8", accent="#0e7490",
    accent_text="#ffffff", danger="#fb7185", sidebar_bg="#06202b",
    sidebar_text="#c2e2ec", sidebar_selected="#155263",
    accent2="#2563eb", success="#2dd4bf", warning="#fbbf24",
    info="#38bdf8", sidebar_gradient_end="#0b3d52",
    card_tints=("#0b3648", "#0a3d3a", "#123a5c", "#2c2a52",
                "#0d4457", "#3d2438", "#14402c", "#3a3018"),
    phase_tints=("#0b3648", "#0a3d3a", "#3a3018", "#2c2a52", "#3d2438"),
    phase_accents=("#22d3ee", "#2dd4bf", "#fbbf24", "#a78bfa", "#fb7185"),
)
FOREST = Palette(
    name="forest", label="Forest",
    description="Calm dark green with leaf and amber shades",
    bg="#0e1f16", surface="#16291e", surface_alt="#1e3527",
    border="#2f4f3c", text="#e9f6ec", muted="#aec9b5", accent="#15803d",
    accent_text="#ffffff", danger="#f87171", sidebar_bg="#0a1a11",
    sidebar_text="#cde6d4", sidebar_selected="#245138",
    accent2="#0f766e", success="#4ade80", warning="#facc15",
    info="#38bdf8", sidebar_gradient_end="#1a3a28",
    card_tints=("#173d27", "#123a33", "#3a3410", "#1d3a4d",
                "#2e2a4a", "#40222b", "#14402c", "#33241a"),
    phase_tints=("#173d27", "#123a33", "#3a3410", "#1d3a4d", "#40222b"),
    phase_accents=("#4ade80", "#2dd4bf", "#facc15", "#60a5fa", "#fb7185"),
)
SUNSET = Palette(
    name="sunset", label="Sunset", is_dark=False,
    description="Warm peach, amber and rose on cream",
    bg="#fff7ed", surface="#ffffff", surface_alt="#ffedd5",
    border="#e8c39a", text="#431407", muted="#6d3d20", accent="#c2410c",
    accent_text="#ffffff", danger="#b91c1c", sidebar_bg="#ffedd5",
    sidebar_text="#5b2c14", sidebar_selected="#fed7aa",
    accent2="#be123c", success="#15803d", warning="#b45309",
    info="#0369a1", sidebar_gradient_end="#ffe4e6",
    card_tints=("#ffedd5", "#ffe4e6", "#fef3c7", "#ede9fe",
                "#dbeafe", "#d1fae5", "#fce7f3", "#e0f2fe"),
    phase_tints=("#ffedd5", "#fef3c7", "#ffe4e6", "#ede9fe", "#dbeafe"),
    phase_accents=("#c2410c", "#b45309", "#be123c", "#6d28d9", "#1d4ed8"),
)
VIOLET = Palette(
    name="violet", label="Royal Violet",
    description="Rich purple night with pink highlights",
    bg="#1b1030", surface="#271845", surface_alt="#32205a",
    border="#4b3880", text="#f1eafd", muted="#c9bce8", accent="#7c3aed",
    accent_text="#ffffff", danger="#fb7185", sidebar_bg="#170d2b",
    sidebar_text="#ddd0f7", sidebar_selected="#452a7d",
    accent2="#be185d", success="#34d399", warning="#fbbf24",
    info="#38bdf8", sidebar_gradient_end="#341c63",
    card_tints=("#32205f", "#3d1d52", "#1d2a4d", "#123a33",
                "#40222b", "#3a2c10", "#2c2a52", "#123240"),
    phase_tints=("#32205f", "#123a33", "#3a2c10", "#1d2a4d", "#40222b"),
    phase_accents=("#c084fc", "#2dd4bf", "#fbbf24", "#60a5fa", "#f472b6"),
)

PALETTES = {p.name: p for p in (DARK, LIGHT, OCEAN, FOREST, SUNSET, VIOLET)}
THEME_OPTIONS = [(p.name, p.label) for p in PALETTES.values()]


def palette_for(theme: str) -> Palette:
    return PALETTES.get(theme, DARK)


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG contrast ratio between two #rrggbb colours."""
    def luminance(hex_colour: str) -> float:
        h = hex_colour.lstrip("#")
        channels = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        channels = [c / 12.92 if c <= 0.03928
                    else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * channels[0] + 0.7152 * channels[1] \
            + 0.0722 * channels[2]

    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def stylesheet(p: Palette, font_size: int = 11) -> str:
    tint_rules = "\n".join(
        f'QFrame#statCard[tint="{i}"] {{ background: {colour}; '
        f'border-top: 4px solid {p.phase_accent(i)}; }}'
        for i, colour in enumerate(p.card_tints))
    phase_rules = "\n".join(
        f'QFrame#phaseCard[phase="{i}"] {{ background: {colour}; '
        f'border-left: 6px solid {p.phase_accent(i)}; }}'
        f'\nQLabel#phaseChip[phase="{i}"] {{ background: {colour}; '
        f'color: {p.text}; border: 1px solid {p.phase_accent(i)}; '
        f'border-radius: 9px; padding: 2px 10px; font-weight: 700; }}'
        for i, colour in enumerate(p.phase_tints))
    return f"""
    QWidget {{
        background: {p.bg}; color: {p.text};
        font-family: "Noto Sans", "Segoe UI", "Nirmala UI",
                    "Noto Sans Bengali", "DejaVu Sans", sans-serif;
        font-size: {font_size}pt;
    }}
    QLabel {{ background: transparent; }}
    QLabel#pageTitle {{ font-size: {font_size + 9}pt; font-weight: 700; }}
    QLabel#pageSubtitle {{ color: {p.muted}; }}
    QLabel#sectionTitle {{ font-size: {font_size + 2}pt; font-weight: 700; }}
    QLabel#muted {{ color: {p.muted}; }}
    QLabel#success {{ color: {p.success}; font-weight: 700; }}
    QLabel#warning {{ color: {p.warning}; font-weight: 700; }}
    QLabel#dangerText {{ color: {p.danger}; font-weight: 700; }}
    QFrame#card, QFrame#statCard, QFrame#phaseCard {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 {p.surface}, stop:1 {p.surface_alt});
        border: 1px solid {p.border}; border-radius: 12px;
    }}
    QFrame#heroCard {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 {p.accent}, stop:1 {p.accent2});
        border: none; border-radius: 14px;
    }}
    QFrame#heroCard QLabel {{ background: transparent; color: {p.accent_text}; }}
    QFrame#card QLabel, QFrame#statCard QLabel,
    QFrame#phaseCard QLabel {{ background: transparent; }}
    {tint_rules}
    {phase_rules}
    QLabel#statValue {{ font-size: {font_size + 11}pt; font-weight: 700; }}
    QLabel#statLabel {{ color: {p.muted}; font-size: {max(font_size - 1, 8)}pt;
                        font-weight: 700; }}
    QLabel#statHint {{ color: {p.muted}; font-size: {max(font_size - 2, 8)}pt; }}
    QWidget#sidebarBox {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 {p.sidebar_bg}, stop:1 {p.sidebar_end});
    }}
    QWidget#sidebarBox QLabel {{ background: transparent;
                                 color: {p.sidebar_text}; }}
    QListWidget#sidebar {{
        background: transparent; color: {p.sidebar_text};
        border: none; outline: none; padding: 8px 6px;
    }}
    QListWidget#sidebar::item {{
        padding: 10px 12px; border-radius: 8px; margin: 2px 0;
        border-left: 4px solid transparent;
    }}
    QListWidget#sidebar::item:selected {{
        background: {p.sidebar_selected}; color: {p.text};
        font-weight: 700; border-left: 4px solid {p.accent};
    }}
    QListWidget#sidebar::item:hover:!selected {{
        background: {p.surface_alt}; color: {p.text}; }}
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
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {p.accent}, stop:1 {p.accent2});
        color: {p.accent_text}; border-color: {p.accent};
    }}
    QPushButton#primary:hover {{ border-color: {p.text}; }}
    QPushButton#primary:disabled {{ background: {p.surface_alt};
                                    color: {p.muted}; }}
    QPushButton#secondary {{ border: 2px solid {p.accent}; }}
    QPushButton#danger {{ color: {p.danger}; }}
    QPushButton#danger:hover {{ border-color: {p.danger}; }}
    QComboBox, QSpinBox, QLineEdit, QDateEdit {{
        background: {p.surface}; color: {p.text};
        border: 1px solid {p.border}; border-radius: 8px; padding: 6px 10px;
    }}
    QComboBox QAbstractItemView {{
        background: {p.surface}; color: {p.text};
        selection-background-color: {p.sidebar_selected};
        selection-color: {p.text}; border: 1px solid {p.border};
    }}
    QCheckBox {{ background: transparent; spacing: 8px; }}
    QProgressBar {{
        background: {p.surface_alt}; border: 1px solid {p.border};
        border-radius: 8px; height: 16px; text-align: center;
        color: {p.text}; font-weight: 700;
    }}
    QProgressBar::chunk {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {p.accent}, stop:1 {p.accent2});
        border-radius: 7px;
    }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 10px; }}
    QScrollBar::handle:vertical {{
        background: {p.border}; border-radius: 5px; min-height: 30px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QPushButton:focus, QComboBox:focus, QSpinBox:focus, QLineEdit:focus,
    QDateEdit:focus, QListWidget:focus, QCheckBox:focus {{
        border: 2px solid {p.accent}; outline: none;
    }}
    QDialog {{ background: {p.bg}; }}
    QMessageBox {{ background: {p.bg}; }}
    """
