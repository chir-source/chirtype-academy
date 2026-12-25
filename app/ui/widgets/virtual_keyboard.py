"""Virtual keyboard: next-key highlight + finger guidance."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

from app.engine.layouts import (
    FINGER_COLOURS, FINGER_NAMES, LAYOUTS, Key, key_for_char, needs_shift, shift_instruction,
)
from app.ui.theme import DARK, Palette
from app.ui.fonts import app_font


class VirtualKeyboard(QWidget):
    key_clicked = Signal(str)   # character of the clicked key

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = "qwerty"
        self._palette: Palette = DARK
        self._next_char: str | None = None
        self._wrong_char: str | None = None
        self._wrong_timer = QTimer(self)
        self._wrong_timer.setSingleShot(True)
        self._wrong_timer.timeout.connect(self._clear_wrong)
        self._heatmap: dict[str, float] = {}
        self._pulse_char: str | None = None
        self._pulse_phase = 0.0
        self._selected_char: str | None = None
        self._show_finger_labels = False
        self._rects: list[tuple[QRectF, Key]] = []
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

    # -- guide / heatmap extras ---------------------------------------
    def set_heatmap(self, rates: dict[str, float] | None) -> None:
        """Colour keys by error rate (0..1); {} / None clears."""
        self._heatmap = dict(rates or {})
        self.update()

    def set_pulse(self, char: str | None, phase: float = 0.0) -> None:
        """Animated guide highlight: phase 0..1 grows a ring."""
        self._pulse_char = char
        self._pulse_phase = min(max(phase, 0.0), 1.0)
        self.update()

    def set_selected(self, char: str | None) -> None:
        self._selected_char = char
        self.update()

    def set_finger_labels(self, show: bool) -> None:
        self._show_finger_labels = bool(show)
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        pos = event.position()
        for rect, key in self._rects:
            if rect.contains(pos):
                self._selected_char = key.label
                self.key_clicked.emit(key.label)
                self.update()
                event.accept()
                return
        super().mousePressEvent(event)

    @property
    def next_instruction(self) -> str:
        if not self._next_char:
            return ""
        return shift_instruction(self._next_char, self._layout)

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
        font = app_font(11)
        small = QFont(font)
        small.setPointSize(8)

        self._rects = []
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
                self._rects.append((QRectF(x, y, w, key_h), key))
                self._draw_key(painter, key, x, y, w, key_h, font, small,
                               is_next=key is next_key,
                               is_wrong=key is wrong_key)
                x += w + gap
        # Bottom row: Shift keys either side of spacebar; the
        # opposite-hand Shift lights up for capitals/symbols.
        y = margin + len(rows) * (key_h + gap)
        space_w = self.width() * 0.36
        space_x = (self.width() - space_w) / 2
        shift_w = max((space_x - margin - gap), 40)
        instruction = self.next_instruction
        for label, finger, x in (("Left Shift", 1, margin),
                                 ("Right Shift", 8,
                                  space_x + space_w + gap)):
            key = Key(label, finger)
            self._rects.append((QRectF(x, y, shift_w, key_h), key))
            self._draw_key(painter, key, x, y, shift_w, key_h,
                           font, small,
                           is_next=label in instruction,
                           label=label)
        space_key = Key(" ", 9)
        self._rects.append((QRectF(space_x, y, space_w, key_h), space_key))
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
        if not (is_next or is_wrong):
            # Finger-zone shade: a soft wash of the finger colour
            # over the themed key, so zones read at a glance in
            # every colour theme (strip + label remain as well).
            wash = QColor(FINGER_COLOURS[key.finger])
            wash.setAlpha(46 if p.is_dark else 34)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(wash)
            painter.drawRoundedRect(int(x), int(y), int(w), int(h), 6, 6)
        # Weak-key heatmap: red wash, stronger with error rate.
        rate = self._heatmap.get(key.label)
        if rate and not (is_next or is_wrong):
            heat = QColor(p.danger)
            heat.setAlpha(int(40 + 170 * min(rate, 1.0)))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(heat)
            painter.drawRoundedRect(int(x), int(y), int(w), int(h), 6, 6)
        # Selected key (finger guide click) outline.
        if self._selected_char is not None \
                and key.label == self._selected_char:
            painter.setPen(QColor(p.accent))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(int(x) + 1, int(y) + 1,
                                    int(w) - 2, int(h) - 2, 6, 6)
        # Animated guide pulse: expanding ring in the finger colour.
        if self._pulse_char is not None and key.label == self._pulse_char:
            grow = 2 + 7 * self._pulse_phase
            ring = QColor(FINGER_COLOURS[key.finger])
            ring.setAlpha(int(255 * (1.0 - self._pulse_phase * 0.75)))
            pen = painter.pen()
            painter.setPen(ring)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(int(x - grow), int(y - grow),
                                    int(w + 2 * grow), int(h + 2 * grow),
                                    9, 9)
            painter.setPen(pen)
        # Finger colour strip at the bottom of the key.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(finger_colour)
        painter.drawRoundedRect(int(x) + 4, int(y + h) - 7, int(w) - 8, 4, 2, 2)
        painter.setPen(QColor(p.accent_text if (is_next or is_wrong) else p.text))
        painter.setFont(font)
        text = label if label is not None else key.label
        text_h = int(h - 18) if self._show_finger_labels else int(h - 6)
        painter.drawText(int(x), int(y), int(w), text_h,
                         Qt.AlignmentFlag.AlignCenter, text)
        if key.shifted and key.shifted != key.label.upper():
            painter.setFont(small)
            painter.setPen(QColor(p.accent_text if is_next else p.muted))
            painter.drawText(int(x) + 4, int(y) + 2, int(w) - 8, 14,
                             Qt.AlignmentFlag.AlignLeft, key.shifted)
        if self._show_finger_labels and label is None:
            painter.setFont(small)
            painter.setPen(QColor(p.accent_text if is_next else p.muted))
            short = FINGER_NAMES[key.finger].replace("Left ", "L ").replace(
                "Right ", "R ")
            painter.drawText(int(x), int(y + h) - 19, int(w), 11,
                             Qt.AlignmentFlag.AlignCenter, short)
        if key.home and key.label in ("f", "j"):
            painter.setPen(QColor(p.muted))
            painter.drawLine(int(x + w / 2) - 6, int(y + h) - 13,
                             int(x + w / 2) + 6, int(y + h) - 13)
