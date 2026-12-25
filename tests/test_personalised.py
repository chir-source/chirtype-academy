"""v0.2.0: personalised plan, finger guide, result-panel layout."""

from __future__ import annotations

import random
import sys
from datetime import date, timedelta

import pytest

from app.engine.adaptive import weak_fingers, weak_units
from app.engine.finger_guide import (
    GuideAnimator, keys_for_finger, sequence_steps, step_for,
)
from app.engine.layouts import finger_for_char
from app.engine.plan import build_plan, difficulty_for, weak_key_trend
from app.engine.textgen import personalised_text

LESSONS = [
    {"id": "l1", "title": "Home row: left hand", "level": 1},
    {"id": "l2", "title": "Home row: right hand", "level": 1},
    {"id": "l3", "title": "Home row: both hands", "level": 1},
]


def _weak_rows():
    # Planted weakness: 's' (left ring) and 'k' (right middle).
    return [
        {"unit": "s", "attempts": 100, "errors": 33,
         "latency_ema_ms": 600, "last_seen_at": None},
        {"unit": "k", "attempts": 80, "errors": 20,
         "latency_ema_ms": 500, "last_seen_at": None},
        {"unit": "a", "attempts": 100, "errors": 2,
         "latency_ema_ms": 300, "last_seen_at": None},
        {"unit": "d", "attempts": 100, "errors": 1,
         "latency_ema_ms": 280, "last_seen_at": None},
    ]


def test_plan_targets_planted_weak_keys_with_reason():
    weak = weak_units(_weak_rows())
    fingers = weak_fingers([
        {"finger": 2, "attempts": 100, "errors": 33,
         "latency_ema_ms": 600, "last_seen_at": None}])
    plan = build_plan(weak=weak, weak_finger_list=fingers,
                      lessons=LESSONS, statuses={"l1": "mastered"},
                      session_count=12, avg_accuracy=93.0)
    drill = plan.items[0]
    assert drill.kind == "weak_drill"
    assert drill.weak_units[0] == "s"
    assert "33% errors" in drill.reason
    assert "left ring" in drill.reason
    lesson_item = plan.items[1]
    assert lesson_item.lesson_id == "l2"      # first unmastered
    assert plan.items[2].kind == "test"       # steady difficulty
    assert plan.total_minutes > 0


def test_plan_new_user_honest_starter():
    plan = build_plan(lessons=LESSONS, statuses={}, session_count=0)
    kinds = [i.kind for i in plan.items]
    assert kinds == ["guide", "lesson", "accuracy"]
    assert "weak" not in " ".join(i.reason.lower() for i in plan.items
                                  if i.kind == "lesson")
    assert plan.items[1].lesson_id == "l1"


def test_plan_difficulty_adjusts_and_completion():
    assert difficulty_for(85.0)[0] == "accuracy_first"
    assert difficulty_for(98.0)[0] == "speed_push"
    assert difficulty_for(93.0)[0] == "steady"
    assert difficulty_for(None)[0] == "steady"
    weak = weak_units(_weak_rows())
    plan = build_plan(weak=weak, lessons=LESSONS,
                      statuses={"l1": "completed"},
                      session_count=5, recent_accuracy=85.0,
                      done_kinds_today={"plan_weak"},
                      done_lesson_ids_today={"l1"})
    assert plan.difficulty == "accuracy_first"
    assert plan.items[0].done_today is True
    assert plan.items[1].lesson_id == "l2"  # completed l1 moves on
    assert plan.items[1].done_today is False
    assert plan.items[2].kind == "accuracy"
    assert plan.done_count == 1


def test_personalised_text_respects_taught_keys_and_weights_weak():
    allowed = [" ", "a", "s", "d", "f"]
    text = personalised_text(allowed, ["s"], word_count=60,
                             rng=random.Random(7))
    assert set(text) <= set(allowed)
    letters = text.replace(" ", "")
    assert letters.count("s") / len(letters) > 0.3   # over-represented
    # Weak key not yet taught must never appear.
    text2 = personalised_text(allowed, ["k", "s"], word_count=40,
                              rng=random.Random(7))
    assert "k" not in text2


def test_weak_key_trend_improving():
    today = date(2026, 12, 15)
    rows = []
    for offset in range(7):       # recent week: 10% errors
        rows.append({"unit": "s", "day": today - timedelta(days=offset),
                     "attempts": 20, "errors": 2})
    for offset in range(7, 14):   # prior week: 40% errors
        rows.append({"unit": "s", "day": today - timedelta(days=offset),
                     "attempts": 20, "errors": 8})
    trend = weak_key_trend(rows, today)
    assert trend["s"]["delta"] == pytest.approx(-0.3)
    assert weak_key_trend(rows[:3], today) == {}   # not enough evidence


def test_finger_mapping_qwerty():
    assert finger_for_char("a") == 1 and finger_for_char("s") == 2
    assert finger_for_char("d") == 3 and finger_for_char("f") == 4
    assert finger_for_char("j") == 5 and finger_for_char("k") == 6
    assert finger_for_char("l") == 7 and finger_for_char(";") == 8
    assert finger_for_char("q") == 1 and finger_for_char("p") == 8
    assert "s" in keys_for_finger(2) and "w" in keys_for_finger(2)
    step = step_for("f")
    assert step.finger_name == "Left index" and "bump" in step.note
    assert step_for(" ").finger_name == "Thumbs"


def test_guide_animator_state_machine():
    steps = sequence_steps("home_row")
    assert [s.char for s in steps[:4]] == ["a", "s", "d", "f"]
    anim = GuideAnimator()
    anim.load(steps)
    assert anim.current is None and not anim.playing
    assert anim.play().char == "a" and anim.playing
    assert anim.advance().char == "s"
    anim.pause()
    assert not anim.playing
    assert anim.step_back().char == "a"
    anim.stop()
    assert anim.current is None
    # Non-looping finish.
    anim.loop = False
    anim.play()
    for _ in range(len(steps)):
        last = anim.advance()
    assert last is None and anim.finished and not anim.playing
    anim.set_speed(2.0)
    assert anim.interval_ms == 325
    anim.set_speed(99)
    assert anim.speed == 3.0


def test_db_v3_key_daily_stats(db):
    from app.data.repositories import (
        ProfileRepository, StatisticsQueries, record_session,
    )
    from app.engine.session import TypingSession
    assert db.schema_version == 4
    profile = ProfileRepository(db).create("Trend")
    session = TypingSession("sss aaa")
    for ch in "ssa aaa":      # s missed twice
        session.feed(ch)
    result = session.result(completed=True)
    record_session(db, profile.id, kind="drill", language="en",
                   category="x", result=result)
    rows = StatisticsQueries(db).key_daily_rows(profile.id, "en")
    by_unit = {r["unit"]: r for r in rows}
    assert by_unit["s"]["attempts"] >= 3
    assert by_unit["s"]["errors"] >= 1
    today = StatisticsQueries(db).sessions_today(profile.id)
    assert len(today) == 1 and today[0]["kind"] == "drill"


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


def test_result_panel_no_overlap_narrow(qapp):
    """Regression: Learn-pane result grid overlapped/clipped (Mint)."""
    from app.ui.sound import SoundPlayer
    from app.ui.widgets.session_runner import SessionRunner
    runner = SessionRunner(SoundPlayer())
    runner.resize(600, 420)          # narrow Learn right pane
    runner.show()
    qapp.processEvents()
    runner.start("asdf fdsa", finish_title="Exercise complete")
    for ch in "asdf fdsa":
        runner.session.feed(ch)
    runner._complete(completed=True)
    qapp.processEvents()
    assert runner.is_result_shown()
    panel = runner.result_panel
    cells = list(runner._result_cells.values())
    rects = []
    for label in cells:
        top_left = label.mapTo(panel, label.rect().topLeft())
        from PySide6.QtCore import QRect
        rects.append(QRect(top_left, label.size()))
        assert label.width() >= label.sizeHint().width() - 2
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert not a.intersects(b), f"result cells overlap: {a} {b}"
    assert runner._result_cells["keystrokes"].text() == "9 / 9"


def test_learn_start_button_hidden_during_result(qapp, db):
    from app.data.repositories import ProfileRepository, SettingsRepository
    from app.ui.context import PageContext
    from app.ui.pages.learn import LearnPage
    from app.ui.sound import SoundPlayer
    from app.ui.theme import palette_for
    profile = ProfileRepository(db).create("Learner")
    ctx = PageContext(
        db=db, sound=SoundPlayer(), profile_id=lambda: profile.id,
        settings=SettingsRepository(db),
        palette=lambda: palette_for("dark"))
    page = LearnPage(ctx)
    page.resize(1000, 720)
    page.refresh()
    page.show()
    qapp.processEvents()
    assert page._start.isVisible()
    assert page._plan_card.isVisible()
    page._start_exercise()
    qapp.processEvents()
    assert not page._start.isVisible()       # no duplicate action
    assert not page._plan_card.isVisible()
    # Finish the exercise by feeding its exact text.
    text = "".join(page.runner.session.target)
    for ch in text:
        page.runner.session.feed(ch)
    page.runner._complete(completed=True)
    qapp.processEvents()
    assert page.runner.is_result_shown()
    assert not page._start.isVisible()
    page.runner._to_setup()
    qapp.processEvents()
    assert page._start.isVisible()
    assert page._plan_card.isVisible()
