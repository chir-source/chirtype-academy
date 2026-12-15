"""Session finish-state regression tests.

User-reported on a real Mint PC (2026-12-15): a 60 s test finished
(0s left, result text at the bottom) but the screen looked stuck —
typing view still showing text with cursor, "945 characters left",
"Next: Space", Pause/Restart/Stop still present, typing silently
dead. Finishing must land in a clear result state everywhere.
"""

import time

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from app.ui.sound import SoundPlayer
from app.ui.widgets.session_runner import SessionRunner

TEXT = ("figure reached order sea mouth still burn lot cow length "
        "low hold nothing watch seem those for method on whole")


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def make_runner(qapp):
    runner = SessionRunner(SoundPlayer())
    runner.resize(1000, 640)
    runner.show()
    qapp.processEvents()
    return runner


def type_text(runner, text):
    for char in text:
        runner.view.keyPressEvent(QKeyEvent(
            QKeyEvent.Type.KeyPress, Qt.Key.Key_A,
            Qt.KeyboardModifier.NoModifier, char))


def assert_result_state(runner):
    assert runner.state == "finished"
    assert runner.is_result_shown()
    assert not runner.view.isVisible()
    assert not runner.keyboard.isVisible()
    assert runner.keyboard._next_char is None
    assert runner._remaining.text() == ""
    assert runner._finger.text() == ""
    assert not runner._pause_btn.isVisible()
    assert not runner._stop_btn.isVisible()
    assert runner._try_again_btn.isVisible()
    assert runner._setup_btn.isVisible()
    assert "WPM" in runner._result_headline.text()


def test_timer_expiry_shows_result_and_records_once(qapp):
    runner = make_runner(qapp)
    results = []
    runner.finished.connect(results.append)
    runner.start(TEXT, time_limit_s=0.3, finish_title="Test complete")
    type_text(runner, "figure reached ")
    time.sleep(0.4)
    runner._tick()
    qapp.processEvents()
    assert len(results) == 1 and results[0].completed
    assert_result_state(runner)
    assert runner._result_title.text() == "Test complete"
    # Extra keys / clicks / ticks must not re-record or revive input.
    pos = runner.session.position
    type_text(runner, "xyz")
    runner._tick()
    runner._stop()
    runner._toggle_pause()
    qapp.processEvents()
    assert len(results) == 1
    assert runner.session.position == pos
    assert_result_state(runner)


def test_text_completion_shows_result(qapp):
    runner = make_runner(qapp)
    results = []
    runner.finished.connect(results.append)
    runner.start("abc def", finish_title="Practice complete")
    type_text(runner, "abc def")
    qapp.processEvents()
    assert len(results) == 1 and results[0].completed
    assert_result_state(runner)
    assert runner._result_cells["accuracy"].text() == "100.0%"


def test_stop_mid_session_shows_stopped_result(qapp):
    runner = make_runner(qapp)
    abandoned, finished = [], []
    runner.abandoned.connect(abandoned.append)
    runner.finished.connect(finished.append)
    runner.start(TEXT)
    type_text(runner, "figure rea")
    runner._stop_btn.click()
    qapp.processEvents()
    assert len(abandoned) == 1 and not abandoned[0].completed
    assert finished == []
    assert_result_state(runner)
    assert runner._result_title.text() == "Stopped early"
    assert "does not count as a personal record" \
        in runner._result_note.text()
    # Input is dead after stop, even though text remains.
    pos = runner.session.position
    type_text(runner, "ched")
    assert runner.session.position == pos


def test_stop_before_typing_returns_to_idle(qapp):
    runner = make_runner(qapp)
    abandoned = []
    runner.abandoned.connect(abandoned.append)
    runner.start(TEXT)
    runner._stop_btn.click()
    qapp.processEvents()
    assert len(abandoned) == 1
    assert runner.state == "idle"
    assert runner.session is None
    assert not runner.is_result_shown()
    assert not runner._pause_btn.isEnabled()


def test_try_again_restarts_fresh(qapp):
    runner = make_runner(qapp)
    runner.start("abc def")
    type_text(runner, "abc def")
    qapp.processEvents()
    assert_result_state(runner)
    runner._try_again_btn.click()   # no page handler: same text
    qapp.processEvents()
    assert runner.state == "running"
    assert runner.view.isVisible()
    assert runner.session.position == 0
    assert not runner.session.finished
    type_text(runner, "abc")
    assert runner.session.position == 3


def test_enter_retries_and_escape_goes_to_setup(qapp):
    runner = make_runner(qapp)
    runner.start("abc")
    type_text(runner, "abc")
    qapp.processEvents()
    runner.keyPressEvent(QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_Return,
        Qt.KeyboardModifier.NoModifier, "\r"))
    qapp.processEvents()
    assert runner.state == "running"
    type_text(runner, "abc")
    qapp.processEvents()
    assert_result_state(runner)
    runner.keyPressEvent(QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape,
        Qt.KeyboardModifier.NoModifier, ""))
    qapp.processEvents()
    assert runner.state == "idle"
    assert runner.session is None


def test_enter_while_typing_does_not_finish(qapp):
    runner = make_runner(qapp)
    runner.start(TEXT)
    type_text(runner, "figure")
    runner.keyPressEvent(QKeyEvent(
        QKeyEvent.Type.KeyPress, Qt.Key.Key_Return,
        Qt.KeyboardModifier.NoModifier, "\r"))
    qapp.processEvents()
    assert runner.state == "running"


def test_continue_button_only_when_label_set(qapp):
    runner = make_runner(qapp)
    continued = []
    runner.continue_requested.connect(lambda: continued.append(1))
    runner.start("abc")
    type_text(runner, "abc")
    qapp.processEvents()
    assert not runner._continue_btn.isVisible()
    runner.set_continue_label("Next exercise (2 of 3)")
    qapp.processEvents()
    assert runner._continue_btn.isVisible()
    assert runner._continue_btn.text() == "Next exercise (2 of 3)"
    runner._continue_btn.click()
    assert continued == [1]
