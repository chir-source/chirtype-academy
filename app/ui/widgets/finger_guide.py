"""Finger-key mapping guide with animated demonstration.

Clear visual teaching: colour legend for every finger, home-row
anchors (F/J bumps), click any key to see its finger, and an animated
sequence that pulses each key in its finger colour while naming the
finger. Reduced-motion setting disables pulsing (manual stepping).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QVBoxLayout, QWidget,
)

from app.engine.finger_guide import (
    SEQUENCES, GuideAnimator, keys_for_finger, sequence_steps, step_for,
)
from app.engine.layouts import FINGER_COLOURS, FINGER_NAMES
from app.ui.theme import Palette
from app.ui.widgets.virtual_keyboard import VirtualKeyboard


class FingerGuideDialog(QDialog):
    def __init__(self, palette: Palette, layout: str = "qwerty",
                 reduce_motion: bool = False, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Finger guide — which finger presses which key")
        self.setMinimumSize(880, 560)
        self._layout = layout
        self._reduce_motion = reduce_motion
        self.animator = GuideAnimator()

        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 18)
        box.setSpacing(12)

        title = QLabel("Rest your fingers on the home row: "
                       "A S D F (left) · J K L ; (right)")
        title.setObjectName("sectionTitle")
        title.setWordWrap(True)
        box.addWidget(title)
        intro = QLabel(
            "Feel the small bumps on <b>F</b> and <b>J</b> — your index "
            "fingers live there. Every key belongs to one finger "
            "(colour below). Reach to press, then always return home. "
            "Thumbs press Space. Click any key to inspect it.")
        intro.setWordWrap(True)
        intro.setObjectName("muted")
        box.addWidget(intro)

        # Colour legend: both hands, every finger named.
        legend = QGridLayout()
        legend.setSpacing(6)
        for col, finger in enumerate(range(1, 9)):
            dot = QLabel("●")
            dot.setStyleSheet(
                f"color: {FINGER_COLOURS[finger]}; font-size: 14pt;")
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name = QLabel(FINGER_NAMES[finger])
            name.setAlignment(Qt.AlignmentFlag.AlignCenter)
            legend.addWidget(dot, 0, col)
            legend.addWidget(name, 1, col)
            legend.setColumnStretch(col, 1)
        box.addLayout(legend)

        self.keyboard = VirtualKeyboard()
        self.keyboard.set_layout(layout)
        self.keyboard.set_palette(palette)
        self.keyboard.set_finger_labels(True)
        self.keyboard.setMinimumHeight(190)
        box.addWidget(self.keyboard)

        self._info = QLabel(
            "Press Play and watch each key light up in its finger colour, "
            "or click a key.")
        self._info.setWordWrap(True)
        self._info.setStyleSheet("font-size: 13pt; font-weight: 700;")
        self._info.setMinimumHeight(34)
        box.addWidget(self._info)

        controls = QHBoxLayout()
        self._sequence = QComboBox()
        for key, (label, _text) in SEQUENCES.items():
            self._sequence.addItem(label, key)
        self._play_btn = QPushButton("▶ Play")
        self._play_btn.setObjectName("primary")
        self._pause_btn = QPushButton("Pause")
        self._stop_btn = QPushButton("Stop")
        self._back_btn = QPushButton("◀ Step")
        self._next_btn = QPushButton("Step ▶")
        self._speed = QComboBox()
        for label, value in (("Slow", 0.5), ("Normal", 1.0), ("Fast", 2.0)):
            self._speed.addItem(label, value)
        self._speed.setCurrentIndex(1)
        self._sequence.setMaximumWidth(200)
        self._sequence.setMinimumContentsLength(14)
        self._speed.setMaximumWidth(90)
        self._speed.setMinimumContentsLength(6)
        self._labels = QCheckBox("Finger names")
        self._labels.setChecked(True)
        for widget in (self._sequence, self._play_btn, self._pause_btn,
                       self._stop_btn, self._back_btn, self._next_btn):
            controls.addWidget(widget)
        controls.addStretch(1)
        box.addLayout(controls)
        controls2 = QHBoxLayout()
        controls2.addWidget(QLabel("Speed"))
        controls2.addWidget(self._speed)
        controls2.addWidget(self._labels)
        controls2.addStretch(1)
        close_btn = QPushButton("Close")
        controls2.addWidget(close_btn)
        box.addLayout(controls2)

        if layout != "qwerty":
            note = QLabel(
                "Bengali fixed-layout (Probhat) guidance shown. With a "
                "phonetic input method (OpenBangla) there is no fixed "
                "key map, so finger guidance is best-effort.")
            note.setObjectName("muted")
            note.setWordWrap(True)
            box.addWidget(note)

        self._step_timer = QTimer(self)
        self._step_timer.timeout.connect(self._on_tick)
        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(50)
        self._pulse_timer.timeout.connect(self._on_pulse)
        self._pulse_phase = 0.0

        self._sequence.currentIndexChanged.connect(
            lambda _i: self._load_sequence())
        self._play_btn.clicked.connect(self.play)
        self._pause_btn.clicked.connect(self.pause)
        self._stop_btn.clicked.connect(self.stop)
        self._next_btn.clicked.connect(self.step_next)
        self._back_btn.clicked.connect(self.step_back)
        self._speed.currentIndexChanged.connect(
            lambda _i: self._apply_speed())
        self._labels.toggled.connect(self.keyboard.set_finger_labels)
        self.keyboard.key_clicked.connect(self.inspect_key)
        close_btn.clicked.connect(self.accept)
        self._load_sequence()

    # ------------------------------------------------------------------
    def _load_sequence(self) -> None:
        self.stop()
        self.animator.load(sequence_steps(
            str(self._sequence.currentData()), self._layout))

    def _apply_speed(self) -> None:
        self.animator.set_speed(float(self._speed.currentData()))
        if self._step_timer.isActive():
            self._step_timer.setInterval(self.animator.interval_ms)

    def _show_step(self, step) -> None:
        if step is None:
            self._info.setText("Sequence finished — press Play to watch again.")
            self.keyboard.set_next_char(None)
            self.keyboard.set_pulse(None)
            return
        self._info.setText(step.note)
        self.keyboard.set_next_char(step.char)
        self.keyboard.set_selected(step.char)
        self._pulse_phase = 0.0
        if self._reduce_motion:
            self.keyboard.set_pulse(None)
        else:
            self.keyboard.set_pulse(step.char, 0.0)

    def play(self) -> None:
        step = self.animator.play()
        self._show_step(step)
        self._step_timer.setInterval(self.animator.interval_ms)
        self._step_timer.start()
        if not self._reduce_motion:
            self._pulse_timer.start()

    def pause(self) -> None:
        self.animator.pause()
        self._step_timer.stop()
        self._pulse_timer.stop()
        self.keyboard.set_pulse(None)

    def stop(self) -> None:
        self.animator.stop()
        self._step_timer.stop()
        self._pulse_timer.stop()
        self.keyboard.set_next_char(None)
        self.keyboard.set_pulse(None)
        self.keyboard.set_selected(None)

    def step_next(self) -> None:
        self.pause()
        self._show_step(self.animator.advance())

    def step_back(self) -> None:
        self.pause()
        self._show_step(self.animator.step_back())

    def _on_tick(self) -> None:
        if not self.animator.playing:
            self._step_timer.stop()
            return
        self._show_step(self.animator.advance())

    def _on_pulse(self) -> None:
        step = self.animator.current
        if step is None or self._reduce_motion:
            self._pulse_timer.stop()
            return
        self._pulse_phase = (self._pulse_phase + 0.09) % 1.0
        self.keyboard.set_pulse(step.char, self._pulse_phase)

    def inspect_key(self, char: str) -> None:
        self.pause()
        step = step_for(char, self._layout)
        if step.finger is not None:
            keys = " ".join(keys_for_finger(step.finger, self._layout))
            self._info.setText(
                f"{step.note}  All {step.finger_name.lower()} keys: {keys}")
        else:
            self._info.setText(step.note)
        self.keyboard.set_selected(char)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.stop()
        super().closeEvent(event)
