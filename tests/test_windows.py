"""v0.4.0: Windows support — paths, naming, fonts, backup URIs."""

from pathlib import Path

from app import APP_FULL_NAME, APP_NAME, FORMER_NAME
from app.config import get_paths
from app.data.backup import backup_database, is_valid_backup, restore_database
from app.data.db import Database
from app.data.repositories import ProfileRepository
from app.ui.fonts import FONT_FAMILIES


def test_display_name_is_chirtype_on_both_platforms():
    assert APP_NAME == "ChirType Academy"
    assert APP_FULL_NAME == (
        "ChirType Academy — English & Bengali Typing Tutor")
    assert FORMER_NAME == "Linux Typing Academy"


def test_windows_paths_use_localappdata():
    paths = get_paths(
        platform="win32",
        environ={"LOCALAPPDATA": r"C:\Users\A User\AppData\Local"},
        home=Path(r"C:\Users\A User"))
    assert paths.data_dir.name == "ChirTypeAcademy"
    assert "Local" in str(paths.data_dir)
    assert paths.state_dir == paths.data_dir / "state"
    assert paths.db_path.name == "typing-academy.db"
    assert paths.log_path.parent == paths.state_dir
    assert paths.lock_path.parent == paths.state_dir


def test_windows_paths_fallback_without_localappdata():
    home = Path("C:/Users/ব্যবহারকারী")  # Unicode username
    paths = get_paths(platform="win32", environ={}, home=home)
    assert paths.data_dir == home / "AppData" / "Local" / "ChirTypeAcademy"


def test_override_wins_on_windows(tmp_path):
    target = tmp_path / "portable data"
    paths = get_paths(platform="win32",
                      environ={"LOCALAPPDATA": r"C:\Ignored",
                               "TYPING_ACADEMY_DATA_DIR": str(target)},
                      home=Path(r"C:\Users\A"))
    assert paths.data_dir == target
    assert paths.state_dir == target / "state"


def test_linux_xdg_paths_unchanged():
    home = Path("/home/learner")
    paths = get_paths(platform="linux", environ={}, home=home)
    assert paths.data_dir == home / ".local/share/linux-typing-academy"
    assert paths.state_dir == home / ".local/state/linux-typing-academy"
    paths = get_paths(platform="linux",
                      environ={"XDG_DATA_HOME": "/xdg/data",
                               "XDG_STATE_HOME": "/xdg/state"},
                      home=home)
    assert paths.data_dir == Path("/xdg/data/linux-typing-academy")
    assert paths.state_dir == Path("/xdg/state/linux-typing-academy")


def test_macos_paths():
    home = Path("/Users/learner")
    paths = get_paths(platform="darwin", environ={}, home=home)
    assert paths.data_dir == (
        home / "Library/Application Support/ChirTypeAcademy")


def test_font_fallbacks_cover_windows_and_bengali():
    # Segoe UI (Latin) + Nirmala UI (Bengali) ship with Windows;
    # Noto covers Linux. Order matters only as a fallback chain.
    for family in ("Noto Sans", "Segoe UI", "Nirmala UI",
                   "Noto Sans Bengali"):
        assert family in FONT_FAMILIES


def test_backup_roundtrip_with_spaces_and_uri_chars(tmp_path):
    """Backup validation builds a SQLite URI; spaces, '#' and
    Unicode in the path (common in Windows user folders) must not
    break or inject URI parameters. ('?' cannot occur in a Windows
    filename at all; it is covered on POSIX in test_audit_fixes.)"""
    folder = tmp_path / "My Backups #1 বাংলা"
    folder.mkdir()
    db = Database(folder / "live.db")
    try:
        ProfileRepository(db).create("Learner One")
        backup = backup_database(db, folder / "backup #.db")
        assert is_valid_backup(backup)
        ProfileRepository(db).create("Learner Two")
        restore_database(db, backup)
        names = [p.name for p in ProfileRepository(db).list()]
        assert names == ["Learner One"]
    finally:
        db.close()
