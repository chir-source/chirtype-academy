"""Dashboard page: real statistics from the database, honest empty states."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from app.data.repositories import DashboardSummary, StatsRepository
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
    card = StatCard(label)
    parent_layout.addWidget(card, row, col)
    return card


class DashboardPage(QWidget):
    def __init__(self, stats: StatsRepository, ctx=None,
                 on_open_plan=None, parent=None):
        super().__init__(parent)
        self._stats = stats
        self._ctx = ctx
        self._on_open_plan = on_open_plan
        self._profile_id: int | None = None
        self._profile_name = ""
        self._palette: Palette | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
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
        plan_title_row.addWidget(plan_title)
        plan_title_row.addStretch(1)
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

        # Recommendation
        rec_card = QFrame()
        rec_card.setObjectName("card")
        rec_layout = QVBoxLayout(rec_card)
        rec_layout.setContentsMargins(18, 14, 18, 14)
        rec_title = QLabel("Learning recommendation")
        rec_title.setObjectName("sectionTitle")
        self._recommendation = QLabel("")
        self._recommendation.setWordWrap(True)
        rec_layout.addWidget(rec_title)
        rec_layout.addWidget(self._recommendation)
        layout.addWidget(rec_card)

        # Recent results
        recent_title = QLabel("Recent results")
        recent_title.setObjectName("sectionTitle")
        self._recent = QListWidget()
        self._recent.setObjectName("plainList")
        self._recent.setMinimumHeight(120)
        layout.addWidget(recent_title)
        layout.addWidget(self._recent)
        layout.addStretch(1)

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
