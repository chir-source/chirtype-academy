"""Dashboard page: real statistics from the database, honest empty states."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from app.data.repositories import DashboardSummary, StatsRepository
from app.ui.shrink import shrink
from app.ui.theme import Palette
from app.ui.widgets.charts import WeeklyBarChart
from app.ui.widgets.stat_card import StatCard


def format_duration(seconds: float) -> str:
    seconds = int(round(seconds))
    if seconds < 60:
        return f"{seconds}s"
    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m {secs:02d}s" if secs else f"{minutes}m"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes:02d}m"


def _card(parent_layout, row, col, label) -> StatCard:
    card = StatCard(label, tint=row * 4 + col)
    parent_layout.addWidget(card, row, col)
    return card


class DashboardPage(QWidget):
    def __init__(self, stats: StatsRepository, ctx=None,
                 on_open_plan=None, on_open_schedule=None,
                 on_start_next=None, parent=None):
        super().__init__(parent)
        self._stats = stats
        self._ctx = ctx
        self._on_open_plan = on_open_plan
        self._on_open_schedule = on_open_schedule
        self._on_start_next = on_start_next
        self._profile_id: int | None = None
        self._profile_name = ""
        self._palette: Palette | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        # Dashboard must fit the window width; wider Windows fonts
        # must wrap/shrink content, never push it off-screen.
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        self._title = QLabel("Dashboard")
        self._title.setObjectName("pageTitle")
        self._subtitle = QLabel("")
        self._subtitle.setObjectName("pageSubtitle")
        self._subtitle.setWordWrap(True)
        self._title.setWordWrap(True)
        layout.addWidget(self._title)
        layout.addWidget(self._subtitle)

        grid = QGridLayout()
        grid.setSpacing(12)
        self._practice = _card(grid, 0, 0, "Total practice time")
        self._current_wpm = _card(grid, 0, 1, "Current speed")
        self._best_wpm = _card(grid, 0, 2, "Best speed")
        self._accuracy = _card(grid, 0, 3, "Average accuracy")
        self._words = _card(grid, 1, 0, "Total words typed")
        self._lessons = _card(grid, 1, 1, "Lessons completed")
        self._level = _card(grid, 1, 2, "Current level")
        self._streak = _card(grid, 1, 3, "Daily streak")
        for col in range(4):
            grid.setColumnStretch(col, 1)
        layout.addLayout(grid)

        # Weekly progress
        weekly_card = QFrame()
        weekly_card.setObjectName("card")
        weekly_layout = QVBoxLayout(weekly_card)
        weekly_layout.setContentsMargins(18, 14, 18, 10)
        weekly_title = QLabel("Weekly progress — practice minutes per day")
        weekly_title.setObjectName("sectionTitle")
        self._weekly_hint = QLabel("")
        self._weekly_hint.setObjectName("muted")
        self._weekly_hint.setWordWrap(True)
        weekly_title.setWordWrap(True)
        self._chart = WeeklyBarChart()
        weekly_layout.addWidget(weekly_title)
        weekly_layout.addWidget(self._weekly_hint)
        weekly_layout.addWidget(self._chart)
        layout.addWidget(weekly_card)

        # Today's personalised plan (summary; full plan in Learn)
        plan_card = QFrame()
        plan_card.setObjectName("card")
        plan_layout = QVBoxLayout(plan_card)
        plan_layout.setContentsMargins(18, 14, 18, 14)
        plan_title_row = QHBoxLayout()
        plan_title = QLabel("My Plan — today")
        plan_title.setObjectName("sectionTitle")
        plan_title.setWordWrap(True)
        plan_title_row.addWidget(plan_title)
        plan_title_row.addStretch(1)
        self._start_next_btn = QPushButton("▶ Start next practice")
        self._start_next_btn.setObjectName("primary")
        self._start_next_btn.setToolTip(
            "Start the next unfinished practice in today's plan")
        plan_title_row.addWidget(self._start_next_btn)
        self._open_plan_btn = QPushButton("Open my plan")
        self._open_plan_btn.setObjectName("primary")
        plan_title_row.addWidget(self._open_plan_btn)
        plan_layout.addLayout(plan_title_row)
        self._plan_summary = QLabel("")
        self._plan_summary.setWordWrap(True)
        plan_layout.addWidget(self._plan_summary)
        layout.addWidget(plan_card)
        if on_open_plan is not None:
            self._open_plan_btn.clicked.connect(on_open_plan)
        else:
            self._open_plan_btn.setVisible(False)
        if on_start_next is not None:
            self._start_next_btn.clicked.connect(on_start_next)
        else:
            self._start_next_btn.setVisible(False)

        # 30-60 day schedule summary
        schedule_card = QFrame()
        schedule_card.setObjectName("phaseCard")
        schedule_card.setProperty("phase", "1")
        schedule_layout = QVBoxLayout(schedule_card)
        schedule_layout.setContentsMargins(18, 14, 18, 14)
        schedule_title_row = QHBoxLayout()
        schedule_title = QLabel("30–60 Day Schedule")
        schedule_title.setObjectName("sectionTitle")
        schedule_title.setWordWrap(True)
        schedule_title_row.addWidget(schedule_title)
        schedule_title_row.addStretch(1)
        self._open_schedule_btn = QPushButton("Open schedule")
        self._open_schedule_btn.setObjectName("secondary")
        schedule_title_row.addWidget(self._open_schedule_btn)
        schedule_layout.addLayout(schedule_title_row)
        self._schedule_summary = QLabel("")
        self._schedule_summary.setWordWrap(True)
        schedule_layout.addWidget(self._schedule_summary)
        layout.addWidget(schedule_card)
        if on_open_schedule is not None:
            self._open_schedule_btn.clicked.connect(on_open_schedule)
        else:
            self._open_schedule_btn.setVisible(False)

        # Recommendation
        rec_card = QFrame()
        rec_card.setObjectName("card")
        rec_layout = QVBoxLayout(rec_card)
        rec_layout.setContentsMargins(18, 14, 18, 14)
        rec_title = QLabel("Learning recommendation")
        rec_title.setObjectName("sectionTitle")
        rec_title.setWordWrap(True)
        self._recommendation = QLabel("")
        self._recommendation.setWordWrap(True)
        rec_layout.addWidget(rec_title)
        rec_layout.addWidget(self._recommendation)
        layout.addWidget(rec_card)

        # Recent results
        recent_title = QLabel("Recent results")
        recent_title.setObjectName("sectionTitle")
        recent_title.setWordWrap(True)
        self._recent = QListWidget()
        self._recent.setObjectName("plainList")
        self._recent.setMinimumHeight(120)
        self._recent.setWordWrap(True)
        self._recent.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(recent_title)
        layout.addWidget(self._recent)
        # Windows CI regression: Segoe UI metrics made the plan-card
        # row (title + Start next + Open my plan) force the whole
        # dashboard wider than the 900px minimum window, pushing the
        # title label to x=895 on a 678px page. Let every dashboard
        # control shrink below its text width, as other pages do.
        shrink(content)
        for widget in content.findChildren(QWidget):
            shrink(widget)
        layout.addStretch(1)

    def _refresh_schedule_summary(self) -> None:
        if self._ctx is None or self._profile_id is None:
            self._schedule_summary.setText(
                "Choose a 30, 45 or 60-day plan and follow it day by day.")
            return
        from datetime import date as _date

        from app.data.schedule_repository import ScheduleRepository
        from app.engine.schedule import schedule_progress
        plan = ScheduleRepository(self._ctx.db).active_plan(
            self._profile_id)
        if plan is None:
            self._schedule_summary.setText(
                "No schedule yet — start a 30, 45 or 60-day plan and "
                "know exactly what to practise each day.")
            return
        repo = ScheduleRepository(self._ctx.db)
        days = plan.days()
        progress = schedule_progress(
            days, repo.completions(plan.id), _date.today())
        lang = "Bengali" if plan.language == "bn" else "English"
        lines = [f"{plan.length_days}-day {lang} plan · "
                 f"{progress.completed_days}/{progress.total_days} days "
                 f"done ({progress.percent}%) · "
                 f"streak {progress.streak} day(s)"]
        if progress.finished:
            lines.append("★ Schedule complete — start a new plan any time.")
        elif progress.next_up is not None:
            nxt = progress.next_up
            when = ("Today" if nxt.day_date == _date.today()
                    else nxt.day_date.strftime("%d %b"))
            lines.append(f"{when}: Day {nxt.day_number} — {nxt.title} "
                         f"(about {nxt.minutes} min)")
        if progress.overdue:
            lines.append(
                f"{len(progress.overdue)} earlier day(s) still open — "
                "no problem, just continue from the next one.")
        self._schedule_summary.setText("\n".join(lines))

    # ------------------------------------------------------------------
    def set_profile(self, profile_id: int, profile_name: str) -> None:
        self._profile_id = profile_id
        self._profile_name = profile_name
        self.refresh()

    def set_palette(self, palette: Palette) -> None:
        self._palette = palette
        self.refresh()

    def refresh(self) -> None:
        if self._profile_id is None:
            return
        summary = self._stats.dashboard(self._profile_id)
        self._apply(summary)

    def _apply(self, s: DashboardSummary) -> None:
        self._subtitle.setText(
            f"Welcome back, {self._profile_name}." if s.session_count
            else f"Welcome, {self._profile_name}. Your typing journey starts here."
        )
        self._practice.set_value(
            format_duration(s.total_practice_s) if s.total_practice_s else "0m",
            f"{s.session_count} session{'s' if s.session_count != 1 else ''} recorded",
        )
        self._current_wpm.set_value(
            f"{s.current_wpm:.0f} WPM" if s.current_wpm is not None else "—",
            "Most recent completed session" if s.current_wpm is not None
            else "No completed session yet",
        )
        self._best_wpm.set_value(
            f"{s.best_wpm:.0f} WPM" if s.best_wpm is not None else "—",
            "Personal best (net WPM)" if s.best_wpm is not None
            else "No completed session yet",
        )
        self._accuracy.set_value(
            f"{s.avg_accuracy:.1f}%" if s.avg_accuracy is not None else "—",
            "Correct keystrokes overall" if s.avg_accuracy is not None
            else "Nothing typed yet",
        )
        self._words.set_value(f"{s.total_words:,.0f}", "5 characters = 1 word")
        self._lessons.set_value(
            str(s.lessons_completed),
            "Start in Learn to Type" if s.lessons_completed == 0 else "Completed or mastered",
        )
        level_names = {1: "Beginner", 2: "Elementary", 3: "Intermediate",
                       4: "Advanced", 5: "Professional"}
        self._level.set_value(
            f"Level {s.current_level}",
            level_names.get(s.current_level, ""),
        )
        self._streak.set_value(
            f"{s.streak_days} day{'s' if s.streak_days != 1 else ''}",
            "Keep it going today" if s.streak_days else "Practise today to start one",
        )

        if self._palette is not None:
            self._chart.set_data(s.weekly_minutes, s.weekly_labels, self._palette)
        if s.this_week_s or s.last_week_s:
            self._weekly_hint.setText(
                f"This week: {format_duration(s.this_week_s)} · "
                f"Last week: {format_duration(s.last_week_s)}"
            )
        else:
            self._weekly_hint.setText("No practice recorded in the last two weeks yet.")
        self._recommendation.setText(s.recommendation)
        if self._ctx is not None:
            from app.ui.plan_service import plan_for
            language = str(self._ctx.setting("language") or "en")
            plan = plan_for(self._ctx, language)
            lines = [plan.focus]
            for item in plan.items:
                mark = "✓" if item.done_today else "○"
                lines.append(f"{mark} {item.title} · {item.minutes} min")
            lines.append(
                f"{plan.done_count}/{len(plan.items)} done · "
                f"about {plan.total_minutes} minutes total.")
            self._plan_summary.setText("\n".join(lines))
            nxt = next((i for i in plan.items
                        if not i.done_today and i.kind != "guide"), None)
            self._start_next_btn.setText(
                "▶ Start next practice" if nxt else
                "▶ Start extra practice")
            self._start_next_btn.setToolTip(
                f"Next: {nxt.title}" if nxt else
                "Today's plan is complete — start an accuracy drill")

        self._refresh_schedule_summary()
        self._recent.clear()
        if not s.recent_sessions:
            item = QListWidgetItem(
                "No sessions yet. Completed practice, lessons and tests will appear here."
            )
            self._recent.addItem(item)
        for session in s.recent_sessions:
            when = session.started_at
            try:
                when = datetime.fromisoformat(session.started_at).astimezone().strftime(
                    "%d %b %Y, %H:%M"
                )
            except ValueError:
                pass
            label = session.kind.capitalize()
            if session.category:
                label += f" · {session.category}"
            lang = "Bengali" if session.language == "bn" else "English"
            status = "" if session.completed else " · unfinished"
            self._recent.addItem(QListWidgetItem(
                f"{when}   {label} ({lang})   {session.net_wpm:.0f} WPM   "
                f"{session.accuracy:.1f}% accuracy   "
                f"{format_duration(session.duration_s)}{status}"
            ))
