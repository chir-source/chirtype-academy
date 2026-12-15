import random
from datetime import date

import pytest

from app.data.repositories import (
    ProfileRepository, detect_language, import_txt_file, record_session,
)
from app.engine.adaptive import mastery_met, weak_fingers, weak_units
from app.engine.session import TypingSession
from app.engine.textgen import generate, key_drill, weak_key_drill
from app.games.logic import FallingGame

TODAY = date(2026, 12, 15)


def row(unit, attempts, errors, latency=200, seen="2026-12-15T10:00:00+00:00"):
    return {"unit": unit, "attempts": attempts, "errors": errors,
            "latency_ema_ms": latency, "last_seen_at": seen}


def test_weak_units_finds_planted_weakness():
    rows = [row("a", 100, 2), row("s", 100, 45), row("d", 100, 5),
            row("f", 3, 3)]  # too few attempts: ignored
    weak = weak_units(rows, today=TODAY)
    assert weak[0].unit == "s"
    assert all(w.unit != "f" for w in weak)
    assert weak[0].finger == 2  # left ring


def test_weak_fingers():
    rows = [{"finger": 2, "attempts": 200, "errors": 60},
            {"finger": 5, "attempts": 200, "errors": 4}]
    fingers = weak_fingers(rows)
    assert fingers[0].finger == 2
    assert fingers[0].name == "Left ring"


def test_mastery_gate():
    assert mastery_met(96, 12, level=1)
    assert not mastery_met(94, 60, level=1)   # accuracy first
    assert not mastery_met(99, 20, level=5)   # too slow for professional
    assert mastery_met(99, 45, level=5)


def test_drill_targets_weak_keys():
    text = weak_key_drill(["s"], "en", 40, random.Random(1))
    words = text.split()
    assert sum("s" in w for w in words) >= len(words) * 0.6


def test_textgen_categories_charsets():
    rng = random.Random(7)
    assert set(generate("numbers", "en", 20, rng)) <= set("0123456789 ")
    assert len(generate("common_words", "en", 30, rng).split()) == 30
    bn = generate("common_words", "bn", 20, rng)
    assert any("\u0980" <= ch <= "\u09ff" for ch in bn)
    drill = key_drill(list("asdf"), 60, rng)
    assert set(drill) <= set("asdf ")


# -- games ---------------------------------------------------------------

def test_falling_game_flow():
    game = FallingGame(["cat", "dog"], random.Random(3))
    game.update(0.1)  # spawns first word
    assert game.active
    word = game.target()
    for ch in word.text:
        assert game.type_char(ch) is True
    assert game.completed_words == 1
    assert game.score > 0
    assert game.accuracy == 100.0


def test_falling_game_miss_costs_life():
    game = FallingGame(["cat"], random.Random(3), lives=2)
    game.update(0.1)
    game.active[0].y = 0.999
    game.active[0].speed = 1.0
    game.update(0.1)
    assert game.lives == 1
    assert game.missed_words == 1


def test_falling_game_wrong_key():
    game = FallingGame(["cat"], random.Random(3))
    game.update(0.1)
    assert game.type_char("z") is False
    assert game.accuracy == 0.0


# -- session recording integration ----------------------------------------

def test_record_session_updates_rollups(db):
    profile = ProfileRepository(db).create("Asha")
    session = TypingSession("asdf asdf")
    for ch in "asdf asdf":
        session.feed(ch)
    result = session.result()
    record_session(db, profile.id, kind="lesson", language="en",
                   category="Home row", result=result,
                   lesson_id="en-level1-lesson01", lesson_level=1,
                   local_day=TODAY)
    assert db.conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 1
    daily = db.conn.execute("SELECT * FROM daily_stats").fetchone()
    assert daily["sessions"] == 1 and daily["units_typed"] == 9
    assert db.conn.execute(
        "SELECT attempts FROM key_stats WHERE unit='a'").fetchone()[0] == 2
    assert db.conn.execute(
        "SELECT COUNT(*) FROM finger_stats").fetchone()[0] >= 4
    progress = db.conn.execute("SELECT status FROM lesson_progress").fetchone()
    assert progress["status"] in ("completed", "mastered")


def test_record_test_personal_record_only_when_beaten(db):
    profile = ProfileRepository(db).create("Asha")

    def run(text, seconds):
        clock = [0.0]
        s = TypingSession(text, clock=lambda: clock[0])
        s.feed(text[0])
        clock[0] = seconds
        for ch in text[1:]:
            s.feed(ch)
        return s.result()

    fast = run("a" * 50, 30)    # 20 WPM
    slow = run("a" * 50, 60)    # 10 WPM
    for result in (fast, slow):
        record_session(db, profile.id, kind="test", language="en",
                       category="Common words", result=result,
                       target_duration_s=60, local_day=TODAY)
    record = db.conn.execute("SELECT net_wpm FROM personal_records").fetchone()
    assert record["net_wpm"] == pytest.approx(20.0)


# -- TXT import -------------------------------------------------------------

def test_import_txt_edges(tmp_path):
    path = tmp_path / "note.txt"
    path.write_bytes(b"\xef\xbb\xbfHello\r\nworld\r\n\r\nagain")
    assert import_txt_file(path) == "Hello world again"


def test_import_txt_invalid_utf8_and_size(tmp_path):
    path = tmp_path / "bad.txt"
    path.write_bytes(b"hello \xff\xfe world")
    assert "hello" in import_txt_file(path)  # replaced, not crashed
    big = tmp_path / "big.txt"
    big.write_bytes(b"x" * 200_001)
    with pytest.raises(ValueError):
        import_txt_file(big)


def test_detect_language():
    assert detect_language("আমি বাংলায় লিখি") == "bn"
    assert detect_language("I write in English") == "en"
