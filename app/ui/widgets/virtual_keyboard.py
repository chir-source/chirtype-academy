"""Virtual keyboard: next-key highlight + finger guidance."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

from app.engine.layouts import (
    FINGER_COLOURS, FINGER_NAMES, LAYOUTS, Key, key_for_char,
)
from app.ui.theme import DARK, Palette


class VirtualKeyboard(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = "qwerty"
        self._palette: Palette = DARK
        self._next_char: str | None = None
        self._wrong_char: str | None = None
        self._wrong_timer = QTimer(self)
        self._wrong_timer.setSingleShot(True)
        self._wrong_timer.timeout.connect(self._clear_wrong)
        self.setAccessibleName("Virtual keyboard with finger guidance")
        self.setMinimumHeight(158)

    def set_layout(self, layout: str) -> None:
        self._layout = layout if layout in LAYOUTS else "qwerty"
        self.update()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.update()

    def set_next_char(self, char: str | None) -> None:
        self._next_char = char
        self.update()

    def flash_wrong(self, char: str) -> None:
        self._wrong_char = char
        self._wrong_timer.start(350)
        self.update()

    def _clear_wrong(self) -> None:
        self._wrong_char = None
        self.update()

    @property
    def next_finger_name(self) -> str | None:
        if not self._next_char:
            return None
        key = key_for_char(self._next_char, self._layout)
        return FINGER_NAMES[key.finger] if key else None

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        _title, rows = LAYOUTS[self._layout]
        margin, gap = 8, 5
        row_count = len(rows) + 1  # + spacebar row
        key_h = (self.height() - 2 * margin - gap * (row_count - 1)) / row_count
        font = QFont("Noto Sans")
        font.setPointSize(11)
        small = QFont(font)
        small.setPointSize(8)

        next_key = (key_for_char(self._next_char, self._layout)
                    if self._next_char else None)
        wrong_key = (key_for_char(self._wrong_char, self._layout)
                     if self._wrong_char else None)

        for r, row in enumerate(rows):
            total_w = sum(k.width for k in row)
            indent = r * 14
            unit = (self.width() - 2 * margin - indent - gap * (len(row) - 1)) / total_w
            # Indent rows like a real keyboard.
            x = margin + indent
            y = margin + r * (key_h + gap)
            for key in row:
                w = unit * key.width
                self._draw_key(painter, key, x, y, w, key_h, font, small,
                               is_next=key is next_key,
                               is_wrong=key is wrong_key)
                x += w + gap
        # Spacebar row
        y = margin + len(rows) * (key_h + gap)
        space_w = self.width() * 0.42
        space_x = (self.width() - space_w) / 2
        space_key = Key(" ", 9)
        self._draw_key(painter, space_key, space_x, y, space_w, key_h,
                       font, small,
                       is_next=self._next_char == " ",
                       is_wrong=self._wrong_char == " ",
                       label="Space — thumbs")
        painter.end()

    def _draw_key(self, painter, key: Key, x, y, w, h, font, small,
                  is_next=False, is_wrong=False, label=None) -> None:
        p = self._palette
        finger_colour = QColor(FINGER_COLOURS[key.finger])
        if is_wrong:
            bg = QColor(p.danger)
        elif is_next:
            bg = QColor(p.accent)
        else:
            bg = QColor(p.surface_alt)
        painter.setPen(QColor(p.border))
        painter.setBrush(bg)
        painter.drawRoundedRect(int(x), int(y), int(w), int(h), 6, 6)
        # Finger colour strip at the bottom of the key.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(finger_colour)
        painter.drawRoundedRect(int(x) + 4, int(y + h) - 7, int(w) - 8, 4, 2, 2)
        painter.setPen(QColor(p.accent_text if (is_next or is_wrong) else p.text))
        painter.setFont(font)
        text = label if label is not None else key.label
        painter.drawText(int(x), int(y), int(w), int(h - 6),
                         Qt.AlignmentFlag.AlignCenter, text)
        if key.shifted and key.shifted != key.label.upper():
            painter.setFont(small)
            painter.setPen(QColor(p.accent_text if is_next else p.muted))
            painter.drawText(int(x) + 4, int(y) + 2, int(w) - 8, 14,
                             Qt.AlignmentFlag.AlignLeft, key.shifted)
        if key.home and key.label in ("f", "j"):
            painter.setPen(QColor(p.muted))
            painter.drawLine(int(x + w / 2) - 6, int(y + h) - 13,
                             int(x + w / 2) + 6, int(y + h) - 13)
