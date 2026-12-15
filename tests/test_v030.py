"""v0.3.0: colour themes + 30/45/60-day schedule."""

import sqlite3
from datetime import date, timedelta

import pytest
from PySide6.QtWidgets import QApplication, QLabel

from app.curriculum.loader import load_lessons
from app.data.backup import is_valid_backup, reset_progress
from app.data.db import SCHEMA_VERSION, Database
from app.data.repositories import ProfileRepository, SettingsRepository
from app.data.schedule_repository import ScheduleRepository
from app.engine.schedule import (
    day_status, generate_schedule, schedule_progress,
)
from app.ui.main_window import PAGE_NAMES, MainWindow
from app.ui.theme import PALETTES, contrast_ratio, palette_for, stylesheet


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _lessons(language):
    return [{"id": l.id, "title": l.title, "level": l.level}
            for l in load_lessons(language)]


# ---------------------------------------------------------------- themes
def test_six_named_themes_keep_dark_light():
    assert set(PALETTES) == {"dark", "light", "ocean", "forest",
                             "sunset", "violet"}
    assert palette_for("dark").bg == "#16181d"     # unchanged
    assert palette_for("light").bg == "#f4f5f7"    # unchanged
    assert palette_for("nonsense").name == "dark"  # safe fallback
    for palette in PALETTES.values():
        assert palette.label and palette.description
        assert len(palette.card_tints) >= 6
        assert len(palette.phase_tints) == 5
        assert len(set(palette.card_tints)) == len(palette.card_tints)


@pytest.mark.parametrize("name", sorted(PALETTES))
def test_theme_contrast_is_readable(name):
    p = PALETTES[name]
    pairs = [
        (p.text, p.bg), (p.text, p.surface), (p.text, p.surface_alt),
        (p.muted, p.bg), (p.muted, p.surface), (p.muted, p.surface_alt),
        (p.accent_text, p.accent), (p.accent_text, p.accent2),
        (p.sidebar_text, p.sidebar_bg), (p.sidebar_text, p.sidebar_end),
        (p.text, p.sidebar_selected),
        (p.danger, p.bg), (p.danger, p.surface),
        (p.success, p.surface), (p.warning, p.surface),
    ]
    pairs += [(p.text, t) for t in p.card_tints]
    pairs += [(p.muted, t) for t in p.card_tints]
    pairs += [(p.text, t) for t in p.phase_tints]
    for fg, bg in pairs:
        assert contrast_ratio(fg, bg) >= 4.5, (name, fg, bg)


def test_stylesheet_has_gradients_tints_and_phases():
    for palette in PALETTES.values():
        css = stylesheet(palette, 11)
        assert "qlineargradient" in css
        assert 'statCard[tint="0"]' in css
        assert 'phaseCard[phase="4"]' in css
        assert "QProgressBar::chunk" in css
        assert palette.accent in css and palette.accent2 in css


def test_theme_choice_persists_per_profile(db, qapp):
    profiles = ProfileRepository(db)
    a = profiles.create("Asha")
    b = profiles.create("Rahim")
    settings = SettingsRepository(db)
    settings.set(a.id, "theme", "ocean")
    assert settings.get(a.id, "theme") == "ocean"
    assert settings.get(b.id, "theme") == "dark"
    # Corrupt theme value falls back, never crashes.
    db.conn.execute(
        "INSERT INTO settings (profile_id, key, value) VALUES (?, 'theme', ?)"
        " ON CONFLICT(profile_id, key) DO UPDATE SET value=excluded.value",
        (b.id, '"hotpink"'))
    db.conn.commit()
    assert settings.get(b.id, "theme") == "dark"


# ---------------------------------------------------------------- engine
@pytest.mark.parametrize("length", [30, 45, 60])
@pytest.mark.parametrize("language", ["en", "bn"])
def test_schedule_exact_days_lessons_rest(length, language):
    start = date(2026, 12, 20)  # crosses month + year boundary
    days = generate_schedule(
        length_days=length, language=language, start_date=start,
        daily_minutes=15, lessons=_lessons(language))
    assert len(days) == length
    assert [d.day_number for d in days] == list(range(1, length + 1))
    assert days[0].day_date == start
    assert days[-1].day_date == start + timedelta(days=length - 1)
    assert len({d.day_date for d in days}) == length
    # Rest every 7th day, never the final day.
    for day in days:
        assert day.is_rest == (day.day_number % 7 == 0
                               and day.day_number < length)
    assert not days[-1].is_rest
    # Every curriculum lesson appears at least once; references valid.
    valid_ids = {l["id"] for l in _lessons(language)}
    seen = [lid for d in days for lid in d.lesson_ids]
    assert set(seen) == valid_ids
    # Concrete tasks + targets on every day.
    for day in days:
        assert day.tasks and day.title and day.phase_name
        assert 85 <= day.target_accuracy <= 98
        assert 0 < day.target_wpm_low < day.target_wpm_high
        if not day.is_rest:
            kinds = {t.kind for t in day.tasks}
            assert "lesson" in kinds and "drill" in kinds
            assert day.minutes >= 10
    # Final day is the exam-style test.
    final_tests = [t for t in days[-1].tasks if t.kind == "test"]
    assert final_tests and final_tests[0].test_seconds == 300
    # Phases progress in order.
    phases = [d.phase_index for d in days]
    assert phases == sorted(phases) and phases[0] == 0 and phases[-1] == 4


def test_schedule_is_deterministic_and_validates():
    kwargs = dict(length_days=30, language="en",
                  start_date=date(2027, 1, 31), daily_minutes=20,
                  lessons=_lessons("en"))
    assert generate_schedule(**kwargs) == generate_schedule(**kwargs)
    for bad in ({"length_days": 31}, {"language": "fr"},
                {"daily_minutes": 0}, {"daily_minutes": 500},
                {"daily_minutes": True}, {"lessons": []}):
        with pytest.raises(ValueError):
            generate_schedule(**{**kwargs, **bad})


def test_schedule_progress_catchup_and_streak():
    days = generate_schedule(
        length_days=30, language="en", start_date=date(2026, 12, 1),
        daily_minutes=15, lessons=_lessons("en"))
    today = date(2026, 12, 10)  # day 10
    progress = schedule_progress(days, {1, 2, 3, 8, 9}, today)
    assert progress.completed_days == 5
    assert progress.percent == round(100 * 5 / 30)
    assert [d.day_number for d in progress.overdue] == [4, 5, 6, 7]
    assert progress.next_up.day_number == 4       # catch-up first
    assert progress.today.day_number == 10
    assert progress.streak == 2                   # days 8,9; today open
    assert not progress.finished
    done_all = schedule_progress(days, set(range(1, 31)), today)
    assert done_all.finished and done_all.percent == 100
    assert day_status(days[0], {1}, today) == "done"
    assert day_status(days[9], set(), today) == "today"
    assert day_status(days[10], set(), today) == "upcoming"


# ---------------------------------------------------------------- storage
def test_schedule_repository_roundtrip_and_restart(db):
    profile = ProfileRepository(db).create("Asha")
    repo = ScheduleRepository(db)
    assert repo.active_plan(profile.id) is None
    plan = repo.create_plan(
        profile.id, language="en", length_days=30,
        start_date=date(2026, 12, 15), daily_minutes=15)
    repo.set_day_complete(plan, 1, True)
    repo.set_day_complete(plan, 2, True)
    repo.set_day_complete(plan, 2, False)
    assert repo.completions(plan.id) == {1}
    # Restart with a different length keeps lesson progress untouched.
    db.conn.execute(
        "INSERT INTO lesson_progress (profile_id, lesson_id, status) "
        "VALUES (?, 'en-level1-lesson01', 'completed')", (profile.id,))
    db.conn.commit()
    new_plan = repo.create_plan(
        profile.id, language="en", length_days=60,
        start_date=date(2026, 12, 16), daily_minutes=20)
    assert new_plan.id != plan.id
    assert repo.active_plan(profile.id).length_days == 60
    assert repo.completions(new_plan.id) == set()
    row = db.conn.execute(
        "SELECT status FROM lesson_progress WHERE profile_id=?",
        (profile.id,)).fetchone()
    assert row[0] == "completed"
    # A Bengali plan coexists with the English one.
    repo.create_plan(profile.id, language="bn", length_days=45,
                     start_date=date(2026, 12, 16), daily_minutes=10)
    assert repo.active_plan(profile.id, "en").length_days == 60
    assert repo.active_plan(profile.id, "bn").length_days == 45
    with pytest.raises(ValueError):
        repo.set_day_complete(new_plan, 61, True)
    with pytest.raises(ValueError):
        repo.create_plan(profile.id, language="en", length_days=31,
                         start_date=date.today(), daily_minutes=15)


def test_schedule_corrupt_row_ignored(db):
    profile = ProfileRepository(db).create("Asha")
    db.conn.execute(
        "INSERT INTO schedule_plans (profile_id, language, length_days,"
        " start_date, daily_minutes, is_active, created_at) "
        "VALUES (?, 'en', 30, 'not-a-date', 15, 1, 'now')", (profile.id,))
    db.conn.commit()
    assert ScheduleRepository(db).active_plan(profile.id) is None


def test_migration_v3_to_v4_preserves_data(tmp_path):
    path = tmp_path / "old.db"
    db = Database(path)
    profile = ProfileRepository(db).create("Asha")
    SettingsRepository(db).set(profile.id, "theme", "light")
    # Roll back to a v3-shaped database, as v0.2.0 left it.
    db.conn.execute("DROP TABLE schedule_completions")
    db.conn.execute("DROP TABLE schedule_plans")
    db.conn.execute("PRAGMA user_version=3")
    db.conn.commit()
    db.close()
    reopened = Database(path)  # must migrate losslessly to v4
    try:
        assert reopened.schema_version == SCHEMA_VERSION == 4
        assert ProfileRepository(reopened).get(profile.id).name == "Asha"
        assert SettingsRepository(reopened).get(
            profile.id, "theme") == "light"
        plan = ScheduleRepository(reopened).create_plan(
            profile.id, language="en", length_days=45,
            start_date=date.today(), daily_minutes=15)
        assert len(plan.days()) == 45
    finally:
        reopened.close()


def test_old_backup_without_schedule_tables_is_valid(tmp_path):
    path = tmp_path / "v3-backup.db"
    db = Database(path)
    ProfileRepository(db).create("Asha")
    db.conn.execute("DROP TABLE schedule_completions")
    db.conn.execute("DROP TABLE schedule_plans")
    db.conn.execute("PRAGMA user_version=3")
    db.conn.commit()
    db.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.close()
    assert is_valid_backup(path)  # restores, then migrates to v4
    # A v4 file missing the schedule tables is NOT a genuine backup.
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA user_version=4")
    conn.commit()
    conn.close()
    assert not is_valid_backup(path)


def test_reset_progress_clears_schedule(db):
    profile = ProfileRepository(db).create("Asha")
    repo = ScheduleRepository(db)
    plan = repo.create_plan(profile.id, language="en", length_days=30,
                            start_date=date.today(), daily_minutes=15)
    repo.set_day_complete(plan, 1, True)
    reset_progress(db, profile.id)
    assert repo.active_plan(profile.id) is None


# ---------------------------------------------------------------- UI
def test_schedule_page_and_theme_ui(db, qapp):
    profile = ProfileRepository(db).create("Asha")
    window = MainWindow(db, profile)
    try:
        assert len(PAGE_NAMES) == 12
        assert "30–60 Day Schedule" in PAGE_NAMES
        window.resize(1180, 780)
        window.show()
        qapp.processEvents()
        window._sidebar.setCurrentRow(1)
        qapp.processEvents()
        page = window.schedule_page
        assert "No schedule yet" in page._today_title.text()
        # Start a 45-day plan through the page controls.
        page._length.setCurrentIndex(page._length.findData(45))
        page._start_plan()
        qapp.processEvents()
        assert page._plan is not None and len(page._days) == 45
        assert "Day 1" in page._today_title.text()
        assert len(page._day_checkboxes) == 45
        # Tick day 1 off; progress + today card update.
        page._day_checkboxes[1].setChecked(True)
        qapp.processEvents()
        assert page._completed == {1}
        assert page._progress.value() == round(100 / 45)
        # One-click lesson start jumps to Learn and starts a session.
        page._start_task("lesson")
        qapp.processEvents()
        assert window._stack.currentIndex() == 2
        assert window.learn_page.runner.session is not None
        # Every theme applies live through Settings.
        window._sidebar.setCurrentRow(10)
        combo = window.settings_page._theme
        assert combo.count() == 6
        for name in PALETTES:
            combo.setCurrentIndex(combo.findData(name))
            qapp.processEvents()
            assert SettingsRepository(db).get(
                profile.id, "theme") == name
            assert PALETTES[name].bg in qapp.styleSheet()
            assert window.settings_page._theme_description.text()
    finally:
        window.close()


def test_narrow_window_schedule_and_dashboard(db, qapp):
    """Regression: previous overlap bugs at narrow widths."""
    profile = ProfileRepository(db).create("Asha")
    ScheduleRepository(db).create_plan(
        profile.id, language="en", length_days=60,
        start_date=date.today(), daily_minutes=15)
    window = MainWindow(db, profile)
    try:
        window.resize(900, 600)  # minimum size
        window.show()
        for row in (0, 1, 2, 10):
            window._sidebar.setCurrentRow(row)
            qapp.processEvents()
            page = window._pages[row]
            # No child label may extend beyond the page width.
            for label in page.findChildren(QLabel):
                if label.isVisible() and label.width() > 0:
                    right = label.mapTo(page, label.rect().topRight()).x()
                    assert right <= page.width() + 2, (
                        row, label.text()[:40], right, page.width())
    finally:
        window.close()
