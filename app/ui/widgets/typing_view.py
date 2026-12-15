"""Custom-painted typing practice view.

Only visible lines are painted; a keystroke repaints this widget only.
Handles English key events and Bengali IME composition (preedit shown
inline, committed clusters fed to the engine).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QInputMethodEvent, QKeyEvent, QPainter,
)
from PySide6.QtWidgets import QWidget

from app.engine.graphemes import segment
from app.engine.session import TypingSession, UnitState
from app.ui.theme import DARK, Palette


class TypingView(QWidget):
    progress = Signal()          # a keystroke changed the session
    wrong_key = Signal(str)      # physical character typed wrongly
    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.session: TypingSession | None = None
        self._palette: Palette = DARK
        self._cursor_style = "block"
        self._preedit = ""
        self._font_size = 20
        self.setAccessibleName("Typing practice text")
        self._layout_cache = None   # (id(session), width, font_size, lines)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, True)
        self.setMinimumHeight(132)

    # -- configuration -------------------------------------------------
    def set_session(self, session: TypingSession) -> None:
        self.session = session
        self._preedit = ""
        self._layout_cache = None
        self.update()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.update()

    def set_cursor_style(self, style: str) -> None:
        self._cursor_style = style
        self.update()

    def set_font_size(self, points: int) -> None:
        self._font_size = points
        self.update()

    # -- input ---------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if self.session is None:
            return super().keyPressEvent(event)
        if event.key() in (Qt.Key.Key_Backspace,):
            if self.session.backspace():
                self.progress.emit()
                self.update()
            event.accept()
            return
        if event.modifiers() & (Qt.KeyboardModifier.ControlModifier
                                 | Qt.KeyboardModifier.AltModifier
                                 | Qt.KeyboardModifier.MetaModifier):
            return super().keyPressEvent(event)
        text = event.text()
        if text and text.isprintable():
            self._feed(text)
            event.accept()
            return
        super().keyPressEvent(event)

    def inputMethodEvent(self, event: QInputMethodEvent) -> None:  # noqa: N802
        """Bengali IME: show preedit, feed committed clusters."""
        commit = event.commitString()
        self._preedit = event.preeditString()
        if commit:
            self._feed(commit)
        self.update()
        event.accept()

    def inputMethodQuery(self, query):  # noqa: N802
        if query == Qt.InputMethodQuery.ImEnabled:
            return True
        return super().inputMethodQuery(query)

    # One input event may commit a few clusters (Bengali IME), never a
    # pasted passage: cap it so scores/records cannot be faked by paste.
    MAX_CLUSTERS_PER_EVENT = 16

    def _feed(self, text: str) -> None:
        if self.session is None:
            return
        for cluster in segment(text)[:self.MAX_CLUSTERS_PER_EVENT]:
            result = self.session.feed(cluster)
            if result is False:
                self.wrong_key.emit(cluster)
        self.progress.emit()
        self.update()
        if self.session.finished:
            self.finished.emit()

    # -- painting ------------------------------------------------------
    def _layout_lines(self, metrics: QFontMetrics, max_width: int):
        """Wrap target clusters into lines of (index, cluster, x, width)."""
        lines, line, x = [], [], 0
        space_w = metrics.horizontalAdvance(" ")
        i = 0
        target = self.session.target if self.session else []
        while i < len(target):
            # next word
            j = i
            while j < len(target) and target[j] != " ":
                j += 1
            word = target[i:j]
            word_w = sum(metrics.horizontalAdvance(c) for c in word)
            if line and x + word_w > max_width:
                lines.append(line)
                line, x = [], 0
            for cluster in word:
                w = metrics.horizontalAdvance(cluster)
                if line and x + w > max_width:
                    # Single word longer than the line: break it so the
                    # current character is never painted off-screen.
                    lines.append(line)
                    line, x = [], 0
                line.append((i, cluster, x, w))
                x += w
                i += 1
            if i < len(target) and target[i] == " ":
                if x + space_w > max_width:
                    lines.append(line)
                    line, x = [], 0
                    # space at line start: still record it (invisible)
                    line.append((i, " ", 0, 0))
                else:
                    line.append((i, " ", x, space_w))
                    x += space_w
                i += 1
        if line:
            lines.append(line)
        return lines

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        painter.fillRect(self.rect(), QColor(p.surface))
        if self.session is None:
            painter.setPen(QColor(p.muted))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Choose an exercise to begin.")
            painter.end()
            return
        font = QFont("Noto Sans")
        font.setPointSize(self._font_size)
        # Bengali fallback is automatic via fontconfig/Qt shaping.
        painter.setFont(font)
        metrics = QFontMetrics(font)
        margin = 22
        line_h = int(metrics.height() * 1.55)
        # Cache line layout: recomputing it on every keystroke repaint
        # made long custom texts (200 KB) take >1 s per paint.
        cache_key = (id(self.session), len(self.session.target),
                     self.width(), self._font_size)
        if self._layout_cache and self._layout_cache[0] == cache_key:
            lines = self._layout_cache[1]
        else:
            lines = self._layout_lines(metrics, self.width() - 2 * margin)
            self._layout_cache = (cache_key, lines)
        # Keep the current line visible (show from a line before it).
        current_line = 0
        for idx, line in enumerate(lines):
            if any(i == self.session.position for i, *_ in line):
                current_line = idx
                break
            if line and line[-1][0] < self.session.position:
                current_line = idx
        first = max(current_line - 1, 0)
        max_lines = max((self.height() - 2 * margin) // line_h, 1)
        y = margin + metrics.ascent()
        for line in lines[first:first + max_lines]:
            for index, cluster, x, w in line:
                state = self.session.states[index]
                is_current = index == self.session.position
                draw_x = margin + x
                if is_current:
                    self._draw_cursor(painter, draw_x, y, w, metrics, p)
                if cluster == " ":
                    if state is UnitState.INCORRECT:
                        painter.setPen(QColor(p.danger))
                        painter.drawText(draw_x, y, "␣")
                    continue
                if state is UnitState.CORRECT:
                    painter.setPen(QColor("#2ea043" if p.name == "dark" else "#1a7f37"))
                elif state is UnitState.INCORRECT:
                    painter.setPen(QColor(p.danger))
                else:
                    painter.setPen(QColor(p.muted))
                painter.drawText(draw_x, y, cluster)
                if state is UnitState.INCORRECT:
                    painter.drawLine(draw_x, y + 4, draw_x + w, y + 4)
            y += line_h
        if self._preedit:
            painter.setPen(QColor(p.accent))
            pre_font = QFont(font)
            pre_font.setUnderline(True)
            painter.setFont(pre_font)
            painter.drawText(margin, self.height() - 12,
                             f"Composing: {self._preedit}")
        if not self.hasFocus() and not self.session.finished:
            painter.setPen(QColor(p.muted))
            hint_font = QFont(self.font())
            hint_font.setPointSize(10)
            painter.setFont(hint_font)
            painter.drawText(self.rect().adjusted(0, 0, -12, -8),
                             Qt.AlignmentFlag.AlignBottom
                             | Qt.AlignmentFlag.AlignRight,
                             "Click here and start typing")
        painter.end()

    def _draw_cursor(self, painter, x, baseline_y, w, metrics, p) -> None:
        top = baseline_y - metrics.ascent() - 2
        height = metrics.height() + 4
        painter.setPen(Qt.PenStyle.NoPen)
        if self._cursor_style == "bar":
            painter.setBrush(QColor(p.accent))
            painter.drawRect(x - 1, top, 3, height)
        elif self._cursor_style == "underline":
            painter.setBrush(QColor(p.accent))
            painter.drawRect(x, baseline_y + 5, max(w, 10), 3)
        else:  # block
            colour = QColor(p.accent)
            colour.setAlpha(70)
            painter.setBrush(colour)
            painter.drawRoundedRect(x - 1, top, max(w, 12) + 2, height, 3, 3)
