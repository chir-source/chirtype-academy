"""Typing-view scrolling regression tests.

User-reported on a real Mint PC (2026-12-15): the practice text was
"fixed at a certain place" — only one line showed, and it was the
previous line, so upcoming words were never visible. Root cause: the
140 px view height fitted one line by the paint formula. These tests
pin that the current line and upcoming text are always visible.
"""

import pytest
from PySide6.QtWidgets import QApplication

from app.engine.session import TypingSession
from app.ui.widgets.typing_view import TypingView

TEXT = " ".join(
    ["nnr were mile tire glt laugh hill board order rtl stand learn "
     "toward"]
    + ["stand learn toward order board hill laugh mile tire were"] * 4)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def make_view(qapp, text=TEXT, width=900, height=176):
    session = TypingSession(text)
    view = TypingView()
    view.resize(width, height)
    view.set_session(session)
    view.show()
    qapp.processEvents()
    return view, session


def test_minimum_height_fits_three_lines(qapp):
    view, _session = make_view(qapp, height=100)
    assert view.height() >= view.minimumHeight()
    first, end, current, max_lines = view.visible_range()
    assert max_lines >= 3
    assert end - first >= 3
    assert first <= current < end


def test_upcoming_text_visible_after_first_line(qapp):
    view, session = make_view(qapp)
    for char in TEXT[:80]:          # past the first wrapped line
        session.feed(char)
    view.update()
    qapp.processEvents()
    first, end, current, _max = view.visible_range()
    assert first <= current < end, "current line must be visible"
    assert current < end - 1, "an upcoming line must be visible"
    visible = view.visible_text()
    assert TEXT[session.position:session.position + 10].split()[0] \
        in visible


def test_view_scrolls_as_typing_advances(qapp):
    view, session = make_view(qapp)
    firsts = []
    for stop in (0, 80, 160, 240):
        while session.position < stop:
            session.feed(TEXT[session.position])
        view.update()
        qapp.processEvents()
        first, end, current, _max = view.visible_range()
        assert first <= current < end
        firsts.append(first)
    assert firsts == sorted(firsts)
    assert firsts[-1] > firsts[0], "view must scroll forward"


def test_current_line_visible_at_end_and_after_backspace(qapp):
    view, session = make_view(qapp)
    for char in TEXT:
        session.feed(char)
    view.update()
    qapp.processEvents()
    first, end, current, _max = view.visible_range()
    assert first <= current < end
    session.restart()
    for char in TEXT[:250]:
        session.feed(char)
    for _ in range(150):
        session.backspace()
    view.update()
    qapp.processEvents()
    first, end, current, _max = view.visible_range()
    assert first <= current < end
    assert current < end - 1


def test_bengali_upcoming_text_visible(qapp):
    text = " ".join(["আমি বাংলায় টাইপ করতে শিখছি প্রতিদিন "
                      "অনুশীলন করি"] * 8)
    view, session = make_view(qapp, text=text)
    for cluster in session.target[:60]:
        session.feed(cluster)
    view.update()
    qapp.processEvents()
    first, end, current, _max = view.visible_range()
    assert first <= current < end - 1
    assert session.current_unit in view.visible_text()


def test_resize_keeps_current_line_visible(qapp):
    view, session = make_view(qapp)
    for char in TEXT[:120]:
        session.feed(char)
    for width, height in ((640, 176), (1200, 300), (900, 176)):
        view.resize(width, height)
        view.update()
        qapp.processEvents()
        first, end, current, _max = view.visible_range()
        assert first <= current < end
        assert current < end - 1
