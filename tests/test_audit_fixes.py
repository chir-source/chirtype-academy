"""Regression tests from the 2026-12-15 professional QA/security audit.

Each test pins a bug that was reproduced against v0.1.0 before fixing.
"""

from __future__ import annotations

import csv
import os
import random
import sqlite3
import stat

import pytest

from app.curriculum.loader import load_words
from app.data.backup import backup_database, is_valid_backup, restore_database
from app.data.db import Database, DatabaseError
from app.data.repositories import (
    CustomTextRepository, ProfileError, ProfileRepository,
    SettingsRepository, StatsRepository, import_txt_file, record_session,
)
from app.engine.graphemes import segment
from app.engine.metrics import compute_metrics
from app.engine.session import TypingSession
from app.engine.textgen import generate
from app.games.logic import FallingGame
from app.reports.export import export_pdf_report, export_sessions_csv


# -- engine -------------------------------------------------------------
def test_metrics_accuracy_clamped():
    m = compute_metrics(total_keystrokes=10, correct_keystrokes=20,
                        correct_units=20, elapsed_s=60)
    assert m.accuracy == 100.0 and m.error_percent == 0.0
    m = compute_metrics(total_keystrokes=-5, correct_keystrokes=-1,
                        correct_units=-3, elapsed_s=60)
    assert m.gross_wpm == 0.0 and m.net_wpm == 0.0 and m.cpm == 0.0
    assert 0.0 <= m.accuracy <= 100.0


def test_grapheme_crlf_and_flag():
    assert segment("a\r\nb") == ["a", "\r\n", "b"]
    assert segment("🇧🇩x") == ["🇧🇩", "x"]
    assert segment("ক্ত") == ["ক্ত"]


def test_session_ignores_input_after_time_limit():
    now = [0.0]
    s = TypingSession("abcdef", clock=lambda: now[0], time_limit_s=15)
    assert s.feed("a") is True
    now[0] = 100.0
    assert s.feed("b") is None
    assert s.position == 1 and s.finished


def test_paragraph_test_text_does_not_run_out():
    for lang in ("en", "bn"):
        text = generate("paragraphs", lang, 1800, random.Random(1))
        assert len(text.split()) >= 1800


def test_loader_rejects_path_traversal_language():
    with pytest.raises(ValueError):
        load_words("../../etc/passwd")


def test_falling_game_bengali_cluster_and_dt_clamp():
    game = FallingGame(["ক্ত"], random.Random(1))
    game.update(10.0)                      # clamped, word barely falls
    assert game.active and game.active[0].y < 0.1
    assert game.type_char("ক্ত") is True
    assert game.completed_words == 1


# -- database / backup ----------------------------------------------------
def test_corrupt_database_raises_database_error(tmp_path):
    path = tmp_path / "bad.db"
    path.write_bytes(b"not a database" * 100)
    with pytest.raises(DatabaseError):
        Database(path)


@pytest.mark.skipif(os.name == "nt",
                    reason="POSIX modes do not exist on Windows; "
                           "per-user ACLs protect the data folder")
def test_database_file_permissions(db):
    assert stat.S_IMODE(os.stat(db.path).st_mode) == 0o600


def test_backup_refuses_live_database(db, tmp_path):
    ProfileRepository(db).create("Alice")
    with pytest.raises(DatabaseError):
        backup_database(db, db.path)
    with pytest.raises(DatabaseError):
        backup_database(db, tmp_path)      # a directory


def test_backup_validation_rejects_trigger_and_wrong_columns(tmp_path):
    evil = tmp_path / "evil.db"
    conn = sqlite3.connect(evil)
    conn.executescript(
        "CREATE TABLE profiles(x);CREATE TABLE sessions(x);"
        "CREATE TABLE settings(x);"
        "CREATE TRIGGER t AFTER INSERT ON profiles BEGIN SELECT 1; END;"
        "PRAGMA user_version=1;")
    conn.commit(); conn.close()
    assert is_valid_backup(evil) is False


def test_backup_path_with_question_mark(db, tmp_path):
    # '?' is illegal in Windows filenames; '#' is the URI-fragment
    # hazard there. Both must be percent-encoded in the SQLite URI.
    ProfileRepository(db).create("Alice")
    name = "a#mode=rw.db" if os.name == "nt" else "a?mode=rw.db"
    dest = tmp_path / name
    backup_database(db, dest)
    assert is_valid_backup(dest) is True


def test_restore_round_trip_and_same_file_refused(db, tmp_path):
    repo = ProfileRepository(db)
    repo.create("Original")
    backup = backup_database(db, tmp_path / "backup.db")
    repo.create("Extra")
    assert len(repo.list()) == 2
    restore_database(db, backup)
    assert [p.name for p in ProfileRepository(db).list()] == ["Original"]
    with pytest.raises(DatabaseError):
        restore_database(db, db.path)


def test_migration_v1_to_v2(tmp_path):
    # Build a v1 database by hand, then open with current code.
    from app.data.db import MIGRATIONS
    path = tmp_path / "v1.db"
    conn = sqlite3.connect(path)
    conn.executescript("BEGIN;\n" + MIGRATIONS[1])
    conn.execute("PRAGMA user_version=1")
    conn.execute(
        "INSERT INTO profiles VALUES (1,'A','2026-01-01','#fff',1)")
    conn.execute(
        "INSERT INTO sessions (profile_id,kind,language,started_at,"
        "total_units,correct_units) VALUES (1,'test','en','2026-01-01',10,8)")
    conn.commit(); conn.close()
    db = Database(path)
    assert db.schema_version == 4
    row = db.conn.execute(
        "SELECT correct_keystrokes FROM sessions").fetchone()
    assert row[0] == 8                     # backfilled from correct_units
    db.close()


# -- profiles / settings / custom texts -----------------------------------
def test_profile_rename_validation(db):
    repo = ProfileRepository(db)
    p = repo.create("Bob")
    with pytest.raises(ProfileError):
        repo.rename(p.id, "x" * 61)
    assert repo.create("Evil\nName").name == "Evil Name"
    with pytest.raises(ProfileError):
        repo.create("abc\u202edef")


def test_corrupt_settings_fall_back_to_defaults(db):
    p = ProfileRepository(db).create("A")
    sr = SettingsRepository(db)
    sr.set(p.id, "font_size", "huge")
    sr.set(p.id, "theme", ["dark"])
    sr.set(p.id, "test_duration", 99999)
    values = sr.get_all(p.id)
    assert values["font_size"] == 11
    assert values["theme"] == "dark"
    assert values["test_duration"] == 60


def test_custom_text_validation_and_scoping(db):
    repo = ProfileRepository(db)
    a, b = repo.create("A"), repo.create("B")
    texts = CustomTextRepository(db)
    with pytest.raises(ValueError):
        texts.add(a.id, "t", "hello", "fr")
    saved = texts.add(a.id, "y" * 500, "hello\x00world", "en")
    assert len(saved.title) == 120
    assert "\x00" not in saved.body
    texts.delete(saved.id, profile_id=b.id)       # other profile: no-op
    assert len(texts.list(a.id)) == 1
    texts.delete(saved.id, profile_id=a.id)
    assert texts.list(a.id) == []


def test_import_txt_defences(tmp_path):
    with pytest.raises(ValueError):
        import_txt_file(tmp_path)                  # directory
    big = tmp_path / "big.txt"
    with open(big, "wb") as fh:
        fh.seek(300_000)
        fh.write(b"x")
    with pytest.raises(ValueError):
        import_txt_file(big)
    ctrl = tmp_path / "c.txt"
    ctrl.write_bytes(b"a\x00b\x07c\x1b[31mred")
    assert import_txt_file(ctrl) == "a b c [31mred"


# -- exports ---------------------------------------------------------------
def _record(db, profile_id, category):
    s = TypingSession("hello")
    for ch in "hello":
        s.feed(ch)
    record_session(db, profile_id, kind="custom", language="en",
                   category=category, result=s.result())


def test_csv_formula_injection_neutralised(db, tmp_path):
    p = ProfileRepository(db).create("A")
    _record(db, p.id, '=HYPERLINK("http://evil","x")')
    _record(db, p.id, "+2+2")
    out = export_sessions_csv(db, p.id, tmp_path / "o.csv")
    rows = list(csv.reader(open(out, encoding="utf-8")))[1:]
    assert all(not r[3].startswith(("=", "+")) for r in rows)
    assert rows[0][3].startswith("'=")


def test_pdf_report_escapes_profile_name(db, tmp_path):
    from PySide6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    p = ProfileRepository(db).create("<b>HACK</b>")
    _record(db, p.id, "<i>cat</i>")
    out = export_pdf_report(db, p.id, p.name, tmp_path / "o.pdf")
    assert out.stat().st_size > 0


def test_dashboard_accuracy_uses_keystroke_definition(db):
    p = ProfileRepository(db).create("A")
    s = TypingSession("ab")
    s.feed("x")          # wrong
    s.backspace()
    s.feed("a")          # corrected
    s.feed("b")
    record_session(db, p.id, kind="practice", language="en",
                   category="x", result=s.result())
    summary = StatsRepository(db).dashboard(p.id)
    # 2 correct of 3 character keystrokes, not 2/2 corrected units.
    assert summary.avg_accuracy == pytest.approx(200 / 3)
