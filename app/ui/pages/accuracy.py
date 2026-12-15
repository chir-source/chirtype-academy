"""Accuracy Training + adaptive drills from real history."""

from __future__ import annotations

import random

from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from app.data.repositories import StatisticsQueries
from app.engine.adaptive import weak_fingers, weak_units
from app.engine.layouts import FINGER_NAMES
from app.engine.textgen import generate, key_drill, weak_key_drill
from app.ui.context import PageContext
from app.ui.widgets.session_runner import SessionRunner

MODES = [
    ("adaptive", "Adaptive drill (your weak keys)"),
    ("accuracy", "Accuracy focus (slow & exact)"),
    ("rhythm", "Rhythm training (steady pace)"),
    ("combinations", "Difficult combinations"),
    ("key_master", "Key Master (selected keys)"),
]


class AccuracyPage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._session_ctx = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Accuracy Training")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        self._analysis = QLabel("")
        self._analysis.setWordWrap(True)
        layout.addWidget(self._analysis)

        controls = QHBoxLayout()
        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা (Bengali)", "bn")
        self._mode = QComboBox()
        for value, label in MODES:
            self._mode.addItem(label, value)
        self._keys = QComboBox()
        for keys in ("asdf", "jkl;", "qwer", "uiop", "zxcv", "bnm,",
                     "12345", "67890", "aeiou"):
            self._keys.addItem(f"Keys: {keys}", keys)
        self._start = QPushButton("Start drill")
        self._start.setObjectName("primary")
        for label, widget in (("Language", self._language),
                              ("Mode", self._mode), ("", self._keys)):
            if label:
                controls.addWidget(QLabel(label))
            controls.addWidget(widget)
        controls.addWidget(self._start)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.runner = SessionRunner(ctx.sound)
        layout.addWidget(self.runner, 1)

        self._start.clicked.connect(self.start_drill)
        self._language.currentIndexChanged.connect(lambda _i: self.refresh())
        self.runner.finished.connect(lambda r: self._record(r))
        self.runner.abandoned.connect(lambda r: self._record(r))
        self.runner.retry_requested.connect(self.start_drill)
        self.runner.setup_requested.connect(
            lambda: self._start.setFocus())
        self.refresh()

    # ------------------------------------------------------------------
    def _weak(self, language: str):
        queries = StatisticsQueries(self.ctx.db)
        units = weak_units(queries.key_stat_rows(self.ctx.profile_id(), language),
                           layout=self.ctx.layout_for(language))
        fingers = weak_fingers(
            queries.finger_stat_rows(self.ctx.profile_id(), language))
        return units, fingers

    def refresh(self) -> None:
        language = self._language.currentData()
        units, fingers = self._weak(language)
        if not units and not fingers:
            self._analysis.setText(
                "Not enough typing history yet to identify weak keys. "
                "Complete a few practice sessions or tests and this page "
                "will analyse your real mistakes and build targeted drills.")
            return
        parts = []
        if units:
            parts.append("Weakest keys: " + ", ".join(
                f"“{u.unit}” ({u.error_rate * 100:.0f}% errors"
                + (f", {FINGER_NAMES[u.finger]}" if u.finger else "") + ")"
                for u in units[:6]))
        if fingers:
            parts.append("Weakest fingers: " + ", ".join(
                f"{f.name} ({f.error_rate * 100:.0f}% errors)"
                for f in fingers[:3]))
        self._analysis.setText(" · ".join(parts))

    def start_drill(self) -> None:
        language = self._language.currentData()
        mode = self._mode.currentData()
        rng = random.Random()
        units, _fingers = self._weak(language)
        weak = [u.unit for u in units]
        if mode == "adaptive":
            text = weak_key_drill(weak, language, 40, rng)
        elif mode == "accuracy":
            text = generate("sentences", language, 36, rng)
        elif mode == "rhythm":
            text = generate("common_words", language, 40, rng)
        elif mode == "combinations":
            combos = weak or list("qwertyuiop")
            text = key_drill(combos, 140, rng)
        else:  # key_master
            text = key_drill(list(self._keys.currentData()), 120, rng)
        self._session_ctx = (self.ctx.profile_id(), language,
                             dict(MODES)[mode])
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(text, self.ctx.layout_for(language),
                          cursor_style=str(self.ctx.setting("cursor_style")),
                          headline=str(self.ctx.setting("headline_wpm")),
                          finish_title="Drill complete")

    def _record(self, result) -> None:
        if result.total_keystrokes == 0:
            return
        profile_id, language, mode_label = self._session_ctx or (
            self.ctx.profile_id(), self._language.currentData(),
            dict(MODES)[self._mode.currentData()])
        self._session_ctx = None
        self.ctx.record(kind="drill", language=language,
                        category=mode_label, result=result,
                        profile_id=profile_id)
        self.refresh()
