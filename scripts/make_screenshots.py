#!/usr/bin/env python3
"""Render UI screenshots from a THROWAWAY seeded database.

Never touches the real user database. Usage:
  QT_QPA_PLATFORM=offscreen python scripts/make_screenshots.py
"""
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.data.db import Database  # noqa: E402
from app.data.repositories import (  # noqa: E402
    ProfileRepository, SettingsRepository, record_session,
)
from app.engine.session import TypingSession  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "docs" / "screenshots"


def seed(db, profile_id):
    today = date.today()
    texts = [
        "the quick brown fox jumps over the lazy dog",
        "practice every day and your fingers learn the way",
        "accuracy first and speed will follow with time",
    ]
    for offset in range(6, -1, -1):
        for text in texts[:2]:
            clock = [0.0]
            session = TypingSession(text, clock=lambda: clock[0])
            session.feed(text[0])
            clock[0] = 55 - offset * 3
            for ch in text[1:]:
                session.feed("x" if ch == "q" else ch)
            record_session(
                db, profile_id, kind="test", language="en",
                category="Common words", result=session.result(),
                target_duration_s=60, local_day=today - timedelta(days=offset),
                started_at=f"{today - timedelta(days=offset)}T10:00:00+00:00")


def grab(window, app, name):
    # Layouts (esp. the 45-card schedule list) need a few passes
    # to settle; one processEvents left controls overlapping.
    for _ in range(4):
        app.processEvents()
    path = OUT / name
    window.grab().save(str(path))
    print(path, path.stat().st_size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    app = QApplication([])
    tmp = tempfile.mkdtemp(prefix="typing-academy-shots-")
    db = Database(Path(tmp) / "shots.db")
    profiles = ProfileRepository(db)
    profile = profiles.create("Sathi")
    settings = SettingsRepository(db)

    # Empty-state dashboard (dark) before seeding.
    settings.set(profile.id, "theme", "dark")
    window = MainWindow(db, profile)
    window.resize(1180, 780)
    window.show()
    grab(window, app, "dashboard-empty-dark.png")

    seed(db, profile.id)
    window.dashboard.refresh()
    grab(window, app, "dashboard-dark.png")

    settings.set(profile.id, "theme", "light")
    window.apply_settings()
    window.dashboard.refresh()
    grab(window, app, "dashboard-light.png")
    settings.set(profile.id, "theme", "dark")
    window.apply_settings()

    # Practice with keyboard, partly typed.
    window._sidebar.setCurrentRow(3)
    window.practice_page.new_exercise()
    runner = window.practice_page.runner
    if runner.session:
        for cluster in runner.session.target[:18]:
            runner.session.feed(cluster)
        runner.session._started_at -= 25
        runner._refresh_stats()
        runner.view.update()
    grab(window, app, "practice-dark.png")

    # Lesson page.
    window._sidebar.setCurrentRow(2)
    window.learn_page._start_exercise()
    grab(window, app, "lesson-dark.png")

    # Bengali practice.
    window._sidebar.setCurrentRow(3)
    window.practice_page._language.setCurrentIndex(1)
    window.practice_page.new_exercise()
    grab(window, app, "practice-bengali-dark.png")
    window.practice_page._language.setCurrentIndex(0)

    # Test result: run a short session to completion in the runner.
    window._sidebar.setCurrentRow(4)
    window.tests_page.runner.start(
        "the quick brown fox jumps over the lazy dog and runs home",
        "qwerty", time_limit_s=60)
    session = window.tests_page.runner.session
    for cluster in list(session.target):
        session.feed(cluster)
    session._started_at -= 45
    session._finished_elapsed = 45
    window.tests_page.runner._complete(completed=True)
    grab(window, app, "test-result-dark.png")

    # Statistics, games, accuracy, custom, settings, about.
    window._sidebar.setCurrentRow(8)
    window.statistics_page.refresh()
    grab(window, app, "statistics-dark.png")
    window._sidebar.setCurrentRow(6)
    window.games_page.start_game()
    for _ in range(40):
        window.games_page._tick_falling()
    grab(window, app, "game-falling-dark.png")
    window._sidebar.setCurrentRow(5)
    window.accuracy_page.refresh()
    window.accuracy_page.start_drill()
    grab(window, app, "accuracy-dark.png")
    window._sidebar.setCurrentRow(7)
    grab(window, app, "custom-dark.png")
    window._sidebar.setCurrentRow(10)
    grab(window, app, "settings-dark.png")
    window._sidebar.setCurrentRow(11)
    grab(window, app, "about-dark.png")
    # v0.3.0: colour themes + 30-60 day schedule.
    from datetime import date as _date

    from app.data.schedule_repository import ScheduleRepository
    ScheduleRepository(db).create_plan(
        profile.id, language="en", length_days=45,
        start_date=_date.today(), daily_minutes=15)
    settings.set(profile.id, "theme", "ocean")
    window.apply_settings()
    window._sidebar.setCurrentRow(0)
    window.dashboard.refresh()
    grab(window, app, "dashboard-ocean.png")
    window._sidebar.setCurrentRow(1)
    window.schedule_page.refresh()
    grab(window, app, "schedule-ocean.png")
    settings.set(profile.id, "theme", "sunset")
    window.apply_settings()
    window.schedule_page.refresh()
    grab(window, app, "schedule-sunset.png")
    window._sidebar.setCurrentRow(10)
    window.settings_page.set_profile(profile.id, profile.name)
    grab(window, app, "settings-sunset.png")
    settings.set(profile.id, "theme", "violet")
    window.apply_settings()
    window._sidebar.setCurrentRow(2)
    window.learn_page.refresh()
    grab(window, app, "learn-violet.png")
    settings.set(profile.id, "theme", "dark")
    window.apply_settings()
    window.close()
    db.close()


if __name__ == "__main__":
    main()
