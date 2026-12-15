"""Offscreen UI smoke tests: wiring, not look-and-feel."""

import pytest
from PySide6.QtWidgets import QApplication

from app.data.repositories import ProfileRepository, SettingsRepository
from app.ui.main_window import PAGE_NAMES, MainWindow
from app.ui.pages.profiles import CreateProfileDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture()
def window(db, qapp):
    profile = ProfileRepository(db).create("Asha")
    win = MainWindow(db, profile)
    yield win
    win.close()


def test_window_constructs_with_only_real_pages(window):
    assert window._sidebar.count() == len(PAGE_NAMES) == 12
    names = [window._sidebar.item(i).text() for i in range(12)]
    assert names == PAGE_NAMES
    assert window.active_profile.name == "Asha"


def test_page_switching(window):
    for index in range(12):
        window._sidebar.setCurrentRow(index)
        assert window._stack.currentIndex() == index


def test_theme_switch_persists_and_applies(window, db):
    settings = SettingsRepository(db)
    profile_id = window.active_profile.id
    window._sidebar.setCurrentRow(10)  # Settings
    combo = window.settings_page._theme
    combo.setCurrentIndex(combo.findData("light"))
    assert settings.get(profile_id, "theme") == "light"
    assert "#f4f5f7" in QApplication.instance().styleSheet()
    combo.setCurrentIndex(combo.findData("dark"))
    assert settings.get(profile_id, "theme") == "dark"
    assert "#16181d" in QApplication.instance().styleSheet()


def test_font_size_setting_applies(window, db):
    window.settings_page._font_size.setValue(14)
    assert SettingsRepository(db).get(window.active_profile.id, "font_size") == 14
    assert "14pt" in QApplication.instance().styleSheet()


def test_profile_switch_updates_dashboard(window, db):
    other = ProfileRepository(db).create("Rahim")
    window.switch_profile(other.id)
    assert window.active_profile.id == other.id
    assert window._profile_label.text() == "Rahim"
    assert window._sidebar.currentRow() == 0  # back to dashboard


def test_first_run_dialog_name_logic(qapp):
    dialog = CreateProfileDialog(first_run=True)
    dialog._name.setText("  Sathi  ")
    assert dialog.profile_name == "Sathi"
    dialog.close()


def test_ensure_profile_uses_existing(db, qapp):
    from app.main import ensure_profile

    profiles = ProfileRepository(db)
    created = profiles.create("Existing")
    # No dialog should appear when a profile already exists.
    assert ensure_profile(profiles).id == created.id
