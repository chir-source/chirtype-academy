"""Reusable typing-session runner: view + keyboard + live stats.

Used by Practice, Lessons, Tests, Accuracy, Custom and some games.
The owning page decides what happens with the finished result.

Finish state (user-reported on Mint, 2026-12-15: "it stuck here"):
when a session ends — timer expiry, text completed, or Stop — the
typing area is replaced by a prominent result panel, input is
disabled, the next-key hint / remaining count / keyboard highlight
are cleared, and Pause/Stop give way to Try again / Continue /
Change settings. Before this, finishing only wrote small text at
the bottom while the view still looked live and typing was silently
dead, so the screen appeared stuck.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QStackedWidget, QVBoxLayout, QWidget,
)

from app.engine.session import SessionResult, TypingSession
from app.ui.pages.dashboard import format_duration
from app.ui.sound import SoundPlayer
from app.ui.theme import Palette
from app.ui.widgets.typing_view import TypingView
from app.ui.widgets.virtual_keyboard import VirtualKeyboard


class SessionRunner(QWidget):
    finished = Signal(object)   # SessionResult (completed / time up)
    abandoned = Signal(object)  # SessionResult (user stopped early)
    retry_requested = Signal()      # "Try again" on the result panel
    setup_requested = Signal()      # "Change settings" on result panel
    continue_requested = Signal()   # e.g. "Next exercise" (Lessons)
    state_changed = Signal(str)     # idle | running | finished

    def __init__(self, sound: SoundPlayer, parent=None):
        super().__init__(parent)
        self._sound = sound
        self.session: TypingSession | None = None
        self._reported = False
        self._state = "idle"        # idle | running | finished
        self._finish_title = "Finished"
        self._continue_label: str | None = None
        self._feedback = ""
        self._feedback_at = -1
        self.headline = "net"   # or "gross" (Settings)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        stats = QHBoxLayout()
        self._stats_widget = QWidget()
        self._stats_widget.setLayout(stats)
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
        layout.addWidget(self._stats_widget)

        self.view = TypingView()   # min height fits 3 lines
        self.result_panel = self._build_result_panel()
        self._stack = QStackedWidget()
        self._stack.addWidget(self.view)
        self._stack.addWidget(self.result_panel)
        layout.addWidget(self._stack, 1)

        self.keyboard = VirtualKeyboard()
        layout.addWidget(self.keyboard)

        buttons = QHBoxLayout()
        self._pause_btn = QPushButton("Pause")
        self._restart_btn = QPushButton("Restart")
        self._stop_btn = QPushButton("Stop")
        for btn in (self._pause_btn, self._restart_btn, self._stop_btn):
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            buttons.addWidget(btn)
        self._try_again_btn = QPushButton("Try again")
        self._try_again_btn.setObjectName("primary")
        self._continue_btn = QPushButton("Continue")
        self._continue_btn.setObjectName("primary")
        self._setup_btn = QPushButton("Change settings")
        for btn in (self._try_again_btn, self._continue_btn,
                    self._setup_btn):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._tick)

        self.view.progress.connect(self._on_progress)
        self.view.wrong_key.connect(self._on_wrong)
        self.view.case_error.connect(self._on_case_error)
        self.view.finished.connect(
            lambda: self._complete(completed=True))
        self._pause_btn.clicked.connect(self._toggle_pause)
        self._restart_btn.clicked.connect(self.restart)
        self._stop_btn.clicked.connect(self._stop)
        self._try_again_btn.clicked.connect(self._try_again)
        self._continue_btn.clicked.connect(
            lambda: self.continue_requested.emit())
        self._setup_btn.clicked.connect(self._to_setup)
        self._apply_state()

    # -- result panel ----------------------------------------------------
    def _build_result_panel(self) -> QWidget:
        """Compact, responsive result panel.

        User-reported on Mint (Learn page, narrow right pane): the old
        4-column caption/value grid overlapped and clipped when the
        pane was ~600 px wide and the panel height was squeezed.
        Now: stat blocks (value over caption) in a 2-column grid
        inside a scroll area, smaller headline, short captions — it
        can scroll instead of ever overlapping."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAccessibleName("Session result")
        panel = QWidget()
        scroll.setWidget(panel)
        box = QVBoxLayout(panel)
        box.setContentsMargins(18, 12, 18, 12)
        box.setSpacing(8)
        box.addStretch(1)

        self._result_title = QLabel("Finished")
        self._result_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_title.setWordWrap(True)
        self._result_title.setStyleSheet(
            "font-size: 20pt; font-weight: 700;")
        box.addWidget(self._result_title)

        self._result_headline = QLabel("")
        self._result_headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_headline.setStyleSheet(
            "font-size: 32pt; font-weight: 800;")
        box.addWidget(self._result_headline)

        grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(10)
        self._result_cells: dict[str, QLabel] = {}
        rows = [("gross", "Gross WPM"), ("accuracy", "Accuracy"),
                ("cpm", "Correct chars/min"), ("errors", "Errors"),
                ("backspaces", "Backspaces"), ("time", "Time"),
                ("keystrokes", "Keystrokes (correct/total)")]
        for i, (key, caption) in enumerate(rows):
            cell = QWidget()
            cell_box = QVBoxLayout(cell)
            cell_box.setContentsMargins(0, 0, 0, 0)
            cell_box.setSpacing(0)
            value = QLabel("")
            value.setAlignment(Qt.AlignmentFlag.AlignCenter)
            value.setStyleSheet("font-size: 15pt; font-weight: 700;")
            cap = QLabel(caption)
            cap.setObjectName("muted")
            cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap.setWordWrap(True)
            cell_box.addWidget(value)
            cell_box.addWidget(cap)
            grid.addWidget(cell, i // 2, i % 2)
            self._result_cells[key] = value
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        grid_wrap = QHBoxLayout()
        grid_wrap.addStretch(1)
        grid_wrap.addLayout(grid, 4)
        grid_wrap.addStretch(1)
        box.addLayout(grid_wrap)

        self._result_note = QLabel("")
        self._result_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._result_note.setWordWrap(True)
        self._result_note.setStyleSheet(
            "font-size: 12pt; font-weight: 700;")
        box.addWidget(self._result_note)

        hint = QLabel("Enter — try again · Esc — change settings")
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(hint)
        box.addStretch(1)
        return scroll

    # -- state ---------------------------------------------------------
    @property
    def state(self) -> str:
        return self._state

    def is_result_shown(self) -> bool:
        return self._state == "finished" \
            and self._stack.currentWidget() is self.result_panel

    def _apply_state(self) -> None:
        running = self._state == "running"
        finished = self._state == "finished"
        self._stack.setCurrentWidget(
            self.result_panel if finished else self.view)
        self._stats_widget.setVisible(not finished)
        # Keyboard + session buttons only while typing: idle pages
        # (e.g. Learn with My Plan) get the height back, and there
        # are no dead-looking controls before a session starts.
        self.keyboard.setVisible(running)
        for btn in (self._pause_btn, self._restart_btn, self._stop_btn):
            btn.setVisible(running)
            btn.setEnabled(running)
        self._try_again_btn.setVisible(finished)
        self._setup_btn.setVisible(finished)
        self._continue_btn.setVisible(
            finished and bool(self._continue_label))
        if self._continue_label:
            self._continue_btn.setText(self._continue_label)
        if finished:
            self.keyboard.set_next_char(None)
            self._finger.setText("")
            self._remaining.setText("")
        self.state_changed.emit(self._state)

    def set_continue_label(self, label: str | None) -> None:
        """Show/hide the Continue button (e.g. Lessons next exercise)."""
        self._continue_label = label
        self._apply_state()

    def set_setup_label(self, label: str) -> None:
        self._setup_btn.setText(label)

    def set_result_note(self, text: str) -> None:
        """Extra line on the result panel (e.g. new personal record)."""
        self._result_note.setText(text)

    # -- setup ---------------------------------------------------------
    def start(self, text: str, layout_name: str = "qwerty",
              time_limit_s: float | None = None,
              cursor_style: str = "block", headline: str = "net",
              finish_title: str = "Finished") -> None:
        self.headline = headline if headline in ("net", "gross") else "net"
        self._finish_title = finish_title
        self._continue_label = None
        self.session = TypingSession(text, time_limit_s=time_limit_s)
        self._reported = False
        self._state = "running"
        self.view.set_session(self.session)
        self.view.set_cursor_style(cursor_style)
        self.keyboard.set_layout(layout_name)
        self._result_note.setText("")
        self._feedback = ""
        self._pause_btn.setText("Pause")
        self._apply_state()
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
        self._state = "running"
        self.view.set_session(self.session)
        self._result_note.setText("")
        self._pause_btn.setText("Pause")
        self._apply_state()
        self._timer.start()
        self._refresh_stats()
        self.view.setFocus()

    def go_idle(self) -> None:
        """Back to setup: no session, placeholder text, controls off."""
        self._timer.stop()
        self.session = None
        self._reported = False
        self._state = "idle"
        self._continue_label = None
        self.view.set_session(None)
        self.keyboard.set_next_char(None)
        self._wpm.setText("0 WPM")
        self._accuracy.setText("100% accuracy")
        self._time.setText("0:00")
        self._errors.setText("0 errors")
        self._remaining.setText("")
        self._finger.setText("")
        self._apply_state()

    # -- result-panel actions --------------------------------------------
    def _try_again(self) -> None:
        if self._state != "finished":
            return
        self.retry_requested.emit()
        # If the owning page did not start a fresh session (same
        # settings, new text), restart the same text ourselves.
        if self._state == "finished":
            self.restart()

    def _to_setup(self) -> None:
        if self._state != "finished":
            return
        self.setup_requested.emit()
        if self._state == "finished":
            self.go_idle()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        # Result-panel shortcuts only: while typing, Enter/Esc belong
        # to the typing view / page, never to these actions.
        if self._state == "finished":
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._try_again()
                event.accept()
                return
            if event.key() == Qt.Key.Key_Escape:
                self._to_setup()
                event.accept()
                return
        super().keyPressEvent(event)

    # -- events --------------------------------------------------------
    def _on_progress(self) -> None:
        if self._state != "running":
            return
        self._sound.play("click")
        self._refresh_stats()

    def _on_case_error(self, expected: str, typed: str) -> None:
        from app.engine.layouts import shift_instruction
        instruction = shift_instruction(
            expected, self.keyboard._layout)
        self._feedback = (
            f"Wrong case: “{expected}” needs {instruction} "
            f"(you typed “{typed}”) — counted as an error")
        self._feedback_at = self.session.position if self.session else -1

    def _on_wrong(self, char: str) -> None:
        if self._state != "running":
            return
        self._sound.play("error")
        self.keyboard.flash_wrong(char)

    def _complete(self, completed: bool) -> None:
        """Single finish path: expiry, completion and Stop all land
        here, exactly once, in the result state."""
        if self._reported or self.session is None \
                or self._state != "running":
            return
        self.session.finish()
        self._reported = True
        self._timer.stop()
        if completed:
            self._sound.play("finish")
        result = self.session.result(completed=completed)
        if not completed and result.total_keystrokes == 0:
            # Stopped before typing anything: nothing to show or save.
            self.abandoned.emit(result)
            self.go_idle()
            return
        self._state = "finished"
        self._show_result(result, completed)
        self._apply_state()
        if completed:
            self.finished.emit(result)
        else:
            self.abandoned.emit(result)
        # Pages may set a note / continue label while recording;
        # re-apply so those buttons appear, then focus Try again so
        # Enter works immediately.
        self._apply_state()
        self._try_again_btn.setFocus()

    def _stop(self) -> None:
        self._complete(completed=False)

    def _toggle_pause(self) -> None:
        if self.session is None or not self.session.started \
                or self.session.finished or self._state != "running":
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
        if self.session is None or self._state != "running":
            return
        self._refresh_stats()
        left = self.session.time_left_s()
        if left is not None and left <= 0 and self.session.started:
            self._complete(completed=True)

    # -- display -------------------------------------------------------
    def _refresh_stats(self) -> None:
        if self.session is None or self._state != "running":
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
        if self._feedback and s.position <= self._feedback_at:
            self._finger.setText(self._feedback)
        elif s.current_unit == " ":
            self._finger.setText("Next: Space — thumbs")
        elif finger:
            instruction = self.keyboard.next_instruction
            suffix = f" — {instruction}" if instruction else f" — {finger}"
            self._finger.setText(f"Next: {s.current_unit}{suffix}")
        elif s.current_unit:
            self._finger.setText(f"Next: {s.current_unit}")
        else:
            self._finger.setText("")

    def _show_result(self, result: SessionResult, completed: bool) -> None:
        m = result.metrics
        self._result_title.setText(
            self._finish_title if completed else "Stopped early")
        headline_wpm = m.gross_wpm if self.headline == "gross" \
            else m.net_wpm
        label = "gross WPM" if self.headline == "gross" else "net WPM"
        self._result_headline.setText(f"{headline_wpm:.0f} {label}")
        cells = self._result_cells
        cells["gross"].setText(f"{m.gross_wpm:.1f}")
        cells["accuracy"].setText(f"{m.accuracy:.1f}%")
        cells["cpm"].setText(f"{m.cpm:.0f}")
        cells["errors"].setText(str(result.error_keystrokes))
        cells["backspaces"].setText(str(result.backspaces))
        cells["time"].setText(format_duration(result.elapsed_s))
        cells["keystrokes"].setText(
            f"{result.correct_keystrokes} / {result.total_keystrokes}")
        if not completed:
            self._result_note.setText(
                "Stopped early — saved as practice time; "
                "does not count as a personal record.")
