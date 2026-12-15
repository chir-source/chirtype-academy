"""Custom Practice: paste, import TXT, favourites, custom lessons."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QSplitter, QTextEdit,
    QVBoxLayout, QWidget,
)

from app.data.repositories import (
    CustomTextRepository, detect_language, import_txt_file,
)
from app.ui.context import PageContext
from app.ui.widgets.session_runner import SessionRunner


class CustomPage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._texts = CustomTextRepository(ctx.db)
        self._session_ctx = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Custom Practice")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 8, 0)
        self._title_edit = QLineEdit()
        self._title_edit.setPlaceholderText("Title for this text")
        self._title_edit.setMaxLength(120)
        self._editor = QTextEdit()
        self._editor.setPlaceholderText(
            "Paste or type your own text here, or import a TXT file…")
        self._editor.setMinimumHeight(110)
        buttons = QHBoxLayout()
        self._import_btn = QPushButton("Import TXT…")
        self._save_btn = QPushButton("Save lesson")
        self._practice_btn = QPushButton("Practise this text")
        self._practice_btn.setObjectName("primary")
        for btn in (self._import_btn, self._save_btn, self._practice_btn):
            buttons.addWidget(btn)
        buttons.addStretch(1)
        left_layout.addWidget(QLabel("Your text"))
        left_layout.addWidget(self._title_edit)
        left_layout.addWidget(self._editor)
        left_layout.addLayout(buttons)
        left_layout.addWidget(QLabel("Saved texts & favourites (★)"))
        self._list = QListWidget()
        self._list.setObjectName("plainList")
        left_layout.addWidget(self._list, 1)
        list_buttons = QHBoxLayout()
        self._load_btn = QPushButton("Load selected")
        self._fav_btn = QPushButton("Toggle favourite")
        self._delete_btn = QPushButton("Delete")
        self._delete_btn.setObjectName("danger")
        for btn in (self._load_btn, self._fav_btn, self._delete_btn):
            list_buttons.addWidget(btn)
        list_buttons.addStretch(1)
        left_layout.addLayout(list_buttons)
        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        controls = QHBoxLayout()
        self._difficulty = QComboBox()
        self._difficulty.addItem("Whole text", 0)
        self._difficulty.addItem("First 300 characters", 300)
        self._difficulty.addItem("First 150 characters", 150)
        self._duration = QComboBox()
        self._duration.addItem("No time limit", 0)
        self._duration.addItem("2 minute limit", 120)
        self._duration.addItem("5 minute limit", 300)
        controls.addWidget(QLabel("Length"))
        controls.addWidget(self._difficulty)
        controls.addWidget(QLabel("Duration"))
        controls.addWidget(self._duration)
        controls.addStretch(1)
        right_layout.addLayout(controls)
        self.runner = SessionRunner(ctx.sound)
        right_layout.addWidget(self.runner, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

        self._import_btn.clicked.connect(self._import)
        self._save_btn.clicked.connect(self._save)
        self._practice_btn.clicked.connect(self._practice)
        self._load_btn.clicked.connect(self._load_selected)
        self._list.itemDoubleClicked.connect(lambda _i: self._load_selected())
        self._fav_btn.clicked.connect(self._toggle_favourite)
        self._delete_btn.clicked.connect(self._delete)
        self.runner.finished.connect(lambda r: self._record(r))
        self.runner.abandoned.connect(lambda r: self._record(r))
        self.runner.retry_requested.connect(self._practice)
        self.runner.setup_requested.connect(
            lambda: self._editor.setFocus())
        self.refresh()

    def refresh(self) -> None:
        self._list.clear()
        for text in self._texts.list(self.ctx.profile_id()):
            star = "★ " if text.is_favourite else ""
            lang = "বাংলা" if text.language == "bn" else "English"
            item = QListWidgetItem(f"{star}{text.title} ({lang})")
            item.setData(Qt.ItemDataRole.UserRole, text.id)
            self._list.addItem(item)

    def _selected_id(self) -> int | None:
        item = self._list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import text file", "", "Text files (*.txt);;All files (*)")
        if not path:
            return
        try:
            text = import_txt_file(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Import failed", str(exc))
            return
        self._editor.setPlainText(text)
        if not self._title_edit.text().strip():
            self._title_edit.setText(Path(path).stem)

    def _save(self) -> None:
        body = self._editor.toPlainText()
        try:
            self._texts.add(self.ctx.profile_id(), self._title_edit.text(),
                            body, detect_language(body))
        except ValueError as exc:
            QMessageBox.warning(self, "Could not save", str(exc))
            return
        self.refresh()

    def _load_selected(self) -> None:
        text_id = self._selected_id()
        if text_id is None:
            return
        for text in self._texts.list(self.ctx.profile_id()):
            if text.id == text_id:
                self._title_edit.setText(text.title)
                self._editor.setPlainText(text.body)
                return

    def _toggle_favourite(self) -> None:
        text_id = self._selected_id()
        if text_id is None:
            return
        for text in self._texts.list(self.ctx.profile_id()):
            if text.id == text_id:
                self._texts.set_favourite(text_id, not text.is_favourite,
                                          self.ctx.profile_id())
                break
        self.refresh()

    def _delete(self) -> None:
        text_id = self._selected_id()
        if text_id is None:
            return
        self._texts.delete(text_id, self.ctx.profile_id())
        self.refresh()

    def _practice(self) -> None:
        text = " ".join(self._editor.toPlainText().split())
        if not text:
            QMessageBox.information(
                self, "No text", "Paste, type or load a text first.")
            return
        limit_chars = int(self._difficulty.currentData())
        if limit_chars:
            text = text[:limit_chars]
        MAX_PRACTICE_CHARS = 20_000
        if len(text) > MAX_PRACTICE_CHARS:
            QMessageBox.information(
                self, "Text shortened",
                "That text is very long, so this session uses its first "
                "20,000 characters. Use the Length options for shorter "
                "sessions.")
            text = text[:MAX_PRACTICE_CHARS]
        language = detect_language(text)
        duration = int(self._duration.currentData()) or None
        self._session_ctx = (
            self.ctx.profile_id(), language,
            (self._title_edit.text().strip() or "Custom text")[:120])
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(text, self.ctx.layout_for(language),
                          time_limit_s=duration,
                          cursor_style=str(self.ctx.setting("cursor_style")),
                          headline=str(self.ctx.setting("headline_wpm")),
                          finish_title="Practice complete")

    def _record(self, result) -> None:
        if result.total_keystrokes == 0:
            return
        profile_id, language, category = self._session_ctx or (
            self.ctx.profile_id(),
            detect_language(self._editor.toPlainText()),
            self._title_edit.text().strip() or "Custom text")
        self._session_ctx = None
        self.ctx.record(kind="custom", language=language,
                        category=category, result=result,
                        profile_id=profile_id)
