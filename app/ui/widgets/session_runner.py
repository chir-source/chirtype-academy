"""Reusable typing-session runner: view + keyboard + live stats.

Used by Practice, Lessons, Tests, Accuracy, Custom and some games.
The owning page decides what happens with the finished result.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from app.engine.session import SessionResult, TypingSession
from app.ui.pages.dashboard import format_duration
from app.ui.sound import SoundPlayer
from app.ui.theme import Palette
from app.ui.widgets.typing_view import TypingView
from app.ui.widgets.virtual_keyboard import VirtualKeyboard


class SessionRunner(QWidget):
    finished = Signal(object)   # SessionResult
    abandoned = Signal(object)  # SessionResult (user stopped early)

    def __init__(self, sound: SoundPlayer, parent=None):
        super().__init__(parent)
        self._sound = sound
        self.session: TypingSession | None = None
        self._reported = False
        self.headline = "net"   # or "gross" (Settings)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        stats = QHBoxLayout()
        self._wpm = QLabel("0 WPM")
        self._accuracy = QLabel("100% accuracy")
        self._time = QLabel("0:00")
        self._errors = QLabel("0 errors")
        self._remaining = QLabel("")
        self._finger = QLabel("")
        for label in (self._wpm, self._accuracy, self._time,
                      self._errors, self._remaining):
            label.setStyleSheet("font-weight: 700;")
            stats.addWidget(label)
        stats.addStretch(1)
        self._finger.setObjectName("muted")
        stats.addWidget(self._finger)
        layout.addLayout(stats)

        self.view = TypingView()
        self.view.setMinimumHeight(140)
        layout.addWidget(self.view)
        self.keyboard = VirtualKeyboard()
        layout.addWidget(self.keyboard)

        buttons = QHBoxLayout()
        self._pause_btn = QPushButton("Pause")
        self._restart_btn = QPushButton("Restart")
        self._stop_btn = QPushButton("Stop")
        for btn in (self._pause_btn, self._restart_btn, self._stop_btn):
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            buttons.addWidget(btn)
        buttons.addStretch(1)
        self._result_label = QLabel("")
        self._result_label.setWordWrap(True)
        buttons.addWidget(self._result_label, 1)
        layout.addLayout(buttons)

        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._tick)

        self.view.progress.connect(self._on_progress)
        self.view.wrong_key.connect(self._on_wrong)
        self.view.finished.connect(self._on_finished)
        self._pause_btn.clicked.connect(self._toggle_pause)
        self._restart_btn.clicked.connect(self.restart)
        self._stop_btn.clicked.connect(self._stop)

    # -- setup ---------------------------------------------------------
    def start(self, text: str, layout_name: str = "qwerty",
              time_limit_s: float | None = None,
              cursor_style: str = "block", headline: str = "net") -> None:
        self.headline = headline if headline in ("net", "gross") else "net"
        self.session = TypingSession(text, time_limit_s=time_limit_s)
        self._reported = False
        self.view.set_session(self.session)
        self.view.set_cursor_style(cursor_style)
        self.keyboard.set_layout(layout_name)
        self._result_label.setText("")
        self._pause_btn.setText("Pause")
        self._timer.start()
        self._refresh_stats()
        self.view.setFocus()

    def set_palette(self, palette: Palette) -> None:
        self.view.set_palette(palette)
        self.keyboard.set_palette(palette)

    def restart(self) -> None:
        if self.session is None:
            return
        self.session.restart()
        self._reported = False
        self.view.set_session(self.session)
        self._result_label.setText("")
        self._pause_btn.setText("Pause")
        self._timer.start()
        self._refresh_stats()
        self.view.setFocus()

    # -- events --------------------------------------------------------
    def _on_progress(self) -> None:
        self._sound.play("click")
        self._refresh_stats()

    def _on_wrong(self, char: str) -> None:
        self._sound.play("error")
        self.keyboard.flash_wrong(char)

    def _on_finished(self) -> None:
        if self._reported or self.session is None:
            return
        self._reported = True
        self._timer.stop()
        self._sound.play("finish")
        result = self.session.result(completed=True)
        self._show_result(result)
        self.finished.emit(result)

    def _stop(self) -> None:
        if self.session is None or self._reported:
            return
        self.session.finish()
        self._reported = True
        self._timer.stop()
        result = self.session.result(completed=False)
        self._show_result(result)
        self.abandoned.emit(result)

    def _toggle_pause(self) -> None:
        if self.session is None or not self.session.started \
                or self.session.finished:
            return   # nothing to pause yet/anymore; label stays truthful
        if self.session.paused:
            self.session.resume()
            self._pause_btn.setText("Pause")
        else:
            self.session.pause()
            self._pause_btn.setText("Resume")
        self.view.setFocus()
        self._refresh_stats()

    def _tick(self) -> None:
        if self.session is None:
            return
        self._refresh_stats()
        left = self.session.time_left_s()
        if left is not None and left <= 0 and self.session.started \
                and not self._reported:
            self.session.finish()
            self._reported = True
            self._timer.stop()
            self._sound.play("finish")
            result = self.session.result(completed=True)
            self._show_result(result)
            self.finished.emit(result)

    # -- display -------------------------------------------------------
    def _refresh_stats(self) -> None:
        if self.session is None:
            return
        s = self.session
        m = s.metrics()
        shown = m.gross_wpm if self.headline == "gross" else m.net_wpm
        self._wpm.setText(f"{shown:.0f} WPM")
        self._accuracy.setText(f"{m.accuracy:.1f}% accuracy")
        left = s.time_left_s()
        if left is not None:
            self._time.setText(f"{format_duration(left)} left")
        else:
            self._time.setText(format_duration(s.elapsed_s()))
        self._errors.setText(f"{s.error_units} errors")
        self._remaining.setText(f"{s.remaining} characters left")
        self.keyboard.set_next_char(s.current_unit)
        finger = self.keyboard.next_finger_name
        if s.current_unit == " ":
            self._finger.setText("Next: Space — thumbs")
        elif finger:
            self._finger.setText(f"Next: {s.current_unit} — {finger}")
        elif s.current_unit:
            self._finger.setText(f"Next: {s.current_unit}")
        else:
            self._finger.setText("")

    def _show_result(self, result: SessionResult) -> None:
        m = result.metrics
        self._result_label.setText(
            f"Result: {m.net_wpm:.0f} net WPM · {m.gross_wpm:.0f} gross WPM · "
            f"{m.accuracy:.1f}% accuracy · {result.error_keystrokes} errors · "
            f"{result.backspaces} backspaces · {format_duration(result.elapsed_s)}"
        )
        self._refresh_stats()
