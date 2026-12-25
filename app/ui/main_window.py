"""Main window: sidebar shell with all implemented modules."""

from __future__ import annotations

import logging

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMainWindow, QStackedWidget, QVBoxLayout, QWidget,
)

from app import APP_NAME
from app.data.db import Database
from app.data.repositories import (
    Profile, ProfileRepository, SettingsRepository, StatsRepository,
)
from app.ui.context import PageContext
from app.ui.pages.about import AboutPage
from app.ui.pages.accuracy import AccuracyPage
from app.ui.pages.custom import CustomPage
from app.ui.pages.dashboard import DashboardPage
from app.ui.pages.games import GamesPage
from app.ui.pages.learn import LearnPage
from app.ui.pages.practice import PracticePage
from app.ui.pages.schedule import SchedulePage
from app.ui.pages.profiles import ProfilesPage
from app.ui.pages.settings import SettingsPage
from app.ui.pages.statistics import StatisticsPage
from app.ui.pages.tests_page import TestsPage
from app.ui.sound import SoundPlayer
from app.ui.theme import palette_for, stylesheet

log = logging.getLogger(__name__)

PAGE_NAMES = [
    "Dashboard", "30–60 Day Schedule", "Learn to Type", "Typing Practice",
    "Typing Tests", "Accuracy Training", "Typing Games", "Custom Practice",
    "Statistics", "User Profiles", "Settings", "About",
]
# Sidebar indices used by cross-page navigation.
PAGE_DASHBOARD, PAGE_SCHEDULE, PAGE_LEARN = 0, 1, 2
PAGE_TESTS, PAGE_ACCURACY = 4, 5


class MainWindow(QMainWindow):
    def __init__(self, db: Database, profile: Profile):
        super().__init__()
        self.db = db
        self.profiles = ProfileRepository(db)
        self.settings = SettingsRepository(db)
        self.stats = StatsRepository(db)
        self.sound = SoundPlayer()
        self._profile = profile
        self._palette = palette_for("dark")

        self.setWindowTitle(APP_NAME)
        self.resize(1180, 780)
        self.setMinimumSize(900, 600)

        ctx = PageContext(
            db=db, sound=self.sound,
            profile_id=lambda: self._profile.id,
            settings=self.settings,
            palette=lambda: self._palette,
        )
        self.ctx = ctx

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar_box = QWidget()
        sidebar_box.setObjectName("sidebarBox")
        sidebar_box.setFixedWidth(222)
        sidebar_layout = QVBoxLayout(sidebar_box)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)
        brand = QLabel("⌨  ChirType Academy")
        brand.setContentsMargins(18, 18, 12, 6)
        brand.setStyleSheet(
            "font-weight: 700; font-size: 13pt; background: transparent;")
        subtitle = QLabel("English & Bengali Typing Tutor")
        subtitle.setContentsMargins(18, 0, 12, 2)
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        sidebar_layout.addWidget(subtitle)
        self._profile_label = QLabel("")
        self._profile_label.setContentsMargins(18, 0, 12, 12)
        self._profile_label.setObjectName("muted")
        self._sidebar = QListWidget()
        self._sidebar.setObjectName("sidebar")
        for name in PAGE_NAMES:
            self._sidebar.addItem(QListWidgetItem(name))
        sidebar_layout.addWidget(brand)
        sidebar_layout.addWidget(self._profile_label)
        sidebar_layout.addWidget(self._sidebar, 1)
        root.addWidget(sidebar_box)

        self.dashboard = DashboardPage(
            self.stats, ctx=ctx,
            on_open_plan=lambda: self._sidebar.setCurrentRow(PAGE_LEARN),
            on_open_schedule=lambda: self._sidebar.setCurrentRow(
                PAGE_SCHEDULE),
            on_start_next=self._dashboard_start_next)
        self.schedule_page = SchedulePage(
            ctx,
            on_start_lesson=self._schedule_start_lesson,
            on_start_drill=self._schedule_start_drill,
            on_start_test=self._schedule_start_test)
        self.learn_page = LearnPage(ctx)
        self.practice_page = PracticePage(ctx)
        self.tests_page = TestsPage(ctx)
        self.accuracy_page = AccuracyPage(ctx)
        self.games_page = GamesPage(ctx)
        self.custom_page = CustomPage(ctx)
        self.statistics_page = StatisticsPage(ctx)
        self.profiles_page = ProfilesPage(self.profiles)
        self.settings_page = SettingsPage(self.settings, db)
        self.about_page = AboutPage()
        self._pages = [
            self.dashboard, self.schedule_page, self.learn_page,
            self.practice_page,
            self.tests_page, self.accuracy_page, self.games_page,
            self.custom_page, self.statistics_page, self.profiles_page,
            self.settings_page, self.about_page,
        ]
        self._stack = QStackedWidget()
        for page in self._pages:
            self._stack.addWidget(page)
        root.addWidget(self._stack, 1)

        self._sidebar.currentRowChanged.connect(self._show_page)
        self.profiles_page.profile_switched.connect(self.switch_profile)
        self.profiles_page.profiles_changed.connect(self._on_profiles_changed)
        self.settings_page.settings_changed.connect(self.apply_settings)
        self.settings_page.data_restored.connect(self._on_data_restored)

        # Ctrl+1..9, Ctrl+0 for the tenth page; Ctrl+Q quits.
        for index in range(min(len(PAGE_NAMES), 10)):
            key = "0" if index == 9 else str(index + 1)
            shortcut = QShortcut(QKeySequence(f"Ctrl+{key}"), self)
            shortcut.activated.connect(
                lambda i=index: self._sidebar.setCurrentRow(i))
        quit_shortcut = QShortcut(QKeySequence("Ctrl+Q"), self)
        quit_shortcut.activated.connect(self.close)

        self._sidebar.setCurrentRow(0)
        self._activate_profile(profile)

    @property
    def active_profile(self) -> Profile:
        return self._profile

    def _show_page(self, index: int) -> None:
        if index < 0:
            return
        self._stack.setCurrentIndex(index)
        page = self._pages[index]
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def switch_profile(self, profile_id: int) -> None:
        profile = self.profiles.get(profile_id)
        if profile is None:
            log.warning("Switch requested to missing profile %s", profile_id)
            return
        self._activate_profile(profile)
        self._sidebar.setCurrentRow(0)

    def _activate_profile(self, profile: Profile) -> None:
        self._profile = profile
        self._profile_label.setText(profile.name)
        self.dashboard.set_profile(profile.id, profile.name)
        self.profiles_page.set_active(profile.id)
        self.settings_page.set_profile(profile.id, profile.name)
        self.apply_settings()
        self.schedule_page.refresh()
        self.learn_page.refresh()
        self.tests_page.refresh()
        self.accuracy_page.refresh()
        self.custom_page.refresh()
        self.statistics_page.refresh()

    def _on_profiles_changed(self) -> None:
        current = self.profiles.get(self._profile.id)
        if current is not None:
            self._profile = current
            self._profile_label.setText(current.name)
            self.dashboard.set_profile(current.id, current.name)
            self.settings_page.set_profile(current.id, current.name)

    def _on_data_restored(self) -> None:
        profile = self.profiles.get(self._profile.id) \
            or self.profiles.default_profile()
        if profile is not None:
            self._activate_profile(profile)
            self._sidebar.setCurrentRow(0)

    def _dashboard_start_next(self) -> None:
        self._sidebar.setCurrentRow(PAGE_LEARN)
        self.learn_page.start_next_practice()

    # -- schedule one-click starts -------------------------------------
    def _schedule_start_lesson(self, lesson_id: str, language: str) -> None:
        self._sidebar.setCurrentRow(PAGE_LEARN)
        self.learn_page.start_lesson_by_id(lesson_id, language)

    def _schedule_start_drill(self, mode: str, language: str) -> None:
        self._sidebar.setCurrentRow(PAGE_ACCURACY)
        self.accuracy_page.start_drill_mode(mode, language)

    def _schedule_start_test(self, seconds: int, language: str) -> None:
        self._sidebar.setCurrentRow(PAGE_TESTS)
        self.tests_page.start_test_preset(seconds, language)

    def apply_settings(self) -> None:
        values = self.settings.get_all(self._profile.id)
        self._palette = palette_for(str(values.get("theme", "dark")))
        font_size = int(values.get("font_size", 11))
        self.sound.enabled = bool(values.get("sound_on", False))
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(stylesheet(self._palette, font_size))
        self.dashboard.set_palette(self._palette)
        self.schedule_page.refresh()
        for page in (self.learn_page, self.practice_page, self.tests_page,
                     self.accuracy_page, self.custom_page):
            page.runner.set_palette(self._palette)
        self.games_page.refresh()
