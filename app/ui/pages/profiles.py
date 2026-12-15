"""User profiles page and the create-profile dialog (also first-run)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal

from app import APP_NAME
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QPushButton,
    QVBoxLayout, QWidget,
)

from app.data.repositories import Profile, ProfileError, ProfileRepository


class CreateProfileDialog(QDialog):
    """Ask for a profile name; creation itself is done by the caller
    so the logic is testable without a modal dialog."""

    def __init__(self, parent=None, first_run: bool = False):
        super().__init__(parent)
        self.setWindowTitle("Create your profile" if first_run else "New profile")
        self.setModal(True)
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        heading = QLabel(
            f"Welcome to {APP_NAME}" if first_run else "Create a new profile"
        )
        heading.setObjectName("sectionTitle")
        text = QLabel(
            "Profiles keep each learner's progress, records and settings "
            "separate. Everything stays on this computer — no account, "
            "no internet needed."
            if first_run else
            "The new profile starts with its own progress and settings."
        )
        text.setWordWrap(True)
        text.setObjectName("muted")
        self._name = QLineEdit()
        self._name.setPlaceholderText("Your name")
        self._name.setMaxLength(60)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | (QDialogButtonBox.StandardButton.Cancel if not first_run
               else QDialogButtonBox.StandardButton.NoButton)
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            "Start learning" if first_run else "Create profile"
        )
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(heading)
        layout.addWidget(text)
        layout.addWidget(self._name)
        layout.addWidget(buttons)
        self._name.setFocus()

    def _validate(self) -> None:
        if not self._name.text().strip():
            QMessageBox.warning(self, "Name needed",
                                "Please enter a name for the profile.")
            return
        self.accept()

    @property
    def profile_name(self) -> str:
        return self._name.text().strip()


class ProfilesPage(QWidget):
    profile_switched = Signal(int)   # profile id now active
    profiles_changed = Signal()      # list changed (rename/delete/default)

    def __init__(self, profiles: ProfileRepository, parent=None):
        super().__init__(parent)
        self._profiles = profiles
        self._active_id: int | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)
        title = QLabel("User Profiles")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Each profile has its own progress, records and settings, "
            "stored only on this computer."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self._list = QListWidget()
        self._list.setObjectName("plainList")
        self._list.itemDoubleClicked.connect(lambda _item: self._switch())
        layout.addWidget(self._list, 1)

        buttons = QHBoxLayout()
        self._switch_btn = QPushButton("Switch to profile")
        self._switch_btn.setObjectName("primary")
        self._create_btn = QPushButton("New profile…")
        self._rename_btn = QPushButton("Rename…")
        self._default_btn = QPushButton("Make default")
        self._delete_btn = QPushButton("Delete…")
        self._delete_btn.setObjectName("danger")
        for btn in (self._switch_btn, self._create_btn, self._rename_btn,
                    self._default_btn, self._delete_btn):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        self._switch_btn.clicked.connect(self._switch)
        self._create_btn.clicked.connect(self._create)
        self._rename_btn.clicked.connect(self._rename)
        self._default_btn.clicked.connect(self._make_default)
        self._delete_btn.clicked.connect(self._delete)
        self._list.currentRowChanged.connect(lambda _row: self._update_buttons())

    # ------------------------------------------------------------------
    def set_active(self, profile_id: int) -> None:
        self._active_id = profile_id
        self.refresh()

    def refresh(self) -> None:
        self._list.clear()
        for profile in self._profiles.list():
            marks = []
            if profile.id == self._active_id:
                marks.append("active")
            if profile.is_default:
                marks.append("default")
            suffix = f"   ({', '.join(marks)})" if marks else ""
            item = QListWidgetItem(f"{profile.name}{suffix}")
            item.setData(Qt.ItemDataRole.UserRole, profile.id)
            self._list.addItem(item)
            if profile.id == self._active_id:
                self._list.setCurrentItem(item)
        self._update_buttons()

    def _selected(self) -> Profile | None:
        item = self._list.currentItem()
        if item is None:
            return None
        return self._profiles.get(item.data(Qt.ItemDataRole.UserRole))

    def _update_buttons(self) -> None:
        selected = self._selected()
        count = self._list.count()
        self._switch_btn.setEnabled(
            selected is not None and selected.id != self._active_id)
        self._rename_btn.setEnabled(selected is not None)
        self._default_btn.setEnabled(
            selected is not None and not selected.is_default)
        self._delete_btn.setEnabled(selected is not None and count > 1)
        self._delete_btn.setToolTip(
            "" if count > 1 else
            "The only profile cannot be deleted. Create another first."
        )

    # -- actions -------------------------------------------------------
    def _switch(self) -> None:
        selected = self._selected()
        if selected and selected.id != self._active_id:
            self.profile_switched.emit(selected.id)

    def _create(self) -> None:
        dialog = CreateProfileDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            profile = self._profiles.create(dialog.profile_name)
        except ProfileError as exc:
            QMessageBox.warning(self, "Could not create profile", str(exc))
            return
        self.refresh()
        self.profiles_changed.emit()
        self.profile_switched.emit(profile.id)

    def _rename(self) -> None:
        selected = self._selected()
        if selected is None:
            return
        dialog = CreateProfileDialog(self)
        dialog.setWindowTitle("Rename profile")
        dialog._name.setText(selected.name)  # noqa: SLF001 (same module family)
        dialog._name.selectAll()
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self._profiles.rename(selected.id, dialog.profile_name)
        except ProfileError as exc:
            QMessageBox.warning(self, "Could not rename profile", str(exc))
            return
        self.refresh()
        self.profiles_changed.emit()

    def _make_default(self) -> None:
        selected = self._selected()
        if selected is None:
            return
        self._profiles.set_default(selected.id)
        self.refresh()
        self.profiles_changed.emit()

    def _delete(self) -> None:
        selected = self._selected()
        if selected is None:
            return
        answer = QMessageBox.question(
            self, "Delete profile?",
            f"Delete the profile “{selected.name}” and all of its progress, "
            "records and settings?\n\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self._profiles.delete(selected.id)
        except ProfileError as exc:
            QMessageBox.warning(self, "Could not delete profile", str(exc))
            return
        if selected.id == self._active_id:
            remaining = self._profiles.default_profile()
            if remaining is not None:
                self.profile_switched.emit(remaining.id)
                return
        self.refresh()
        self.profiles_changed.emit()
