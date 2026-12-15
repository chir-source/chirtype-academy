"""Schedule plan storage (schema v4).

Only plan parameters + per-day completion rows are stored; the
day-by-day schedule itself is regenerated deterministically by
app/engine/schedule.py. All input is validated before it reaches
SQL, and corrupt/hand-edited rows are ignored rather than crashing
the UI (same policy as settings).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.curriculum.loader import load_lessons
from app.data.db import Database, utc_now_iso
from app.engine.schedule import (
    ScheduleDay, generate_schedule, validate_plan,
)


@dataclass(frozen=True)
class SchedulePlan:
    id: int
    profile_id: int
    language: str
    length_days: int
    start_date: date
    daily_minutes: int

    def days(self) -> list[ScheduleDay]:
        lessons = [{"id": l.id, "title": l.title, "level": l.level}
                   for l in load_lessons(self.language)]
        return generate_schedule(
            length_days=self.length_days, language=self.language,
            start_date=self.start_date,
            daily_minutes=self.daily_minutes, lessons=lessons)


def _plan_from_row(row) -> SchedulePlan | None:
    try:
        validate_plan(row["length_days"], row["language"],
                      row["daily_minutes"])
        start = date.fromisoformat(str(row["start_date"]))
    except (ValueError, TypeError, KeyError, IndexError):
        return None  # corrupt row: ignore, never crash the UI
    return SchedulePlan(
        id=row["id"], profile_id=row["profile_id"],
        language=row["language"], length_days=row["length_days"],
        start_date=start, daily_minutes=row["daily_minutes"])


class ScheduleRepository:
    def __init__(self, db: Database):
        self.db = db

    def active_plan(self, profile_id: int,
                    language: str | None = None) -> SchedulePlan | None:
        """Most recent active plan (optionally for one language)."""
        if language is not None:
            rows = self.db.conn.execute(
                "SELECT * FROM schedule_plans WHERE profile_id=? "
                "AND language=? AND is_active=1 ORDER BY id DESC",
                (profile_id, language)).fetchall()
        else:
            rows = self.db.conn.execute(
                "SELECT * FROM schedule_plans WHERE profile_id=? "
                "AND is_active=1 ORDER BY id DESC",
                (profile_id,)).fetchall()
        for row in rows:
            plan = _plan_from_row(row)
            if plan is not None:
                return plan
        return None

    def create_plan(self, profile_id: int, *, language: str,
                    length_days: int, start_date: date,
                    daily_minutes: int) -> SchedulePlan:
        """Start (or restart/change) a plan. The previous plan for
        the same language is deactivated; lesson progress and other
        languages' plans are untouched."""
        validate_plan(length_days, language, daily_minutes)
        if not isinstance(start_date, date):
            raise ValueError("Start date must be a date.")
        with self.db.conn:
            self.db.conn.execute(
                "UPDATE schedule_plans SET is_active=0 "
                "WHERE profile_id=? AND language=? AND is_active=1",
                (profile_id, language))
            cur = self.db.conn.execute(
                "INSERT INTO schedule_plans (profile_id, language, "
                "length_days, start_date, daily_minutes, is_active, "
                "created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (profile_id, language, length_days,
                 start_date.isoformat(), daily_minutes, utc_now_iso()))
        plan = self.active_plan(profile_id, language)
        assert plan is not None and plan.id == cur.lastrowid
        return plan

    def completions(self, plan_id: int) -> set[int]:
        rows = self.db.conn.execute(
            "SELECT day_number FROM schedule_completions "
            "WHERE plan_id=?", (plan_id,)).fetchall()
        return {int(r[0]) for r in rows if 1 <= int(r[0]) <= 60}

    def set_day_complete(self, plan: SchedulePlan, day_number: int,
                         complete: bool) -> None:
        if not isinstance(day_number, int) \
                or isinstance(day_number, bool) \
                or not 1 <= day_number <= plan.length_days:
            raise ValueError(
                f"Day must be between 1 and {plan.length_days}.")
        with self.db.conn:
            if complete:
                self.db.conn.execute(
                    "INSERT INTO schedule_completions "
                    "(plan_id, day_number, completed_at) VALUES (?, ?, ?) "
                    "ON CONFLICT(plan_id, day_number) DO NOTHING",
                    (plan.id, day_number, utc_now_iso()))
            else:
                self.db.conn.execute(
                    "DELETE FROM schedule_completions "
                    "WHERE plan_id=? AND day_number=?",
                    (plan.id, day_number))
