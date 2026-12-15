"""30–60 Day Schedule page: day-by-day typing plan.

Choose a 30, 45 or 60-day plan (English or Bengali), a start date
and a daily minutes target. Every day lists concrete tasks — the
day's lesson(s) from the course, a drill, and checkpoint tests —
with accuracy/WPM guidance for the stage, rest/review days, and
one-click start buttons that jump to Learn / Accuracy / Tests.
Days are marked complete per profile (schema v4); missed days stay
open as catch-up and never break the plan.
"""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QMessageBox, QProgressBar, QPushButton, QScrollArea,
    QSpinBox, QVBoxLayout, QWidget,
)

from app.data.schedule_repository import SchedulePlan, ScheduleRepository
from app.engine.schedule import (
    PHASES, ScheduleDay, day_status, schedule_progress,
)
from app.ui.context import PageContext
from app.ui.shrink import shrink as _shrink

_STATUS_LABEL = {
    "done": "✓ Done",
    "today": "● Today",
    "overdue": "! Catch-up",
    "upcoming": "○ Upcoming",
}


class SchedulePage(QWidget):
    def __init__(self, ctx: PageContext, *, on_start_lesson=None,
                 on_start_drill=None, on_start_test=None, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self._on_start_lesson = on_start_lesson
        self._on_start_drill = on_start_drill
        self._on_start_test = on_start_test
        self._repo = ScheduleRepository(ctx.db)
        self._plan: SchedulePlan | None = None
        self._days: list[ScheduleDay] = []
        self._completed: set[int] = set()
        self._loading = False
        self._day_checkboxes: dict[int, QCheckBox] = {}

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

        title = QLabel("30–60 Day Schedule")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "A day-by-day plan from home row to exam-style tests. "
            "Pick a length, start today, and simply follow each day — "
            "missed days wait for you as catch-up.")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        title.setWordWrap(True)
        _shrink(title); _shrink(subtitle)
        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addWidget(self._build_setup_card())
        self._today_card = self._build_today_card()
        layout.addWidget(self._today_card)
        self._days_box = QVBoxLayout()
        self._days_box.setSpacing(10)
        layout.addLayout(self._days_box)
        layout.addStretch(1)

    # -- setup ---------------------------------------------------------
    def _build_setup_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        box = QVBoxLayout(card)
        box.setContentsMargins(18, 14, 18, 14)
        box.setSpacing(10)
        heading = QLabel("Your plan")
        heading.setObjectName("sectionTitle")
        box.addWidget(heading)

        # Two-column grid: a single row of four labelled controls
        # overflowed the page at the 900px minimum window width.
        controls = QGridLayout()
        controls.setSpacing(10)
        self._length = QComboBox()
        for days in (30, 45, 60):
            self._length.addItem(f"{days} days", days)
        self._length.setCurrentIndex(1)  # 45 days default
        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা (Bengali)", "bn")
        self._start_date = QDateEdit()
        self._start_date.setCalendarPopup(True)
        self._start_date.setDisplayFormat("dd MMM yyyy")
        self._start_date.setDate(QDate.currentDate())
        self._minutes = QSpinBox()
        self._minutes.setRange(5, 60)
        self._minutes.setValue(15)
        self._minutes.setSuffix(" min/day")
        for index, (label, widget) in enumerate((
                ("Length", self._length), ("Course", self._language),
                ("Start", self._start_date),
                ("Daily target", self._minutes))):
            row, col = divmod(index, 2)
            controls.addWidget(_shrink(QLabel(label)), row, col * 2)
            controls.addWidget(widget, row, col * 2 + 1)
        for widget in (self._length, self._language,
                       self._start_date, self._minutes):
            widget.setMinimumHeight(36)
            _shrink(widget)
            if isinstance(widget, QComboBox):
                widget.setSizeAdjustPolicy(
                    QComboBox.SizeAdjustPolicy
                    .AdjustToMinimumContentsLengthWithIcon)
                widget.setMinimumContentsLength(6)
        controls.setColumnStretch(1, 1)
        controls.setColumnStretch(3, 1)
        box.addLayout(controls)

        row = QHBoxLayout()
        self._start_btn = QPushButton("Start this schedule")
        self._start_btn.setObjectName("primary")
        self._start_btn.clicked.connect(self._start_plan)
        row.addWidget(_shrink(self._start_btn))
        self._setup_note = QLabel(
            "30 days = intensive · 45 days = steady (recommended) · "
            "60 days = gentle with more consolidation. Changing or "
            "restarting a plan never deletes lesson progress.")
        self._setup_note.setObjectName("muted")
        self._setup_note.setWordWrap(True)
        row.addWidget(self._setup_note, 1)
        box.addLayout(row)

        # Phase legend, colour-coded like the day cards below.
        legend = QGridLayout()
        legend.setSpacing(6)
        for index, (name, _blurb) in enumerate(PHASES):
            chip = QLabel(name)
            chip.setObjectName("phaseChip")
            chip.setProperty("phase", str(index))
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chip.setMinimumHeight(28)
            chip.setWordWrap(True)
            _shrink(chip)
            legend.addWidget(chip, index // 3, index % 3)
        box.addLayout(legend)
        return card

    def _build_today_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("heroCard")
        box = QVBoxLayout(card)
        box.setContentsMargins(20, 16, 20, 16)
        box.setSpacing(8)
        self._today_title = QLabel("")
        self._today_title.setWordWrap(True)
        self._today_title.setStyleSheet(
            "font-size: 15pt; font-weight: 800;")
        box.addWidget(self._today_title)
        self._today_detail = QLabel("")
        self._today_detail.setWordWrap(True)
        box.addWidget(self._today_detail)
        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        box.addWidget(self._progress)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self._today_lesson_btn = QPushButton("Start lesson")
        self._today_drill_btn = QPushButton("Start drill")
        self._today_test_btn = QPushButton("Start test")
        self._today_done_btn = QPushButton("Mark complete ✓")
        for btn in (self._today_lesson_btn, self._today_drill_btn,
                    self._today_test_btn, self._today_done_btn):
            buttons.addWidget(_shrink(btn))
        buttons.addStretch(1)
        box.addLayout(buttons)
        self._today_lesson_btn.clicked.connect(
            lambda: self._start_task("lesson"))
        self._today_drill_btn.clicked.connect(
            lambda: self._start_task("drill"))
        self._today_test_btn.clicked.connect(
            lambda: self._start_task("test"))
        self._today_done_btn.clicked.connect(self._toggle_next_day)
        return card

    # -- data ------------------------------------------------------------
    def refresh(self) -> None:
        profile_id = self.ctx.profile_id()
        self._plan = self._repo.active_plan(profile_id)
        self._loading = True
        try:
            if self._plan is not None:
                idx = self._length.findData(self._plan.length_days)
                if idx >= 0:
                    self._length.setCurrentIndex(idx)
                idx = self._language.findData(self._plan.language)
                if idx >= 0:
                    self._language.setCurrentIndex(idx)
                self._start_date.setDate(QDate(
                    self._plan.start_date.year,
                    self._plan.start_date.month,
                    self._plan.start_date.day))
                self._minutes.setValue(self._plan.daily_minutes)
                self._start_btn.setText("Restart / change schedule")
            else:
                language = str(self.ctx.setting("language") or "en")
                idx = self._language.findData(language)
                if idx >= 0:
                    self._language.setCurrentIndex(idx)
                self._start_date.setDate(QDate.currentDate())
                self._start_btn.setText("Start this schedule")
        finally:
            self._loading = False
        self._reload_days()

    def _reload_days(self) -> None:
        if self._plan is None:
            self._days = []
            self._completed = set()
        else:
            self._days = self._plan.days()
            self._completed = self._repo.completions(self._plan.id)
        self._render_today()
        self._render_days()

    def _start_plan(self) -> None:
        start = self._start_date.date().toPython()
        if self._plan is not None:
            answer = QMessageBox.question(
                self, "Restart schedule?",
                "Starting a new schedule replaces the current plan's "
                "day list and its ticked-off days. Your lesson "
                "progress, sessions and records are kept.\n\nContinue?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            self._plan = self._repo.create_plan(
                self.ctx.profile_id(),
                language=self._language.currentData(),
                length_days=int(self._length.currentData()),
                start_date=start,
                daily_minutes=int(self._minutes.value()))
        except ValueError as exc:
            QMessageBox.warning(self, "Schedule", str(exc))
            return
        self.refresh()

    # -- today / next-up ---------------------------------------------------
    def _progress_now(self):
        return schedule_progress(self._days, self._completed,
                                 date.today())

    def _render_today(self) -> None:
        if self._plan is None:
            self._today_title.setText("No schedule yet")
            self._today_detail.setText(
                "Choose 30, 45 or 60 days above and press "
                "“Start this schedule”. Day 1 begins with the home "
                "row and correct finger placement.")
            self._progress.setValue(0)
            self._progress.setFormat("0%")
            for btn in (self._today_lesson_btn, self._today_drill_btn,
                        self._today_test_btn, self._today_done_btn):
                btn.setVisible(False)
            return
        progress = self._progress_now()
        self._progress.setValue(progress.percent)
        self._progress.setFormat(
            f"{progress.completed_days}/{progress.total_days} days "
            f"· {progress.percent}%")
        nxt = progress.next_up
        if progress.finished or nxt is None:
            self._today_title.setText("★ Schedule complete — well done!")
            self._today_detail.setText(
                f"You finished all {progress.total_days} days. "
                "Start a new schedule above, or keep speed sharp "
                "with My Plan and timed tests.")
            for btn in (self._today_lesson_btn, self._today_drill_btn,
                        self._today_test_btn, self._today_done_btn):
                btn.setVisible(False)
            return
        today = date.today()
        when = "Today" if nxt.day_date == today else (
            "Catch-up" if nxt.day_date < today else
            nxt.day_date.strftime("%d %b"))
        self._today_title.setText(
            f"{when}: Day {nxt.day_number} of {progress.total_days} "
            f"— {nxt.title}")
        tasks = "  ·  ".join(
            f"{t.title} ({t.minutes} min)" if t.minutes else t.title
            for t in nxt.tasks)
        detail = (
            f"{nxt.phase_name} phase · about {nxt.minutes} minutes · "
            f"aim for {nxt.target_accuracy}% accuracy and "
            f"{nxt.target_wpm_low}–{nxt.target_wpm_high} WPM "
            f"(guidance, not a pass mark).\n{tasks}")
        if progress.overdue and nxt.day_date == today:
            detail += (f"\n{len(progress.overdue)} earlier day(s) are "
                       "still open — tick them off whenever you do them.")
        if progress.streak:
            detail += f"\nStreak: {progress.streak} scheduled day(s) in a row ✓"
        self._today_detail.setText(detail)
        kinds = {t.kind for t in nxt.tasks}
        self._today_lesson_btn.setVisible(
            "lesson" in kinds and self._on_start_lesson is not None)
        self._today_drill_btn.setVisible(
            bool(kinds & {"drill", "review"})
            and self._on_start_drill is not None)
        self._today_test_btn.setVisible(
            "test" in kinds and self._on_start_test is not None)
        self._today_done_btn.setVisible(True)
        self._today_done_btn.setText(
            f"Mark Day {nxt.day_number} complete ✓")

    def _next_day(self) -> ScheduleDay | None:
        if self._plan is None:
            return None
        return self._progress_now().next_up

    def _start_task(self, kind: str,
                    day: ScheduleDay | None = None) -> None:
        day = day or self._next_day()
        if day is None or self._plan is None:
            return
        language = self._plan.language
        for task in day.tasks:
            if kind == "lesson" and task.kind == "lesson" \
                    and task.lesson_id and self._on_start_lesson:
                self._on_start_lesson(task.lesson_id, language)
                return
            if kind == "drill" and task.kind in ("drill", "review") \
                    and self._on_start_drill:
                self._on_start_drill(task.drill_mode or "accuracy",
                                     language)
                return
            if kind == "test" and task.kind == "test" \
                    and self._on_start_test:
                self._on_start_test(task.test_seconds, language)
                return

    def _toggle_next_day(self) -> None:
        day = self._next_day()
        if day is None or self._plan is None:
            return
        self._repo.set_day_complete(self._plan, day.day_number, True)
        self._reload_days()

    # -- day list ------------------------------------------------------------
    def _render_days(self) -> None:
        while self._days_box.count():
            item = self._days_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                # Detach now: deleteLater alone leaves the old card
                # painted over the new list until the event loop
                # catches up (seen in screenshots after theme change).
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())
        self._day_checkboxes = {}
        if not self._days:
            return
        today = date.today()
        current_week = None
        for day in self._days:
            if day.week != current_week:
                current_week = day.week
                week_days = [d for d in self._days if d.week == current_week]
                phases = {d.phase_name for d in week_days}
                header = QLabel(
                    f"Week {current_week} · "
                    f"{week_days[0].day_date.strftime('%d %b')} – "
                    f"{week_days[-1].day_date.strftime('%d %b')} · "
                    + " → ".join(sorted(phases,
                                        key=lambda n: [p[0] for p in PHASES].index(n))))
                header.setObjectName("sectionTitle")
                header.setWordWrap(True)
                self._days_box.addWidget(_shrink(header))
            self._days_box.addWidget(self._day_card(day, today))

    def _clear_layout(self, layout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            if item.widget() is not None:
                item.widget().hide()
                item.widget().setParent(None)
                item.widget().deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def _day_card(self, day: ScheduleDay, today: date) -> QFrame:
        status = day_status(day, self._completed, today)
        card = QFrame()
        card.setObjectName("phaseCard")
        card.setProperty("phase", str(day.phase_index))
        box = QVBoxLayout(card)
        box.setContentsMargins(16, 10, 16, 10)
        box.setSpacing(4)

        header = QHBoxLayout()
        header.setSpacing(10)
        heading = QLabel(
            f"<b>Day {day.day_number}</b> · "
            f"{day.day_date.strftime('%a %d %b')} — {day.title}")
        heading.setWordWrap(True)
        header.addWidget(_shrink(heading), 1)
        chip = QLabel(day.phase_name)
        chip.setObjectName("phaseChip")
        chip.setProperty("phase", str(day.phase_index))
        chip.setWordWrap(True)
        header.addWidget(_shrink(chip))
        status_label = QLabel(_STATUS_LABEL[status])
        status_label.setObjectName(
            "success" if status == "done" else
            "warning" if status == "overdue" else "muted")
        status_label.setWordWrap(True)
        header.addWidget(_shrink(status_label))
        box.addLayout(header)

        task_lines = []
        for task in day.tasks:
            suffix = f" · {task.minutes} min" if task.minutes else ""
            task_lines.append(f"• {task.title}{suffix}")
        tasks_label = QLabel("\n".join(task_lines))
        tasks_label.setWordWrap(True)
        box.addWidget(_shrink(tasks_label))

        footer = QHBoxLayout()
        footer.setSpacing(10)
        target = QLabel(
            f"Aim: {day.target_accuracy}% accuracy · "
            f"{day.target_wpm_low}–{day.target_wpm_high} WPM · "
            f"about {day.minutes} min")
        target.setObjectName("muted")
        target.setWordWrap(True)
        footer.addWidget(_shrink(target), 1)
        kinds = {t.kind for t in day.tasks}
        if "lesson" in kinds and self._on_start_lesson is not None:
            start_btn = QPushButton("Start lesson")
            start_btn.setObjectName("secondary")
            start_btn.clicked.connect(
                lambda _c=False, d=day: self._start_task("lesson", d))
            footer.addWidget(_shrink(start_btn))
        checkbox = QCheckBox("Done")
        checkbox.setChecked(status == "done")
        checkbox.toggled.connect(
            lambda checked, n=day.day_number:
            self._set_day(n, checked))
        self._day_checkboxes[day.day_number] = checkbox
        footer.addWidget(_shrink(checkbox))
        box.addLayout(footer)
        return card

    def _set_day(self, day_number: int, complete: bool) -> None:
        if self._plan is None:
            return
        self._repo.set_day_complete(self._plan, day_number, complete)
        self._completed = self._repo.completions(self._plan.id)
        self._render_today()
        # Re-render statuses without rebuilding during the toggle
        # signal of a checkbox that is about to be deleted.
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self._render_days)
