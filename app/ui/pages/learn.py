"""Learn to Type: personalised plan + structured curriculum.

"My Plan" is generated from the learner's own weak keys/fingers,
lesson progress and recent accuracy (engine/plan.py) — every item
states its reason and starts in one click. Mastery gates guide,
they do not imprison: every lesson can be practised manually.
"""

from __future__ import annotations

import random

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QSplitter, QVBoxLayout, QWidget,
)

from app.curriculum.loader import Lesson, load_lessons
from app.data.repositories import StatisticsQueries
from app.engine.adaptive import weak_units
from app.engine.plan import PlanItem
from app.engine.textgen import generate, personalised_text
from app.ui.context import PageContext
from app.ui.plan_service import (
    PLAN_CATEGORIES, plan_for, taught_keys, trend_text,
)
from app.ui.widgets.finger_guide import FingerGuideDialog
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
        self._plan_ctx = None      # (profile, language, kind, category)
        self._refreshing = False
        self._last_exercise_index = 0
        self._next_lesson_id = None
        self._plan_buttons: list[QPushButton] = []
        self._next_plan_item: PlanItem | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 20, 28, 20)
        layout.setSpacing(10)
        title_row = QHBoxLayout()
        title = QLabel("Learn to Type")
        title.setObjectName("pageTitle")
        title_row.addWidget(title)
        title_row.addStretch(1)
        self._guide_btn = QPushButton("⌨ Finger guide")
        self._guide_btn.setToolTip(
            "Animated guide: which finger presses which key")
        title_row.addWidget(self._guide_btn)
        layout.addLayout(title_row)

        controls = QHBoxLayout()
        self._language = QComboBox()
        self._language.addItem("English course", "en")
        self._language.addItem("বাংলা কোর্স (Bengali course)", "bn")
        self._progress_label = QLabel("")
        self._progress_label.setObjectName("muted")
        self._progress_label.setWordWrap(True)
        controls.addWidget(QLabel("Course"))
        controls.addWidget(self._language)
        controls.addWidget(self._progress_label, 1)
        layout.addLayout(controls)

        # --- My Plan card -------------------------------------------
        self._plan_card = QFrame()
        self._plan_card.setObjectName("card")
        plan_box = QVBoxLayout(self._plan_card)
        plan_box.setContentsMargins(16, 10, 16, 10)
        plan_box.setSpacing(6)
        self._plan_title = QLabel("My Plan — today")
        self._plan_title.setObjectName("sectionTitle")
        plan_box.addWidget(self._plan_title)
        self._plan_focus = QLabel("")
        self._plan_focus.setWordWrap(True)
        plan_box.addWidget(self._plan_focus)
        self._plan_items_box = QVBoxLayout()
        self._plan_items_box.setSpacing(4)
        plan_box.addLayout(self._plan_items_box)
        self._plan_trend = QLabel("")
        self._plan_trend.setObjectName("muted")
        self._plan_trend.setWordWrap(True)
        plan_box.addWidget(self._plan_trend)
        layout.addWidget(self._plan_card)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self._list = QListWidget()
        self._list.setObjectName("plainList")
        self._list.setMinimumWidth(280)
        self._list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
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

        self._language.currentIndexChanged.connect(
            lambda _i: self.refresh(preserve=False))
        self._list.currentRowChanged.connect(self._select_row)
        self._start.clicked.connect(self._start_exercise)
        self._guide_btn.clicked.connect(self.open_finger_guide)
        self.runner.finished.connect(lambda r: self._record(r))
        self.runner.abandoned.connect(lambda r: self._record(r))
        self.runner.retry_requested.connect(self._retry)
        self.runner.continue_requested.connect(self._continue_next)
        self.runner.setup_requested.connect(
            lambda: self._start.setFocus())
        self.runner.state_changed.connect(self._on_runner_state)

    # ------------------------------------------------------------------
    def _on_runner_state(self, state: str) -> None:
        # One clear action row: while a session runs or its result is
        # shown, the big Start button (and objectives) hide so the
        # result panel gets the height and nothing duplicates.
        idle = state == "idle"
        self._start.setVisible(idle)
        self._objectives.setVisible(idle)
        self._plan_card.setVisible(idle)

    def open_finger_guide(self) -> None:
        language = self._language.currentData()
        dialog = FingerGuideDialog(
            self.ctx.palette(), layout=self.ctx.layout_for(language),
            reduce_motion=bool(self.ctx.setting("reduce_motion")),
            parent=self)
        dialog.exec()

    # ------------------------------------------------------------------
    def refresh(self, preserve: bool = True) -> None:
        keep_id = self._lesson.id if (preserve and self._lesson) else None
        keep_exercise = self._exercise_index if preserve else 0
        self._refreshing = True
        try:
            self._refresh_inner(keep_id, keep_exercise)
        finally:
            self._refreshing = False
        self._refresh_plan()

    def _refresh_plan(self) -> None:
        language = self._language.currentData()
        plan = plan_for(self.ctx, language)
        self._plan_title.setText(
            f"My Plan — today · about {plan.total_minutes} minutes · "
            f"{plan.done_count}/{len(plan.items)} done")
        self._plan_focus.setText(plan.focus)
        # Clear old item rows.
        while self._plan_items_box.count():
            item = self._plan_items_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._plan_buttons = []
        for plan_item in plan.items:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(10)
            mark = "✓ " if plan_item.done_today else "○ "
            text = QLabel(
                f"<b>{mark}{plan_item.title}</b> · {plan_item.minutes} min"
                f"<br><small>{plan_item.reason}</small>")
            text.setWordWrap(True)
            row_layout.addWidget(text, 1)
            button = QPushButton(
                "Done ✓" if plan_item.done_today else "Start")
            button.setEnabled(not plan_item.done_today)
            if not plan_item.done_today:
                button.setObjectName("primary")
            button.clicked.connect(
                lambda _c=False, it=plan_item: self._start_plan_item(it))
            row_layout.addWidget(button)
            self._plan_buttons.append(button)
            self._plan_items_box.addWidget(row)
        queries = StatisticsQueries(self.ctx.db)
        weak = weak_units(
            queries.key_stat_rows(self.ctx.profile_id(), language),
            layout=self.ctx.layout_for(language))
        trend = trend_text(self.ctx, language, weak)
        self._plan_trend.setText(trend)
        self._plan_trend.setVisible(bool(trend))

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
            item.setToolTip(
                f"Level {lesson.level} · {lesson.title}"
                + (f" — {badge}" if badge else ""))
            self._list.addItem(item)
            if recommended_row is None and status not in ("completed", "mastered"):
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

    def _show_lesson(self, lesson: Lesson) -> None:
        self._lesson = lesson
        self._lesson_title.setText(f"Level {lesson.level} · {lesson.title}")
        objectives = "\n".join(f"• {o}" for o in lesson.objectives)
        self._objectives.setText(
            f"{objectives}\n\n{lesson.instructions}\n"
            f"Exercise {self._exercise_index + 1} of {len(lesson.exercises)}.")

    def _select_row(self, row: int) -> None:
        item = self._list.item(row)
        if item is None:
            return
        lesson_id = item.data(Qt.ItemDataRole.UserRole)
        if not lesson_id:
            return
        lessons = {l.id: l for l in load_lessons(self._language.currentData())}
        lesson = lessons.get(lesson_id)
        if lesson is None:
            return
        if not self._refreshing:
            self._exercise_index = 0
            self._start.setText("Start exercise 1")
        self._show_lesson(lesson)

    def start_lesson_by_id(self, lesson_id: str, language: str) -> bool:
        """One-click start from the schedule: switch course, select
        the lesson and begin its first exercise."""
        idx = self._language.findData(language)
        if idx >= 0 and idx != self._language.currentIndex():
            self._language.setCurrentIndex(idx)  # triggers refresh
        else:
            self.refresh(preserve=False)
        for row in range(self._list.count()):
            if self._list.item(row).data(
                    Qt.ItemDataRole.UserRole) == lesson_id:
                self._list.setCurrentRow(row)
                self._exercise_index = 0
                self._start_exercise()
                return True
        return False

    # -- plan items ------------------------------------------------------
    def _start_plan_item(self, item: PlanItem) -> None:
        language = self._language.currentData()
        if item.kind == "guide":
            self.open_finger_guide()
            return
        if item.kind == "lesson" and item.lesson_id:
            for row in range(self._list.count()):
                if self._list.item(row).data(
                        Qt.ItemDataRole.UserRole) == item.lesson_id:
                    self._list.setCurrentRow(row)
                    break
            self._exercise_index = 0
            self._start_exercise()
            return
        rng = random.Random()
        queries = StatisticsQueries(self.ctx.db)
        statuses = queries.lesson_statuses(self.ctx.profile_id())
        if item.kind == "weak_drill":
            text = personalised_text(
                taught_keys(language, statuses), list(item.weak_units),
                language, word_count=40, rng=rng)
            kind, category = "drill", PLAN_CATEGORIES["weak_drill"]
            title = "Weak-key drill complete"
            limit = None
        elif item.kind == "accuracy":
            weak = [u.unit for u in weak_units(
                queries.key_stat_rows(self.ctx.profile_id(), language),
                layout=self.ctx.layout_for(language))]
            text = personalised_text(
                taught_keys(language, statuses), weak,
                language, word_count=32, rng=rng)
            kind, category = "drill", PLAN_CATEGORIES["accuracy"]
            title = "Accuracy drill complete"
            limit = None
        else:  # 60-second test
            text = generate("common_words", language, 220, rng)
            kind, category = "test", PLAN_CATEGORIES["test"]
            title = "Test complete"
            limit = 60
        self._plan_ctx = (self.ctx.profile_id(), language, kind, category,
                          limit)
        self._session_ctx = None
        self._lesson_title.setText(item.title)
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(
            text, self.ctx.layout_for(language), time_limit_s=limit,
            cursor_style=str(self.ctx.setting("cursor_style")),
            headline=str(self.ctx.setting("headline_wpm")),
            finish_title=title)

    # -- lesson exercises --------------------------------------------------
    def _retry(self) -> None:
        if self._plan_ctx is not None:
            # Re-run the same plan drill type with fresh text.
            kind = self._plan_ctx[2]
            category = self._plan_ctx[3]
            item_kind = ("weak_drill" if "weak" in category else
                         "accuracy" if kind == "drill" else "test")
            self._start_plan_item(PlanItem(
                kind=item_kind, title=category, reason="", minutes=0,
                weak_units=tuple(
                    u.unit for u in weak_units(
                        StatisticsQueries(self.ctx.db).key_stat_rows(
                            self.ctx.profile_id(),
                            self._language.currentData()),
                        layout=self.ctx.layout_for(
                            self._language.currentData()))[:4])))
            return
        self._exercise_index = self._last_exercise_index
        self._start_exercise()

    def start_next_practice(self) -> bool:
        """Dashboard one-click: first unfinished plan practice."""
        language = str(self.ctx.setting("language") or "en")
        idx = self._language.findData(language)
        if idx >= 0 and idx != self._language.currentIndex():
            self._language.setCurrentIndex(idx)
        else:
            self.refresh(preserve=False)
        plan = plan_for(self.ctx, self._language.currentData())
        for item in plan.items:
            if not item.done_today and item.kind != "guide":
                self._start_plan_item(item)
                return True
        # All today's plan done: a fresh accuracy practice, never
        # silently repeat the completed lesson.
        self._start_plan_item(PlanItem(
            kind="accuracy", title="Accuracy drill (slow & exact)",
            reason="", minutes=4, mode="accuracy"))
        return True

    def _continue_next(self) -> None:
        if self._next_plan_item is not None:
            item, self._next_plan_item = self._next_plan_item, None
            self._start_plan_item(item)
            return
        if self._next_lesson_id:
            for row in range(self._list.count()):
                if self._list.item(row).data(
                        Qt.ItemDataRole.UserRole) == self._next_lesson_id:
                    self._list.setCurrentRow(row)
                    break
            self._next_lesson_id = None
            self._exercise_index = 0
        self._start_exercise()

    def _start_exercise(self) -> None:
        if self._lesson is None:
            return
        self._plan_ctx = None
        self._last_exercise_index = self._exercise_index
        lesson = self._lesson
        base_text = lesson.exercises[
            self._exercise_index % len(lesson.exercises)]
        # Personalise: if the learner's weak keys are among this
        # lesson's taught keys, blend in a personalised passage that
        # over-uses them (still only taught keys).
        queries = StatisticsQueries(self.ctx.db)
        weak = [u.unit for u in weak_units(
            queries.key_stat_rows(self.ctx.profile_id(), lesson.language),
            layout=self.ctx.layout_for(lesson.language))
            if u.unit in lesson.allowed_keys]
        text = base_text
        if weak:
            extra = personalised_text(
                list(lesson.allowed_keys), weak, lesson.language,
                word_count=18, rng=random.Random())
            text = f"{base_text} {extra}"
        self._session_ctx = (self.ctx.profile_id(), lesson)
        self.runner.set_palette(self.ctx.palette())
        self.runner.start(
            text, self.ctx.layout_for(lesson.language),
            cursor_style=str(self.ctx.setting("cursor_style")),
            headline=str(self.ctx.setting("headline_wpm")),
            finish_title="Exercise complete")

    def _record(self, result) -> None:
        if self._plan_ctx is not None:
            profile_id, language, kind, category, limit = self._plan_ctx
            if result.total_keystrokes > 0:
                self.ctx.record(
                    kind=kind, language=language, category=category,
                    result=result, profile_id=profile_id,
                    target_duration_s=limit)
            self._plan_ctx = None
            self.refresh(preserve=True)
            if result.completed:
                plan = plan_for(self.ctx, language)
                nxt = next((i for i in plan.items
                            if not i.done_today and i.kind != "guide"),
                           None)
                if nxt is None:
                    nxt = PlanItem(
                        kind="accuracy",
                        title="Accuracy drill (slow & exact)",
                        reason="", minutes=4, mode="accuracy")
                    self.runner.set_result_note(
                        "★ Today's plan complete — extra practice is ready.")
                self._next_plan_item = nxt
                label = nxt.title
                if len(label) > 34:
                    label = label[:33] + "…"
                self.runner.set_continue_label(f"Next: {label}")
            else:
                self._next_plan_item = None
                self.runner.set_continue_label(None)
            return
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
                self.runner.set_result_note(
                    "★ Lesson complete — next lesson unlocked in your plan.")
            else:
                self.runner.set_continue_label(None)
                self.runner.set_result_note(
                    "Course complete — well done!")
        else:
            self.runner.set_continue_label(None)
        self.refresh(preserve=True)
