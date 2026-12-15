"""Typing Games page: six educational, lightweight games."""

from __future__ import annotations

import random
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from app.curriculum.loader import load_words
from app.engine.metrics import compute_metrics
from app.engine.session import SessionResult
from app.engine.textgen import generate, key_drill
from app.games.logic import FallingGame
from app.ui.context import PageContext
from app.ui.theme import DARK, Palette
from app.ui.widgets.session_runner import SessionRunner

GAMES = [
    ("falling", "Word Falling — type words before they land"),
    ("word_challenge", "Word Challenge — random words, beat your score"),
    ("time_attack", "Time Attack — as many words as possible in 60s"),
    ("accuracy_challenge", "Accuracy Challenge — fewest mistakes wins"),
    ("key_master", "Key Master — master selected keys"),
    ("sentence_challenge", "Sentence Challenge — full sentences, exactly"),
]


class FallingWidget(QWidget):
    """Paints the falling-words field; logic lives in games.logic."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.game: FallingGame | None = None
        self._palette: Palette = DARK
        self.setMinimumHeight(360)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        p = self._palette
        painter.fillRect(self.rect(), QColor(p.surface))
        painter.setPen(QColor(p.danger))
        painter.drawLine(0, self.height() - 26, self.width(), self.height() - 26)
        if self.game is None:
            painter.setPen(QColor(p.muted))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Press Start, then type the lowest word.")
            painter.end()
            return
        font = QFont("Noto Sans")
        font.setPointSize(16)
        font.setBold(True)
        painter.setFont(font)
        target = self.game.target()
        for word in self.game.active:
            x = int(word.x * self.width())
            y = int(word.y * (self.height() - 60)) + 30
            is_target = word is target
            done, rest = word.text[:word.typed], word.text[word.typed:]
            painter.setPen(QColor("#2ea043" if p.name == "dark" else "#1a7f37"))
            painter.drawText(x, y, done)
            done_w = painter.fontMetrics().horizontalAdvance(done)
            painter.setPen(QColor(p.accent if is_target else p.text))
            painter.drawText(x + done_w, y, rest)
        painter.setPen(QColor(p.muted))
        small = QFont(font)
        small.setPointSize(11)
        painter.setFont(small)
        painter.drawText(
            10, self.height() - 8,
            f"Score {self.game.score} · Words {self.game.completed_words} · "
            f"Lives {'♥' * max(self.game.lives, 0)} · "
            f"Accuracy {self.game.accuracy:.0f}%")
        if self.game.game_over:
            painter.setPen(QColor(p.text))
            big = QFont(font)
            big.setPointSize(22)
            painter.setFont(big)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             f"Game over — score {self.game.score}")
        painter.end()


class GamesPage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._falling: FallingGame | None = None
        self._falling_started = 0.0
        self._falling_recorded = False
        self._session_ctx = None
        self._falling_ctx = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Typing Games")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        controls = QHBoxLayout()
        self._game = QComboBox()
        for value, label in GAMES:
            self._game.addItem(label, value)
        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা (Bengali)", "bn")
        self._keys = QComboBox()
        for keys in ("asdf", "jkl;", "qwer", "uiop", "zxcv", "bnm,"):
            self._keys.addItem(f"Keys: {keys}", keys)
        self._start = QPushButton("Start game")
        self._start.setObjectName("primary")
        controls.addWidget(self._game, 1)
        controls.addWidget(self._language)
        controls.addWidget(self._keys)
        controls.addWidget(self._start)
        layout.addLayout(controls)

        self._stack = QStackedWidget()
        self.falling_widget = FallingWidget()
        self.runner = SessionRunner(ctx.sound)
        self._stack.addWidget(self.falling_widget)
        self._stack.addWidget(self.runner)
        layout.addWidget(self._stack, 1)

        self._status = QLabel("")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick_falling)

        self._start.clicked.connect(self.start_game)
        self._game.currentIndexChanged.connect(self._sync_stack)
        self.runner.finished.connect(lambda r: self._record(r))
        self.runner.abandoned.connect(lambda r: self._record(r))
        self.runner.retry_requested.connect(self.start_game)
        self.runner.setup_requested.connect(
            lambda: self._start.setFocus())
        self._sync_stack()

    def _sync_stack(self) -> None:
        self._stack.setCurrentIndex(
            0 if self._game.currentData() == "falling" else 1)

    def hideEvent(self, event) -> None:  # noqa: N802
        # Leaving the page pauses Word Falling: its timer must not run
        # (and record) while the user is elsewhere / another profile.
        self._timer.stop()
        super().hideEvent(event)

    def refresh(self) -> None:
        self.falling_widget.set_palette(self.ctx.palette())
        self.runner.set_palette(self.ctx.palette())

    # ------------------------------------------------------------------
    def start_game(self) -> None:
        game = self._game.currentData()
        language = self._language.currentData()
        rng = random.Random()
        self.refresh()
        self._status.setText("")
        if game == "falling":
            pool = [w for w in load_words(language) if 3 <= len(w) <= 9]
            self._falling = FallingGame(pool, rng)
            self._falling_started = time.monotonic()
            self._falling_recorded = False
            self._falling_ctx = (self.ctx.profile_id(), language)
            self.falling_widget.game = self._falling
            self.falling_widget.setFocus()
            self._timer.start()
            return
        self._timer.stop()
        if game == "word_challenge":
            text = generate("random_words", language, 30, rng)
            limit = None
        elif game == "time_attack":
            text = generate("common_words", language, 200, rng)
            limit = 60
        elif game == "accuracy_challenge":
            text = generate("sentences", language, 36, rng)
            limit = None
        elif game == "key_master":
            text = key_drill(list(self._keys.currentData()), 120, rng)
            limit = None
        else:  # sentence_challenge
            text = generate("sentences", language, 48, rng)
            limit = None
        self._session_ctx = (self.ctx.profile_id(), language,
                             dict(GAMES)[game].split(" — ")[0])
        self.runner.start(text, self.ctx.layout_for(language),
                          time_limit_s=limit,
                          cursor_style=str(self.ctx.setting("cursor_style")),
                          headline=str(self.ctx.setting("headline_wpm")),
                          finish_title="Game complete")

    # -- falling game ----------------------------------------------------
    def inputMethodEvent(self, event) -> None:  # noqa: N802
        # Bengali IME commits for Word Falling.
        if self._game.currentData() == "falling" and self._falling \
                and not self._falling.game_over and event.commitString():
            from app.engine.graphemes import segment
            for cluster in segment(event.commitString())[:4]:
                self._falling.type_char(cluster)
            self.falling_widget.update()
            event.accept()
            return
        super().inputMethodEvent(event)

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if self._game.currentData() == "falling" and self._falling \
                and not self._falling.game_over:
            text = event.text()
            if text and text.isprintable() and text != " ":
                from app.engine.graphemes import segment
                result = None
                for cluster in segment(text)[:4]:
                    result = self._falling.type_char(cluster)
                self.ctx.sound.play("click" if result else "error")
                self.falling_widget.update()
                event.accept()
                return
        super().keyPressEvent(event)

    def _tick_falling(self) -> None:
        if self._falling is None:
            self._timer.stop()
            return
        self._falling.update(0.033)
        self.falling_widget.update()
        if self._falling.game_over and not self._falling_recorded:
            self._falling_recorded = True
            self._timer.stop()
            elapsed = time.monotonic() - self._falling_started
            game = self._falling
            metrics = compute_metrics(
                total_keystrokes=game.total_keystrokes,
                correct_keystrokes=game.correct_keystrokes,
                correct_units=game.correct_keystrokes, elapsed_s=elapsed)
            result = SessionResult(
                total_keystrokes=game.total_keystrokes,
                correct_keystrokes=game.correct_keystrokes,
                error_keystrokes=game.total_keystrokes - game.correct_keystrokes,
                backspaces=0, correct_units=game.correct_keystrokes,
                elapsed_s=elapsed, completed=True, metrics=metrics)
            self._status.setText(
                f"Game over — score {game.score}, "
                f"{game.completed_words} words typed, "
                f"{game.accuracy:.0f}% accuracy. "
                "Press Start game to play again.")
            self._start.setFocus()
            if game.total_keystrokes:
                profile_id, language = self._falling_ctx or (
                    self.ctx.profile_id(), self._language.currentData())
                self.ctx.record(kind="game", language=language,
                                category="Word Falling", result=result,
                                profile_id=profile_id)

    def _record(self, result) -> None:
        if result.total_keystrokes == 0:
            return
        profile_id, language, label = self._session_ctx or (
            self.ctx.profile_id(), self._language.currentData(),
            dict(GAMES)[self._game.currentData()].split(" — ")[0])
        self._session_ctx = None
        self.ctx.record(kind="game", language=language, category=label,
                        result=result, profile_id=profile_id)
