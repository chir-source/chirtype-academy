"""Lightweight custom charts (QPainter; no QtCharts dependency)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QWidget

from app.ui.theme import DARK, Palette


class WeeklyBarChart(QWidget):
    """Practice minutes for the last 7 days, oldest first."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._values: list[float] = [0.0] * 7
        self._labels: list[str] = [""] * 7
        self._palette: Palette = DARK
        self.setAccessibleName("Weekly practice minutes chart")
        self.setMinimumHeight(170)

    def set_data(self, values: list[float], labels: list[str],
                 palette: Palette) -> None:
        self._values = list(values)
        self._labels = list(labels)
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        width, height = self.width(), self.height()
        top_pad, bottom_pad, side_pad = 22, 24, 10
        chart_h = max(height - top_pad - bottom_pad, 10)
        baseline_y = top_pad + chart_h
        count = max(len(self._values), 1)
        slot_w = (width - 2 * side_pad) / count
        bar_w = min(slot_w * 0.55, 46)
        max_value = max(self._values + [1.0])

        # Baseline
        painter.setPen(QColor(p.border))
        painter.drawLine(side_pad, baseline_y, width - side_pad, baseline_y)

        label_font = QFont(self.font())
        label_font.setPointSize(max(self.font().pointSize() - 1, 8))
        value_font = QFont(label_font)
        value_font.setBold(True)

        for i, value in enumerate(self._values):
            centre_x = side_pad + slot_w * i + slot_w / 2
            bar_h = (value / max_value) * chart_h if value > 0 else 0
            is_today = i == len(self._values) - 1
            colour = QColor(p.accent if is_today else p.muted)
            if not is_today:
                colour.setAlpha(150)
            if bar_h > 0:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(colour)
                painter.drawRoundedRect(
                    int(centre_x - bar_w / 2), int(baseline_y - bar_h),
                    int(bar_w), int(bar_h), 4, 4,
                )
                painter.setPen(QColor(p.text))
                painter.setFont(value_font)
                text = f"{value:.0f}" if value >= 1 else f"{value:.1f}"
                painter.drawText(
                    int(centre_x - slot_w / 2), int(baseline_y - bar_h - 20),
                    int(slot_w), 18, Qt.AlignmentFlag.AlignCenter, text,
                )
            painter.setPen(QColor(p.text if is_today else p.muted))
            painter.setFont(value_font if is_today else label_font)
            label = self._labels[i] if i < len(self._labels) else ""
            painter.drawText(
                int(centre_x - slot_w / 2), baseline_y + 4,
                int(slot_w), 18, Qt.AlignmentFlag.AlignCenter, label,
            )
        painter.end()


class LineChart(QWidget):
    """Simple line chart; None values break the line (no invented data)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._values: list[float | None] = []
        self._palette: Palette = DARK
        self._suffix = ""
        self.setAccessibleName("Progress line chart")
        self.setMinimumHeight(150)

    def set_data(self, values, palette: Palette, suffix: str = "") -> None:
        self._values = list(values)
        self._palette = palette
        self._suffix = suffix
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QPen
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        present = [v for v in self._values if v is not None]
        if not present:
            painter.setPen(QColor(p.muted))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Not enough data yet.")
            painter.end()
            return
        margin = 34
        w, h = self.width() - margin - 10, self.height() - 36
        lo, hi = min(present), max(present)
        if hi == lo:
            hi = lo + 1
        painter.setPen(QColor(p.border))
        painter.drawLine(margin, 10, margin, 10 + h)
        painter.drawLine(margin, 10 + h, margin + w, 10 + h)
        font = QFont(self.font())
        font.setPointSize(8)
        painter.setFont(font)
        painter.setPen(QColor(p.muted))
        painter.drawText(0, 8, margin - 4, 14,
                         Qt.AlignmentFlag.AlignRight, f"{hi:.0f}{self._suffix}")
        painter.drawText(0, 10 + h - 7, margin - 4, 14,
                         Qt.AlignmentFlag.AlignRight, f"{lo:.0f}{self._suffix}")
        n = max(len(self._values) - 1, 1)
        points = []
        for i, v in enumerate(self._values):
            if v is None:
                points.append(None)
                continue
            x = margin + w * i / n
            y = 10 + h - (v - lo) / (hi - lo) * h
            points.append(QPointF(x, y))
        painter.setPen(QPen(QColor(p.accent), 2))
        prev = None
        for point in points:
            if point is not None and prev is not None:
                painter.drawLine(prev, point)
            if point is not None:
                painter.setBrush(QColor(p.accent))
                painter.drawEllipse(point, 3, 3)
                painter.setBrush(Qt.BrushStyle.NoBrush)
            prev = point
        painter.end()


class CategoryBarChart(QWidget):
    """Horizontal bars for error frequency / finger performance."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: list[tuple[str, float, str]] = []  # label, value, colour
        self._palette: Palette = DARK
        self.setAccessibleName("Category bar chart")
        self.setMinimumHeight(140)

    def set_data(self, items, palette: Palette) -> None:
        self._items = list(items)
        self._palette = palette
        self.setMinimumHeight(max(40, 26 * len(self._items) + 16))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        if not self._items:
            painter.setPen(QColor(p.muted))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Not enough data yet.")
            painter.end()
            return
        label_w, value_w = 110, 56
        bar_area = max(self.width() - label_w - value_w - 16, 40)
        max_value = max(v for _l, v, _c in self._items) or 1
        font = QFont(self.font())
        font.setPointSize(9)
        painter.setFont(font)
        y = 8
        for label, value, colour in self._items:
            painter.setPen(QColor(p.text))
            painter.drawText(0, y, label_w, 20,
                             Qt.AlignmentFlag.AlignRight
                             | Qt.AlignmentFlag.AlignVCenter, label)
            bar_w = bar_area * value / max_value
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colour or p.accent))
            painter.drawRoundedRect(label_w + 8, y + 3, int(bar_w), 14, 4, 4)
            painter.setPen(QColor(p.muted))
            painter.drawText(label_w + 12 + int(bar_w), y, value_w, 20,
                             Qt.AlignmentFlag.AlignVCenter, f"{value:.0f}")
            y += 26
        painter.end()
