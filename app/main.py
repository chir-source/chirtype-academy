"""Entry point: logging, single-instance guard, first-run flow."""

from __future__ import annotations

import logging
import logging.handlers
import os
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QLockFile, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from app import APP_NAME, __version__
from app.config import AppPaths, get_paths
from app.data.db import Database, DatabaseError
from app.data.repositories import ProfileError, ProfileRepository
from app.ui.main_window import MainWindow
from app.ui.pages.profiles import CreateProfileDialog

log = logging.getLogger(__name__)


def setup_logging(log_path) -> None:
    """Rotating file log. Never log typed content or profile data."""
    handler = logging.handlers.RotatingFileHandler(
        log_path, maxBytes=512_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)


def ensure_profile(profiles: ProfileRepository, parent=None):
    """Return the default profile, running first-run creation if needed.

    Returns None if the user cancels first-run setup.
    """
    profile = profiles.default_profile()
    if profile is not None:
        return profile
    while True:
        dialog = CreateProfileDialog(parent, first_run=True)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        try:
            return profiles.create(dialog.profile_name)
        except ProfileError as exc:
            QMessageBox.warning(parent, "Could not create profile", str(exc))


def _make_app(argv: list[str]) -> QApplication:
    # Qt 6 enables high-DPI scaling by default on Windows/Linux;
    # PassThrough keeps fractional scale factors (125%/150%) exact
    # instead of rounding to whole numbers.
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setOrganizationName(APP_NAME)
    if sys.platform.startswith("linux"):
        app.setDesktopFileName("linux-typing-academy")
    icon = Path(__file__).resolve().parent / "assets" / "icon.png"
    if icon.exists():
        app.setWindowIcon(QIcon(str(icon)))
    return app


def smoke_test() -> int:
    """Headless self-check for CI/installers: build the real main
    window against a throwaway database in a temp folder (the
    user's data is never touched), then exit 0. Prints one line."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or _make_app([sys.argv[0]])
    with tempfile.TemporaryDirectory(prefix="chirtype-academy-smoke-") as tmp:
        paths = AppPaths(data_dir=Path(tmp), state_dir=Path(tmp) / "state")
        paths.ensure()
        db = Database(paths.db_path)
        try:
            profile = ProfileRepository(db).create("Smoke Test")
            window = MainWindow(db, profile)
            window.show()
            app.processEvents()
            pages = window._stack.count()
            window.close()
        finally:
            db.close()
    print(f"{APP_NAME} {__version__} smoke test OK ({pages} pages)")
    return 0



def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv)
    if "--version" in args:
        print(f"{APP_NAME} {__version__}")
        return 0
    if "--smoke-test" in args:
        return smoke_test()
    app = _make_app(args)

    paths = get_paths()
    try:
        paths.ensure()
    except OSError as exc:
        QMessageBox.critical(
            None, APP_NAME,
            f"Could not create the data folder:\n{paths.data_dir}\n\n{exc}")
        return 1
    setup_logging(paths.log_path)
    log.info("%s %s starting", APP_NAME, __version__)

    lock = QLockFile(str(paths.lock_path))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(
            None, APP_NAME, f"{APP_NAME} is already running.")
        return 0

    try:
        db = Database(paths.db_path)
    except (DatabaseError, OSError) as exc:
        log.exception("Database could not be opened")
        QMessageBox.critical(
            None, APP_NAME,
            f"Your typing data could not be opened:\n{paths.db_path}\n\n{exc}\n\n"
            "No data has been changed. If a backup exists in the same "
            "folder, it can be restored from there.")
        return 1

    profiles = ProfileRepository(db)
    profile = ensure_profile(profiles)
    if profile is None:
        db.close()
        return 0

    window = MainWindow(db, profile)
    window.show()
    exit_code = app.exec()
    db.close()
    log.info("%s exiting (%d)", APP_NAME, exit_code)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
