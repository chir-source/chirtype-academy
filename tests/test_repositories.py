from datetime import date, timedelta

import pytest

from app.data.repositories import (
    ProfileError, ProfileRepository, SettingsRepository, StatsRepository,
    compute_streak,
)

TODAY = date(2026, 12, 15)  # a Tuesday


# -- profiles ----------------------------------------------------------

def test_first_profile_becomes_default(db):
    profiles = ProfileRepository(db)
    asha = profiles.create("Asha")
    rahim = profiles.create("Rahim")
    assert asha.is_default and not rahim.is_default
    assert profiles.default_profile().id == asha.id


def test_duplicate_name_rejected_case_insensitively(db):
    profiles = ProfileRepository(db)
    profiles.create("Asha")
    with pytest.raises(ProfileError):
        profiles.create("asha")
    with pytest.raises(ProfileError):
        profiles.create("   ")


def test_rename_and_set_default(db):
    profiles = ProfileRepository(db)
    asha = profiles.create("Asha")
    rahim = profiles.create("Rahim")
    profiles.rename(rahim.id, "Rahim Uddin")
    profiles.set_default(rahim.id)
    assert profiles.get(rahim.id).name == "Rahim Uddin"
    assert profiles.default_profile().id == rahim.id
    assert not profiles.get(asha.id).is_default


def test_delete_cascades_and_promotes_default(db):
    profiles = ProfileRepository(db)
    asha = profiles.create("Asha")
    rahim = profiles.create("Rahim")
    db.conn.execute(
        "INSERT INTO settings (profile_id, key, value) VALUES (?, 'theme', '\"dark\"')",
        (asha.id,))
    db.conn.execute(
        "INSERT INTO sessions (profile_id, kind, language, started_at)"
        " VALUES (?, 'practice', 'en', '2026-12-15T10:00:00+00:00')", (asha.id,))
    db.conn.commit()
    profiles.delete(asha.id)
    assert profiles.get(asha.id) is None
    assert db.conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0
    assert db.conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
    assert profiles.default_profile().id == rahim.id


def test_last_profile_cannot_be_deleted(db):
    profiles = ProfileRepository(db)
    only = profiles.create("Only")
    with pytest.raises(ProfileError):
        profiles.delete(only.id)


# -- settings ----------------------------------------------------------

def test_settings_defaults_and_round_trip(db):
    profile = ProfileRepository(db).create("Asha")
    settings = SettingsRepository(db)
    values = settings.get_all(profile.id)
    assert values["theme"] == "dark" and values["font_size"] == 11
    settings.set(profile.id, "theme", "light")
    settings.set_many(profile.id, {"font_size": 13, "sound_on": True})
    values = settings.get_all(profile.id)
    assert values["theme"] == "light"
    assert values["font_size"] == 13
    assert values["sound_on"] is True
    assert settings.get(profile.id, "cursor_style") == "block"


def test_settings_are_per_profile(db):
    profiles = ProfileRepository(db)
    a, b = profiles.create("A"), profiles.create("B")
    settings = SettingsRepository(db)
    settings.set(a.id, "theme", "light")
    assert settings.get(b.id, "theme") == "dark"


# -- streak ------------------------------------------------------------

def test_streak_ending_today():
    days = {TODAY, TODAY - timedelta(days=1), TODAY - timedelta(days=2)}
    assert compute_streak(days, TODAY) == 3


def test_streak_alive_when_today_not_yet_active():
    days = {TODAY - timedelta(days=1), TODAY - timedelta(days=2)}
    assert compute_streak(days, TODAY) == 2


def test_streak_broken_by_gap():
    days = {TODAY, TODAY - timedelta(days=2), TODAY - timedelta(days=3)}
    assert compute_streak(days, TODAY) == 1
    assert compute_streak(set(), TODAY) == 0
    assert compute_streak({TODAY - timedelta(days=5)}, TODAY) == 0


# -- dashboard aggregates ----------------------------------------------

def seed_session(db, profile_id, *, started_at, duration_s=60, total=250,
                 correct=240, net_wpm=48.0, accuracy=96.0, completed=1,
                 kind="test", category="60 seconds"):
    db.conn.execute(
        "INSERT INTO sessions (profile_id, kind, language, category, started_at,"
        " duration_s, total_units, correct_units, error_units, backspaces,"
        " gross_wpm, net_wpm, accuracy, completed, correct_keystrokes)"
        " VALUES (?, ?, 'en', ?, ?, ?, ?, ?, ?, 2, ?, ?, ?, ?, ?)",
        (profile_id, kind, category, started_at, duration_s, total, correct,
         total - correct, net_wpm + 2, net_wpm, accuracy, completed, correct))
    db.conn.commit()


def seed_day(db, profile_id, day, practice_s, units=250, correct=240):
    db.conn.execute(
        "INSERT INTO daily_stats (profile_id, language, day, practice_s,"
        " sessions, units_typed, correct_units, best_net_wpm)"
        " VALUES (?, 'en', ?, ?, 1, ?, ?, 48)",
        (profile_id, day.isoformat(), practice_s, units, correct))
    db.conn.commit()


def test_dashboard_empty_profile_is_honest(db):
    profile = ProfileRepository(db).create("New Learner")
    s = StatsRepository(db).dashboard(profile.id, today=TODAY)
    assert s.total_practice_s == 0
    assert s.current_wpm is None and s.best_wpm is None
    assert s.avg_accuracy is None
    assert s.total_words == 0 and s.lessons_completed == 0
    assert s.current_level == 1 and s.streak_days == 0
    assert s.weekly_minutes == [0.0] * 7
    assert s.recent_sessions == [] and s.session_count == 0
    assert "Welcome" in s.recommendation


def test_dashboard_aggregates_known_answers(db):
    profile = ProfileRepository(db).create("Asha")
    # Two completed sessions + one unfinished (counts time, not records).
    seed_session(db, profile.id, started_at="2026-12-14T10:00:00+00:00",
                 duration_s=60, total=250, correct=240, net_wpm=48.0)
    seed_session(db, profile.id, started_at="2026-12-15T10:00:00+00:00",
                 duration_s=120, total=600, correct=570, net_wpm=57.0)
    seed_session(db, profile.id, started_at="2026-12-15T11:00:00+00:00",
                 duration_s=30, total=100, correct=80, net_wpm=99.0,
                 completed=0)
    seed_day(db, profile.id, TODAY, 900)                       # 15 min
    seed_day(db, profile.id, TODAY - timedelta(days=1), 600)   # 10 min
    seed_day(db, profile.id, TODAY - timedelta(days=8), 1800)  # last week
    db.conn.execute(
        "INSERT INTO lesson_progress (profile_id, lesson_id, status)"
        " VALUES (?, 'en-level1-lesson01', 'mastered'),"
        "        (?, 'en-level2-lesson01', 'completed'),"
        "        (?, 'en-level2-lesson02', 'in_progress')",
        (profile.id, profile.id, profile.id))
    db.conn.commit()

    s = StatsRepository(db).dashboard(profile.id, today=TODAY)
    assert s.total_practice_s == 210
    assert s.current_wpm == 57.0          # latest completed, not the 99 unfinished
    assert s.best_wpm == 57.0
    assert s.avg_accuracy == pytest.approx(100 * 890 / 950)
    assert s.total_words == pytest.approx(950 / 5)
    assert s.lessons_completed == 2
    assert s.current_level == 1           # highest mastered is level 1
    assert s.streak_days == 2
    assert s.weekly_minutes[-1] == 15.0 and s.weekly_minutes[-2] == 10.0
    assert s.this_week_s == 1500 and s.last_week_s == 1800
    assert s.session_count == 3
    assert [r.net_wpm for r in s.recent_sessions] == [99.0, 57.0, 48.0]


def test_dashboard_recommendation_low_accuracy(db):
    profile = ProfileRepository(db).create("Asha")
    seed_session(db, profile.id, started_at="2026-12-15T10:00:00+00:00",
                 total=200, correct=160, net_wpm=32.0, accuracy=80.0)
    s = StatsRepository(db).dashboard(profile.id, today=TODAY)
    assert "accuracy" in s.recommendation.lower()
