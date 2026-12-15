"""Narrow-window helper: let controls shrink below text width.

Windows fonts (Segoe UI) are wider than Linux Noto at the same
point size; without this, rows of controls force a page wider
than the 900px minimum window and content clips off-screen.
"""

from __future__ import annotations

from PySide6.QtWidgets import QSizePolicy, QWidget


def shrink(widget: QWidget) -> QWidget:
    widget.setMinimumWidth(0)
    policy = widget.sizePolicy()
    policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
    widget.setSizePolicy(policy)
    return widget
