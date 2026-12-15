"""Build today's personalised plan from the database (UI-side glue)."""

from __future__ import annotations

from datetime import date

from app.curriculum.loader import load_lessons
from app.data.repositories import StatisticsQueries, StatsRepository
from app.engine.adaptive import weak_fingers, weak_units
from app.engine.plan import DailyPlan, build_plan, weak_key_trend
from app.ui.context import PageContext

# Categories recorded for plan items, so completion today is honest.
PLAN_CATEGORIES = {
    "weak_drill": "My Plan · weak-key drill",
    "accuracy": "My Plan · accuracy drill",
    "test": "My Plan · 60s test",
}


def plan_for(ctx: PageContext, language: str) -> DailyPlan:
    queries = StatisticsQueries(ctx.db)
    profile_id = ctx.profile_id()
    layout = ctx.layout_for(language)
    weak = weak_units(queries.key_stat_rows(profile_id, language),
                      layout=layout)
    fingers = weak_fingers(queries.finger_stat_rows(profile_id, language))
    lessons = [{"id": l.id, "title": l.title, "level": l.level}
               for l in load_lessons(language)]
    statuses = queries.lesson_statuses(profile_id)
    summary = StatsRepository(ctx.db).dashboard(profile_id)
    today_sessions = queries.sessions_today(profile_id)
    done_kinds: set[str] = set()
    done_lessons: set[str] = set()
    for s in today_sessions:
        if s["kind"] == "test" and s["completed"]:
            done_kinds.add("test")
        category = s["category"] or ""
        if category == PLAN_CATEGORIES["weak_drill"]:
            done_kinds.add("plan_weak")
        elif category == PLAN_CATEGORIES["accuracy"]:
            done_kinds.add("plan_accuracy")
        if s["lesson_id"] and s["completed"]:
            done_lessons.add(s["lesson_id"])
    return build_plan(
        language=language, weak=weak, weak_finger_list=fingers,
        lessons=lessons, statuses=statuses,
        session_count=summary.session_count,
        avg_accuracy=summary.avg_accuracy,
        recent_accuracy=queries.recent_accuracy(profile_id, language),
        done_kinds_today=done_kinds,
        done_lesson_ids_today=done_lessons)


def trend_text(ctx: PageContext, language: str,
               weak_units_list) -> str:
    """'“s” errors 33% → 18% this week' for improving weak keys."""
    queries = StatisticsQueries(ctx.db)
    trends = weak_key_trend(
        queries.key_daily_rows(ctx.profile_id(), language), date.today())
    notes = []
    for unit in weak_units_list[:4]:
        trend = trends.get(unit.unit)
        if trend and abs(trend["delta"]) >= 0.03:
            arrow = "improving ↓" if trend["delta"] < 0 else "getting worse ↑"
            notes.append(
                f"“{unit.unit}” errors {trend['prior_rate'] * 100:.0f}% → "
                f"{trend['recent_rate'] * 100:.0f}% this week ({arrow})")
    return " · ".join(notes)


def taught_keys(language: str, statuses: dict[str, str]) -> list[str]:
    """Keys the course has introduced up to the recommended lesson."""
    lessons = load_lessons(language)
    allowed: list[str] = []
    for lesson in lessons:
        allowed = list(lesson.allowed_keys)
        if statuses.get(lesson.id) != "mastered":
            break
    return allowed
