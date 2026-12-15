"""Typing Tests page: timed tests, detailed results, personal records."""

from __future__ import annotations

import random

from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from app.data.repositories import StatisticsQueries
from app.engine.textgen import CATEGORIES, CATEGORY_LABELS, generate
from app.ui.context import PageContext
from app.ui.widgets.session_runner import SessionRunner

DURATIONS = [(15, "15 seconds"), (30, "30 seconds"), (60, "60 seconds"),
             (120, "2 minutes"), (180, "3 minutes"), (300, "5 minutes"),
             (600, "10 minutes")]


class TestsPage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._session_ctx = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Typing Tests")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Net WPM is the headline score (correct characters ÷ 5 ÷ minutes). "
            "Timing starts on your first keystroke.")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        controls = QHBoxLayout()
        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা (Bengali)", "bn")
        self._duration = QComboBox()
        for secs, label in DURATIONS:
            self._duration.addItem(label, secs)
        self._duration.setCurrentIndex(2)
        self._category = QComboBox()
        for cat in CATEGORIES:
            self._category.addItem(CATEGORY_LABELS[cat], cat)
        self._start = QPushButton("Start test")
        self._start.setObjectName("primary")
        for label, widget in (("Language", self._language),
                              ("Duration", self._duration),
                              ("Category", self._category)):
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)
        controls.addWidget(self._start)
        controls.addStretch(1)
        layout.addLayout(controls)

        self._records_label = QLabel("")
        self._records_label.setObjectName("muted")
        self._records_label.setWordWrap(True)
        layout.addWidget(self._records_label)

        self.runner = SessionRunner(ctx.sound)
        layout.addWidget(self.runner, 1)

        self._detail = QLabel("")
        self._detail.setWordWrap(True)
        layout.addWidget(self._detail)

        self._start.clicked.connect(self.start_test)
        self.runner.finished.connect(lambda r: self._record(r, True))
        self.runner.abandoned.connect(lambda r: self._record(r, False))
        self.runner.retry_requested.connect(self.start_test)
        self.runner.setup_requested.connect(
            lambda: self._start.setFocus())
        self.refresh()

    def refresh(self) -> None:
        # Default duration from Settings (only before a test starts).
        if self._session_ctx is None:
            idx = self._duration.findData(int(self.ctx.setting("test_duration")))
            if idx >= 0:
                self._duration.setCurrentIndex(idx)
        records = StatisticsQueries(self.ctx.db).records(self.ctx.profile_id())
        if not records:
            self._records_label.setText(
                "No personal records yet — finish a test to set your first.")
            return
        parts = []
        for r in records:
            lang = "Bengali" if r["language"] == "bn" else "English"
            parts.append(
                f"{lang} {r['category']} {r['target_duration_s']}s: "
                f"{r['net_wpm']:.0f} WPM ({r['accuracy']:.1f}%)")
        self._records_label.setText("Personal records — " + " · ".join(parts))

    def start_test_preset(self, seconds: int, language: str) -> None:
        """One-click start from the schedule (checkpoint/final test)."""
        lang_idx = self._language.findData(language)
        if lang_idx >= 0:
            self._language.setCurrentIndex(lang_idx)
        dur_idx = self._duration.findData(int(seconds))
        if dur_idx >= 0:
            self._duration.setCurrentIndex(dur_idx)
        self.start_test()

    def start_test(self) -> None:
        language = self._language.currentData()
        duration = int(self._duration.currentData())
        # Enough text that fast typists do not run out before the clock.
        word_count = max(40, duration * 3)
        text = generate(self._category.currentData(), language,
                        word_count, random.Random())
        self._detail.setText("")
        # Capture recording context NOW: changing combos or profile
        # mid-test must not rewrite what this test was.
        self._session_ctx = (self.ctx.profile_id(), language,
                             CATEGORY_LABELS[self._category.currentData()],
                             duration)
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(text, self.ctx.layout_for(language),
                          time_limit_s=duration,
                          cursor_style=str(self.ctx.setting("cursor_style")),
                          headline=str(self.ctx.setting("headline_wpm")),
                          finish_title="Test complete")

    def _record(self, result, completed: bool) -> None:
        if result.total_keystrokes == 0:
            return
        profile_id, language, category, duration = self._session_ctx or (
            self.ctx.profile_id(), self._language.currentData(),
            CATEGORY_LABELS[self._category.currentData()],
            int(self._duration.currentData()))
        self._session_ctx = None
        previous = [r for r in StatisticsQueries(self.ctx.db).records(
            profile_id)
            if r["language"] == language and r["category"] == category
            and r["target_duration_s"] == duration]
        previous_wpm = previous[0]["net_wpm"] if previous else None
        self.ctx.record(
            kind="test", language=language, category=category,
            result=result, profile_id=profile_id,
            target_duration_s=duration)
        m = result.metrics
        worst = sorted(result.key_stats.items(),
                       key=lambda kv: kv[1].errors, reverse=True)[:5]
        worst_text = ", ".join(
            f"“{unit}” ×{stat.errors}" for unit, stat in worst if stat.errors)
        self._detail.setText(
            f"Detailed result — Gross {m.gross_wpm:.1f} WPM · Net {m.net_wpm:.1f} WPM · "
            f"{m.cpm:.0f} correct characters/min · Accuracy {m.accuracy:.1f}% · "
            f"Error rate {m.error_percent:.1f}% · Keystrokes {result.total_keystrokes} "
            f"({result.correct_keystrokes} correct, {result.error_keystrokes} wrong) · "
            f"Backspaces {result.backspaces}."
            + (f" Most-missed keys: {worst_text}." if worst_text else " No missed keys!")
            + ("" if completed else " (Test stopped early; not counted as a record.)"))
        if completed and (previous_wpm is None
                          or m.net_wpm > previous_wpm):
            self.runner.set_result_note(
                "★ New personal record for this test!")
        elif completed and previous_wpm is not None:
            self.runner.set_result_note(
                f"Personal record for this test: {previous_wpm:.0f} WPM")
        self.refresh()
