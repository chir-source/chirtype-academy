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
from app.ui.fonts import app_font


class TypingView(QWidget):
    progress = Signal()          # a keystroke changed the session
    wrong_key = Signal(str)      # physical character typed wrongly
    case_error = Signal(str, str)  # expected, typed (wrong case only)
    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.session: TypingSession | None = None
        self._palette: Palette = DARK
        self._cursor_style = "block"
        self._preedit = ""
        self._font_size = 20
        self.setAccessibleName("Typing practice text")
        self._layout_cache = None   # (cache_key, lines)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, True)
        self._update_minimum_height()

    # Geometry: three lines must always fit (previous, current, next).
    # The old 140 px height + 1.55 line spacing fitted ONE line by the
    # paint formula, and that line was the previous one — the user
    # typed the upcoming line blind (reported on Mint, 2026-12-15).
    _MARGIN_X = 22
    _MARGIN_Y = 14
    _LINE_SPACING = 1.35

    def _font(self) -> QFont:
        return app_font(self._font_size)

    def _line_height(self, metrics: QFontMetrics) -> int:
        return max(int(metrics.height() * self._LINE_SPACING), 1)

    def _update_minimum_height(self) -> None:
        metrics = QFontMetrics(self._font())
        height = (2 * self._MARGIN_Y + metrics.height()
                  + 2 * self._line_height(metrics))
        self.setMinimumHeight(height)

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
        self._layout_cache = None
        self._update_minimum_height()
        self.update()

    # -- input ---------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if self.session is None or self.session.finished:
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
        if self.session is None or self.session.finished:
            event.accept()
            return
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
            expected = self.session.current_unit
            result = self.session.feed(cluster)
            if result is False:
                self.wrong_key.emit(cluster)
                if expected and expected != cluster and \
                        expected.lower() == cluster.lower():
                    self.case_error.emit(expected, cluster)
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
                if x + space_w > max_width and line:
                    # Keep the wrap space at the END of this line with
                    # real width. Zero-width at next line start painted
                    # its cursor over that line's first character.
                    line.append((i, " ", max(max_width - space_w, 0),
                                 space_w))
                    lines.append(line)
                    line, x = [], 0
                else:
                    line.append((i, " ", x, space_w))
                    x += space_w
                i += 1
        if line:
            lines.append(line)
        return lines

    def _ensure_layout(self, metrics: QFontMetrics):
        # Cache line layout: recomputing it on every keystroke repaint
        # made long custom texts (200 KB) take >1 s per paint.
        cache_key = (id(self.session), len(self.session.target),
                     self.width(), self._font_size)
        if self._layout_cache and self._layout_cache[0] == cache_key:
            return self._layout_cache[1]
        lines = self._layout_lines(metrics,
                                   self.width() - 2 * self._MARGIN_X)
        self._layout_cache = (cache_key, lines)
        return lines

    def visible_range(self):
        """(first_line, end_line, current_line, max_lines) as painted.

        The current line is always visible and, whenever upcoming text
        exists and space allows, is never the last visible line — the
        user must always see the words they are about to type.
        """
        if self.session is None:
            return (0, 0, 0, 0)
        metrics = QFontMetrics(self._font())
        lines = self._ensure_layout(metrics)
        if not lines:
            return (0, 0, 0, 0)
        line_h = self._line_height(metrics)
        usable = self.height() - 2 * self._MARGIN_Y - metrics.height()
        max_lines = max(usable // line_h + 1, 1)
        position = self.session.position
        current_line = len(lines) - 1
        for idx, line in enumerate(lines):
            if line and line[-1][0] >= position:
                current_line = idx
                break
        if max_lines >= 3:
            first = current_line - 1          # previous, current, next
        elif max_lines == 2:
            first = current_line              # current, next
        else:
            first = current_line              # current only
        first = max(0, min(first, len(lines) - max_lines))
        return (first, min(first + max_lines, len(lines)),
                current_line, max_lines)

    def visible_text(self) -> str:
        """Text of the lines currently painted (for tests/diagnostics)."""
        if self.session is None:
            return ""
        lines = self._ensure_layout(QFontMetrics(self._font()))
        first, end, _current, _max = self.visible_range()
        return "\n".join(
            "".join(cluster for _i, cluster, _x, _w in line)
            for line in lines[first:end])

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
        font = self._font()
        # Bengali fallback is automatic via fontconfig/Qt shaping.
        painter.setFont(font)
        metrics = QFontMetrics(font)
        margin = self._MARGIN_X
        line_h = self._line_height(metrics)
        lines = self._ensure_layout(metrics)
        first, end, _current, _max = self.visible_range()
        y = self._MARGIN_Y + metrics.ascent()
        for line in lines[first:end]:
            for index, cluster, x, w in line:
                state = self.session.states[index]
                is_current = index == self.session.position \
                    and not self.session.finished
                draw_x = margin + x
                if is_current:
                    self._draw_cursor(painter, draw_x, y, w, metrics, p)
                if cluster == " ":
                    if state is UnitState.INCORRECT:
                        painter.setPen(QColor(p.danger))
                        painter.drawText(draw_x, y, "␣")
                    continue
                if state is UnitState.CORRECT:
                    painter.setPen(QColor(p.success))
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
        if (not self.hasFocus() and not self.session.finished
                and not self.session.started):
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
