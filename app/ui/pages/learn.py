"""Learn to Type: structured curriculum with mastery gates.

Gates guide, they do not imprison: every lesson can be practised
manually; the recommended next lesson is the first unmastered one.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from app.curriculum.loader import Lesson, load_lessons
from app.data.repositories import StatisticsQueries
from app.ui.context import PageContext
from app.ui.widgets.session_runner import SessionRunner

LEVEL_NAMES = {1: "Beginner", 2: "Elementary", 3: "Intermediate",
               4: "Advanced", 5: "Professional"}
STATUS_BADGE = {"mastered": "★ mastered", "completed": "✓ completed",
                "in_progress": "… in progress", "available": ""}


class LearnPage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._lesson: Lesson | None = None
        self._exercise_index = 0
        self._session_ctx = None
        self._refreshing = False
        self._last_exercise_index = 0
        self._next_lesson_id = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Learn to Type")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        controls = QHBoxLayout()
        self._language = QComboBox()
        self._language.addItem("English course", "en")
        self._language.addItem("বাংলা কোর্স (Bengali course)", "bn")
        self._progress_label = QLabel("")
        self._progress_label.setObjectName("muted")
        controls.addWidget(QLabel("Course"))
        controls.addWidget(self._language)
        controls.addWidget(self._progress_label)
        controls.addStretch(1)
        layout.addLayout(controls)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self._list = QListWidget()
        self._list.setObjectName("plainList")
        self._list.setMinimumWidth(300)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        splitter.addWidget(self._list)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(12, 0, 0, 0)
        self._lesson_title = QLabel("Select a lesson")
        self._lesson_title.setObjectName("sectionTitle")
        self._lesson_title.setWordWrap(True)
        self._objectives = QLabel("")
        self._objectives.setWordWrap(True)
        self._objectives.setObjectName("muted")
        self._start = QPushButton("Start exercise")
        self._start.setObjectName("primary")
        self.runner = SessionRunner(ctx.sound)
        right_layout.addWidget(self._lesson_title)
        right_layout.addWidget(self._objectives)
        right_layout.addWidget(self._start)
        right_layout.addWidget(self.runner, 1)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

        self._language.currentIndexChanged.connect(lambda _i: self.refresh(preserve=False))
        self._list.currentRowChanged.connect(self._select_row)
        self._start.clicked.connect(self._start_exercise)
        self.runner.finished.connect(lambda r: self._record(r))
        self.runner.abandoned.connect(lambda r: self._record(r))
        self.runner.retry_requested.connect(self._retry_exercise)
        self.runner.continue_requested.connect(self._continue_next)
        self.runner.setup_requested.connect(
            lambda: self._start.setFocus())

    # ------------------------------------------------------------------
    def refresh(self, preserve: bool = True) -> None:
        # preserve=True keeps the selected lesson + exercise position
        # (used after recording, so exercise 2 actually follows 1).
        keep_id = self._lesson.id if (preserve and self._lesson) else None
        keep_exercise = self._exercise_index if preserve else 0
        self._refreshing = True
        try:
            self._refresh_inner(keep_id, keep_exercise)
        finally:
            self._refreshing = False

    def _refresh_inner(self, keep_id, keep_exercise) -> None:
        language = self._language.currentData()
        lessons = load_lessons(language)
        statuses = StatisticsQueries(self.ctx.db).lesson_statuses(
            self.ctx.profile_id())
        self._list.clear()
        current_level = None
        recommended_row = None
        done = 0
        for lesson in lessons:
            if lesson.level != current_level:
                current_level = lesson.level
                header = QListWidgetItem(
                    f"Level {lesson.level} — {LEVEL_NAMES.get(lesson.level, '')}")
                header.setFlags(Qt.ItemFlag.NoItemFlags)
                font = header.font()
                font.setBold(True)
                header.setFont(font)
                self._list.addItem(header)
            status = statuses.get(lesson.id, "available")
            if status in ("completed", "mastered"):
                done += 1
            badge = STATUS_BADGE.get(status, "")
            item = QListWidgetItem(
                f"  {lesson.title}" + (f"   {badge}" if badge else ""))
            item.setData(Qt.ItemDataRole.UserRole, lesson.id)
            self._list.addItem(item)
            if recommended_row is None and status != "mastered":
                recommended_row = self._list.count() - 1
        self._progress_label.setText(
            f"{done} of {len(lessons)} lessons completed · ★ = mastered. "
            "Any lesson may be practised at any time.")
        target_row = recommended_row
        if keep_id:
            for row in range(self._list.count()):
                if self._list.item(row).data(Qt.ItemDataRole.UserRole) == keep_id:
                    target_row = row
                    break
        if target_row is not None:
            self._list.setCurrentRow(target_row)
        if keep_id:
            self._exercise_index = keep_exercise
            total = len(self._lesson.exercises) if self._lesson else 1
            self._start.setText(
                f"Start exercise {min(keep_exercise, total - 1) + 1}")

    def _select_row(self, row: int) -> None:
        if self._refreshing:
            # Still update lesson pointer without resetting exercise.
            item = self._list.item(row)
            lesson_id = item.data(Qt.ItemDataRole.UserRole) if item else None
            if lesson_id:
                lessons = {l.id: l for l in
                           load_lessons(self._language.currentData())}
                self._lesson = lessons.get(lesson_id)
                if self._lesson:
                    self._lesson_title.setText(
                        f"Level {self._lesson.level} · {self._lesson.title}")
                    objectives = "\n".join(
                        f"• {o}" for o in self._lesson.objectives)
                    self._objectives.setText(
                        f"{objectives}\n\n{self._lesson.instructions}")
            return
        item = self._list.item(row)
        if item is None:
            return
        lesson_id = item.data(Qt.ItemDataRole.UserRole)
        if not lesson_id:
            return
        lessons = {l.id: l for l in load_lessons(self._language.currentData())}
        self._lesson = lessons.get(lesson_id)
        self._exercise_index = 0
        if self._lesson:
            self._lesson_title.setText(
                f"Level {self._lesson.level} · {self._lesson.title}")
            objectives = "\n".join(f"• {o}" for o in self._lesson.objectives)
            self._objectives.setText(
                f"{objectives}\n\n{self._lesson.instructions}\n"
                f"Exercise 1 of {len(self._lesson.exercises)}.")
            self._start.setText("Start exercise 1")

    def _retry_exercise(self) -> None:
        # Try again = the exercise just finished, even though
        # _record already advanced the index for Continue.
        self._exercise_index = self._last_exercise_index
        self._start_exercise()

    def _continue_next(self) -> None:
        if self._next_lesson_id:
            for row in range(self._list.count()):
                if self._list.item(row).data(
                        Qt.ItemDataRole.UserRole) == self._next_lesson_id:
                    self._list.setCurrentRow(row)
                    break
            self._next_lesson_id = None
        self._start_exercise()

    def _start_exercise(self) -> None:
        if self._lesson is None:
            return
        self._last_exercise_index = self._exercise_index
        text = self._lesson.exercises[
            self._exercise_index % len(self._lesson.exercises)]
        self._session_ctx = (self.ctx.profile_id(), self._lesson)
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(
            text, self.ctx.layout_for(self._lesson.language),
            cursor_style=str(self.ctx.setting("cursor_style")),
            headline=str(self.ctx.setting("headline_wpm")),
            finish_title="Exercise complete")

    def _record(self, result) -> None:
        profile_id, lesson = self._session_ctx or (
            self.ctx.profile_id(), self._lesson)
        self._session_ctx = None
        if lesson is None or result.total_keystrokes == 0:
            return
        self.ctx.record(
            kind="lesson", language=lesson.language,
            category=lesson.title, result=result, profile_id=profile_id,
            lesson_id=lesson.id, lesson_level=lesson.level)
        self._next_lesson_id = None
        if result.completed and \
                self._exercise_index + 1 < len(lesson.exercises):
            self._exercise_index += 1
            self.runner.set_continue_label(
                f"Next exercise ({self._exercise_index + 1} of "
                f"{len(lesson.exercises)})")
        elif result.completed:
            lessons = load_lessons(lesson.language)
            ids = [l.id for l in lessons]
            if lesson.id in ids and ids.index(lesson.id) + 1 < len(ids):
                self._next_lesson_id = ids[ids.index(lesson.id) + 1]
                self.runner.set_continue_label("Next lesson")
            else:
                self.runner.set_continue_label(None)
                self.runner.set_result_note(
                    "Course complete — well done!")
        else:
            self.runner.set_continue_label(None)
        self.refresh(preserve=True)
