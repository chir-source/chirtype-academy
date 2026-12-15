"""Typing Practice page."""

from __future__ import annotations

import random

from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)

from app.engine.textgen import CATEGORIES, CATEGORY_LABELS, generate
from app.ui.context import PageContext
from app.ui.widgets.session_runner import SessionRunner


class PracticePage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._session_ctx = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Typing Practice")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        controls = QHBoxLayout()
        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা", "bn")
        self._category = QComboBox()
        for cat in CATEGORIES:
            self._category.addItem(CATEGORY_LABELS[cat], cat)
        self._difficulty = QComboBox()
        self._difficulty.addItem("Easy · 25", 25)
        self._difficulty.addItem("Medium · 50", 50)
        self._difficulty.addItem("Hard · 100", 100)
        self._difficulty.setCurrentIndex(1)
        self._duration = QComboBox()
        self._duration.addItem("No time limit", 0)
        for secs in (60, 120, 300):
            self._duration.addItem(f"{secs // 60} minute limit", secs)
        self._start = QPushButton("New")
        self._start.setObjectName("primary")
        for label, widget in (("Language", self._language),
                              ("Category", self._category),
                              ("Length", self._difficulty),
                              ("Duration", self._duration)):
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)
        controls.addWidget(self._start)
        controls.addStretch(1)
        self._language.setMaximumWidth(104)
        self._category.setMaximumWidth(142)
        self._difficulty.setMaximumWidth(118)
        self._duration.setMaximumWidth(122)
        layout.addLayout(controls)

        self._note = QLabel("")
        self._note.setObjectName("muted")
        self._note.setWordWrap(True)
        layout.addWidget(self._note)

        self.runner = SessionRunner(ctx.sound)
        layout.addWidget(self.runner, 1)

        self._start.clicked.connect(self.new_exercise)
        self._language.currentIndexChanged.connect(self._language_note)
        self.runner.finished.connect(lambda r: self._record(r, True))
        self.runner.abandoned.connect(lambda r: self._record(r, False))
        self.runner.retry_requested.connect(self.new_exercise)
        self.runner.setup_requested.connect(
            lambda: self._start.setFocus())
        self._language_note()

    def _language_note(self) -> None:
        if self._language.currentData() == "bn":
            self._note.setText(
                "Bengali mode: switch your system input method to Bengali "
                "(IBus / OpenBangla) and type normally. Conjuncts such as ক্ত "
                "count as one character.")
        else:
            self._note.setText(
                "Keep your fingers on the home row and your eyes on the screen.")

    def new_exercise(self) -> None:
        language = self._language.currentData()
        text = generate(self._category.currentData(), language,
                        int(self._difficulty.currentData()), random.Random())
        limit = int(self._duration.currentData()) or None
        self._session_ctx = (self.ctx.profile_id(), language,
                             CATEGORY_LABELS[self._category.currentData()])
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(text, self.ctx.layout_for(language),
                          time_limit_s=limit,
                          cursor_style=str(self.ctx.setting("cursor_style")),
                          headline=str(self.ctx.setting("headline_wpm")),
                          finish_title="Practice complete")

    def _record(self, result, completed: bool) -> None:
        if result.total_keystrokes == 0:
            return
        profile_id, language, category = self._session_ctx or (
            self.ctx.profile_id(), self._language.currentData(),
            CATEGORY_LABELS[self._category.currentData()])
        self._session_ctx = None
        self.ctx.record(kind="practice", language=language,
                        category=category, result=result,
                        profile_id=profile_id)
