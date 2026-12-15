"""Settings page: per-profile, applied immediately where applicable."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
    QInputDialog, QLabel, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QVBoxLayout, QWidget,
)

from app.data.backup import backup_database, is_valid_backup, reset_progress, restore_database
from app.data.db import Database
from app.data.repositories import ProfileRepository, SettingsRepository
from app.reports.export import export_sessions_csv
from app.ui.shrink import shrink
from app.ui.theme import THEME_OPTIONS, palette_for


class SettingsPage(QWidget):
    settings_changed = Signal()
    data_restored = Signal()  # main window should reload profile/pages

    def __init__(self, settings: SettingsRepository, db: Database | None = None,
                 parent=None):
        super().__init__(parent)
        self._settings = settings
        self._db = db
        self._profile_id: int | None = None
        self._profile_name = ""
        self._loading = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        title = QLabel("Settings")
        title.setObjectName("pageTitle")
        self._subtitle = QLabel("Settings are saved per profile, on this computer only.")
        self._subtitle.setObjectName("pageSubtitle")
        title.setWordWrap(True)
        self._subtitle.setWordWrap(True)
        layout.addWidget(shrink(title))
        layout.addWidget(shrink(self._subtitle))

        form = QFormLayout()
        form.setSpacing(12)

        self._theme = QComboBox()
        for value, label in THEME_OPTIONS:
            self._theme.addItem(label, value)
        theme_box = QVBoxLayout()
        theme_box.setSpacing(6)
        theme_box.addWidget(self._theme)
        # Live colour preview: swatches + description update as the
        # theme is chosen (the whole app re-colours immediately).
        swatch_row = QHBoxLayout()
        swatch_row.setSpacing(4)
        self._swatches = []
        for _ in range(6):
            swatch = QFrame()
            swatch.setFixedSize(34, 18)
            swatch_row.addWidget(swatch)
            self._swatches.append(swatch)
        swatch_row.addStretch(1)
        theme_box.addLayout(swatch_row)
        self._theme_description = QLabel("")
        self._theme_description.setObjectName("muted")
        self._theme_description.setWordWrap(True)
        theme_box.addWidget(shrink(self._theme_description))
        form.addRow("Colour theme", theme_box)

        self._font_size = QSpinBox()
        self._font_size.setRange(9, 16)
        self._font_size.setSuffix(" pt")
        form.addRow("Interface font size", self._font_size)

        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা (Bengali)", "bn")
        form.addRow("Preferred language", self._language)

        self._layout_en = QComboBox()
        self._layout_en.addItem("English QWERTY", "qwerty")
        form.addRow("English keyboard layout", self._layout_en)

        self._layout_bn = QComboBox()
        self._layout_bn.addItem("Probhat (fixed layout guidance)", "probhat")
        self._layout_bn.addItem("OpenBangla / phonetic (best-effort guidance)",
                                "phonetic")
        form.addRow("Bengali keyboard layout", self._layout_bn)

        self._sound = QCheckBox("Key sounds during practice")
        form.addRow("Sound", self._sound)

        self._reduce_motion = QCheckBox(
            "Reduce motion (finger guide steps without pulsing)")
        form.addRow("Animation", self._reduce_motion)

        self._cursor = QComboBox()
        self._cursor.addItem("Block", "block")
        self._cursor.addItem("Underline", "underline")
        self._cursor.addItem("Bar", "bar")
        form.addRow("Typing cursor", self._cursor)

        self._headline = QComboBox()
        self._headline.addItem("Net WPM (recommended)", "net")
        self._headline.addItem("Gross WPM", "gross")
        form.addRow("Headline speed", self._headline)

        self._test_duration = QComboBox()
        for secs, label in ((15, "15 seconds"), (30, "30 seconds"),
                            (60, "60 seconds"), (120, "2 minutes"),
                            (300, "5 minutes")):
            self._test_duration.addItem(label, secs)
        form.addRow("Default test duration", self._test_duration)
        for combo in (self._theme, self._language, self._layout_en,
                      self._layout_bn, self._cursor, self._headline,
                      self._test_duration):
            combo.setMinimumContentsLength(6)
            shrink(combo)
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        for widget in (self._font_size, self._sound,
                       self._reduce_motion):
            shrink(widget)
        layout.addLayout(form)

        data_title = QLabel("Your data")
        data_title.setObjectName("sectionTitle")
        data_title.setWordWrap(True)
        layout.addWidget(shrink(data_title))
        note = QLabel(
            "Everything is stored locally. Back up before moving to a new "
            "computer; restoring replaces the current database after "
            "validating the backup file.")
        note.setObjectName("muted")
        note.setWordWrap(True)
        layout.addWidget(shrink(note))
        # 2x2 grid: four buttons in one row overflowed narrow windows.
        buttons = QGridLayout()
        self._backup_btn = QPushButton("Back up data…")
        self._restore_btn = QPushButton("Restore backup…")
        self._export_btn = QPushButton("Export sessions CSV…")
        self._reset_btn = QPushButton("Reset my progress…")
        self._reset_btn.setObjectName("danger")
        for index, btn in enumerate((self._backup_btn, self._restore_btn,
                                     self._export_btn, self._reset_btn)):
            buttons.addWidget(shrink(btn), index // 2, index % 2)
        layout.addLayout(buttons)
        layout.addStretch(1)

        self._theme.currentIndexChanged.connect(self._on_theme_changed)
        self._font_size.valueChanged.connect(
            lambda v: self._save("font_size", int(v)))
        self._language.currentIndexChanged.connect(
            lambda _i: self._save("language", self._language.currentData()))
        self._layout_en.currentIndexChanged.connect(
            lambda _i: self._save("layout_en", self._layout_en.currentData()))
        self._layout_bn.currentIndexChanged.connect(
            lambda _i: self._save("layout_bn", self._layout_bn.currentData()))
        self._sound.toggled.connect(lambda v: self._save("sound_on", bool(v)))
        self._reduce_motion.toggled.connect(
            lambda v: self._save("reduce_motion", bool(v)))
        self._cursor.currentIndexChanged.connect(
            lambda _i: self._save("cursor_style", self._cursor.currentData()))
        self._headline.currentIndexChanged.connect(
            lambda _i: self._save("headline_wpm", self._headline.currentData()))
        self._test_duration.currentIndexChanged.connect(
            lambda _i: self._save("test_duration",
                                  int(self._test_duration.currentData())))
        self._backup_btn.clicked.connect(self._backup)
        self._restore_btn.clicked.connect(self._restore)
        self._export_btn.clicked.connect(self._export)
        self._reset_btn.clicked.connect(self._reset)

    # ------------------------------------------------------------------
    def set_profile(self, profile_id: int, profile_name: str) -> None:
        self._profile_id = profile_id
        self._profile_name = profile_name
        self._subtitle.setText(
            f"Settings for {profile_name} — saved on this computer only.")
        values = self._settings.get_all(profile_id)
        self._loading = True
        try:
            self._theme.setCurrentIndex(max(self._theme.findData(values["theme"]), 0))
            self._update_theme_preview()
            self._font_size.setValue(int(values["font_size"]))
            self._language.setCurrentIndex(
                max(self._language.findData(values.get("language", "en")), 0))
            self._layout_en.setCurrentIndex(
                max(self._layout_en.findData(values["layout_en"]), 0))
            self._layout_bn.setCurrentIndex(
                max(self._layout_bn.findData(values["layout_bn"]), 0))
            self._sound.setChecked(bool(values["sound_on"]))
            self._reduce_motion.setChecked(
                bool(values.get("reduce_motion", False)))
            self._cursor.setCurrentIndex(
                max(self._cursor.findData(values["cursor_style"]), 0))
            self._headline.setCurrentIndex(
                max(self._headline.findData(values["headline_wpm"]), 0))
            self._test_duration.setCurrentIndex(
                max(self._test_duration.findData(
                    int(values.get("test_duration", 60))), 0))
        finally:
            self._loading = False

    def _on_theme_changed(self, _index: int) -> None:
        self._update_theme_preview()
        self._save("theme", self._theme.currentData())

    def _update_theme_preview(self) -> None:
        palette = palette_for(str(self._theme.currentData() or "dark"))
        colours = [palette.bg, palette.surface_alt, palette.accent,
                   palette.accent2, palette.success, palette.warning]
        for swatch, colour in zip(self._swatches, colours):
            swatch.setStyleSheet(
                f"background: {colour}; border: 1px solid "
                f"{palette.border}; border-radius: 5px;")
        self._theme_description.setText(
            f"{palette.label} — {palette.description}. "
            "Applies immediately and is saved for this profile.")

    def _save(self, key: str, value) -> None:
        if self._loading or self._profile_id is None:
            return
        self._settings.set(self._profile_id, key, value)
        self.settings_changed.emit()

    # -- data actions ----------------------------------------------------
    def _backup(self) -> None:
        if self._db is None:
            return
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        path, _ = QFileDialog.getSaveFileName(
            self, "Back up typing data",
            f"chirtype-academy-backup-{stamp}.db", "Database files (*.db)")
        if not path:
            return
        try:
            backup_database(self._db, path)
        except Exception as exc:
            QMessageBox.warning(self, "Backup failed", str(exc))
            return
        QMessageBox.information(self, "Backup complete",
                                f"Backup saved to:\n{path}")

    def _restore(self) -> None:
        if self._db is None:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Restore typing data backup", "", "Database files (*.db)")
        if not path:
            return
        if not is_valid_backup(path):
            QMessageBox.warning(
                self, "Invalid backup",
                "That file is not a valid ChirType Academy backup. "
                "Nothing has been changed.")
            return
        answer = QMessageBox.question(
            self, "Restore backup?",
            "Restoring replaces ALL current profiles and progress with the "
            "backup. A safety copy of the current database is kept beside it.\n\n"
            "Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            restore_database(self._db, path)
        except Exception as exc:
            QMessageBox.critical(
                self, "Restore failed",
                f"{exc}\n\nYour previous data has been put back.")
            return
        QMessageBox.information(self, "Restore complete",
                                "Backup restored. Profiles have been reloaded.")
        self.data_restored.emit()

    def _export(self) -> None:
        if self._db is None or self._profile_id is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export sessions CSV", "typing-sessions.csv",
            "CSV files (*.csv)")
        if not path:
            return
        try:
            export_sessions_csv(self._db, self._profile_id, path)
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
            return
        QMessageBox.information(self, "Exported", f"Sessions exported to:\n{path}")

    def _reset(self) -> None:
        if self._db is None or self._profile_id is None:
            return
        text, ok = QInputDialog.getText(
            self, "Reset progress?",
            f"This deletes all sessions, records and lesson progress for "
            f"“{self._profile_name}” (profile and settings are kept).\n"
            f"Type the profile name to confirm:")
        if not ok:
            return
        if text.strip() != self._profile_name:
            QMessageBox.information(self, "Not reset",
                                    "The name did not match. Nothing was deleted.")
            return
        reset_progress(self._db, self._profile_id)
        QMessageBox.information(self, "Progress reset",
                                "Your progress has been reset.")
        self.data_restored.emit()
