"""A single dashboard statistic card."""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout


class StatCard(QFrame):
    def __init__(self, label: str, parent=None, tint: int = 0):
        super().__init__(parent)
        self.setObjectName("statCard")
        # Shaded hue per card (theme stylesheet: statCard[tint="N"]).
        self.setProperty("tint", str(tint % 8))
        self.setMinimumWidth(110)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(2)
        self._label = QLabel(label.upper())
        self._label.setObjectName("statLabel")
        self._value = QLabel("—")
        self._value.setObjectName("statValue")
        self._hint = QLabel("")
        self._hint.setObjectName("statHint")
        for widget in (self._label, self._value, self._hint):
            # Wrap instead of forcing the card (and the whole
            # dashboard) wider than the window — Windows fonts
            # (Segoe UI) are wider than Linux Noto at the same size.
            widget.setWordWrap(True)
            widget.setSizePolicy(QSizePolicy.Policy.Ignored,
                                 QSizePolicy.Policy.Preferred)
            layout.addWidget(widget)

    def set_value(self, value: str, hint: str = "") -> None:
        self._value.setText(value)
        self._hint.setText(hint)
