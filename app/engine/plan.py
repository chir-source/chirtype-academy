"""Personalised daily learning plan (pure Python, explainable).

The plan is generated from the user's own data — weak keys/fingers,
lesson progress, recent accuracy and what was already done today —
and every item carries the reason it was chosen, so the learner can
see *why* they are practising something. No invented weaknesses:
a new user gets an honest starter plan.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.engine.adaptive import WeakFinger, WeakUnit
from app.engine.layouts import FINGER_NAMES


@dataclass
class PlanItem:
    kind: str            # guide | weak_drill | lesson | accuracy | test
    title: str
    reason: str
    minutes: int
    done_today: bool = False
    lesson_id: str | None = None
    weak_units: tuple[str, ...] = ()
    mode: str = ""       # drill/test mode key for the UI


@dataclass
class DailyPlan:
    items: list[PlanItem] = field(default_factory=list)
    focus: str = ""          # one-line summary of today's focus
    difficulty: str = "steady"   # accuracy_first | steady | speed_push
    difficulty_reason: str = ""

    @property
    def total_minutes(self) -> int:
        return sum(i.minutes for i in self.items)

    @property
    def done_count(self) -> int:
        return sum(1 for i in self.items if i.done_today)


def difficulty_for(avg_accuracy: float | None,
                   recent_accuracy: float | None = None) -> tuple[str, str]:
    """Adjust difficulty from accuracy: accuracy first below 90%,
    speed push at 97%+, steady in between. Reason is shown to user."""
    acc = recent_accuracy if recent_accuracy is not None else avg_accuracy
    if acc is None:
        return "steady", "No accuracy history yet — steady pace to begin."
    if acc < 90.0:
        return ("accuracy_first",
                f"Recent accuracy is {acc:.0f}% — today's drills are "
                "shorter and accuracy-focused. Slow down; speed follows "
                "correct fingers.")
    if acc >= 97.0:
        return ("speed_push",
                f"Recent accuracy is {acc:.0f}% — excellent. Today pushes "
                "speed with longer, faster material.")
    return ("steady",
            f"Recent accuracy is {acc:.0f}% — a balanced mix of accuracy "
            "and speed work today.")


def _weak_reason(units: list[WeakUnit], fingers: list[WeakFinger]) -> str:
    parts = []
    for u in units[:3]:
        finger = FINGER_NAMES.get(u.finger, "") if u.finger else ""
        parts.append(
            f"“{u.unit}” {u.error_rate * 100:.0f}% errors"
            + (f" ({finger.lower()})" if finger else ""))
    text = "Your most-missed keys: " + ", ".join(parts) + "."
    if fingers:
        text += (f" Weakest finger: {fingers[0].name.lower()} "
                 f"({fingers[0].error_rate * 100:.0f}% errors).")
    return text


def build_plan(*, language: str = "en",
               weak: list[WeakUnit] | None = None,
               weak_finger_list: list[WeakFinger] | None = None,
               lessons: list[dict] | None = None,
               statuses: dict[str, str] | None = None,
               session_count: int = 0,
               avg_accuracy: float | None = None,
               recent_accuracy: float | None = None,
               done_kinds_today: set[str] | None = None,
               done_lesson_ids_today: set[str] | None = None,
               ) -> DailyPlan:
    """lessons: dicts with id/title/level in course order.
    done_kinds_today: session kinds recorded today (drill/lesson/test…)
    plus marker categories the UI records for plan drills."""
    weak = weak or []
    weak_finger_list = weak_finger_list or []
    lessons = lessons or []
    statuses = statuses or {}
    done_kinds = done_kinds_today or set()
    done_lessons = done_lesson_ids_today or set()
    difficulty, difficulty_reason = difficulty_for(
        avg_accuracy, recent_accuracy)
    plan = DailyPlan(difficulty=difficulty,
                     difficulty_reason=difficulty_reason)

    # Completed means move on: only an unfinished lesson is "next".
    # (Previously first-unmastered repeated a completed lesson every
    # day until mastery, which read as "continue previous exercise".)
    next_lesson = next(
        (l for l in lessons
         if statuses.get(l["id"]) not in ("completed", "mastered")), None)

    if session_count == 0 or (not weak and not statuses):
        # Honest starter plan — nothing is known about weaknesses yet.
        plan.focus = "Start with correct finger placement, then your first lesson."
        plan.items.append(PlanItem(
            kind="guide", title="Watch the finger guide",
            reason="Learn which finger owns each key before you type — "
                   "correct fingers now prevent bad habits later.",
            minutes=2, done_today="guide" in done_kinds))
        if next_lesson is not None:
            plan.items.append(PlanItem(
                kind="lesson",
                title=f"Lesson: {next_lesson['title']}",
                reason="Your first lesson — home-row keys only, "
                       "accuracy before speed.",
                minutes=5, lesson_id=next_lesson["id"],
                done_today=next_lesson["id"] in done_lessons))
        plan.items.append(PlanItem(
            kind="accuracy", title="Home-row accuracy drill",
            reason="Short, slow and exact — build the home-row habit.",
            minutes=3, mode="accuracy",
            done_today="plan_accuracy" in done_kinds))
        return plan

    # 1) Weak-key drill first: fix the biggest leak.
    if weak:
        top = tuple(u.unit for u in weak[:4])
        plan.focus = (f"Today focuses on {' '.join(top)} — your "
                      "most-missed keys — then new material.")
        plan.items.append(PlanItem(
            kind="weak_drill",
            title="Weak-key drill: " + " ".join(top),
            reason=_weak_reason(weak, weak_finger_list)
                   + " This drill over-uses those keys inside real words.",
            minutes=4 if difficulty == "accuracy_first" else 5,
            weak_units=top, mode="adaptive",
            done_today="plan_weak" in done_kinds))
    else:
        plan.focus = "No weak keys stand out — today builds speed and new material."

    # 2) Next lesson (mastery-aware).
    if next_lesson is not None:
        status = statuses.get(next_lesson["id"], "available")
        if status == "in_progress":
            reason = "You started this lesson — finishing it keeps the course moving."
        else:
            reason = (f"Next in your course (Level {next_lesson['level']}). "
                      "New keys are introduced gradually.")
        plan.items.append(PlanItem(
            kind="lesson", title=f"Lesson: {next_lesson['title']}",
            reason=reason, minutes=6, lesson_id=next_lesson["id"],
            done_today=next_lesson["id"] in done_lessons))
    else:
        plan.items.append(PlanItem(
            kind="lesson", title="Course review drill",
            reason="Every lesson is completed — review keeps speed and "
                   "accuracy sharp.",
            minutes=5, mode="rhythm",
            done_today="plan_accuracy" in done_kinds))

    # 3) Accuracy work or a timed test, by difficulty.
    if difficulty == "accuracy_first":
        plan.items.append(PlanItem(
            kind="accuracy", title="Accuracy drill (slow & exact)",
            reason=difficulty_reason, minutes=4, mode="accuracy",
            done_today="plan_accuracy" in done_kinds))
    elif difficulty == "speed_push":
        plan.items.append(PlanItem(
            kind="test", title="60-second speed test",
            reason=difficulty_reason + " Chase a new personal record.",
            minutes=2, mode="test60",
            done_today="test" in done_kinds))
    else:
        plan.items.append(PlanItem(
            kind="test", title="60-second check-up test",
            reason="A short test measures progress and updates your "
                   "weak-key analysis for tomorrow's plan.",
            minutes=2, mode="test60",
            done_today="test" in done_kinds))
    return plan


def weak_key_trend(daily_rows, today, window_days: int = 7) -> dict[str, dict]:
    """Error-rate trend per unit: last window vs the window before.

    daily_rows: mappings unit/day/attempts/errors (key_daily_stats).
    Returns {unit: {recent_rate, prior_rate, delta}} for units with
    enough evidence in both windows. Negative delta = improving."""
    from datetime import timedelta
    recent_start = today - timedelta(days=window_days - 1)
    prior_start = today - timedelta(days=2 * window_days - 1)
    agg: dict[str, dict[str, list[int]]] = {}
    for row in daily_rows:
        day = row["day"]
        if isinstance(day, str):
            from datetime import date as _date
            try:
                day = _date.fromisoformat(day)
            except ValueError:
                continue
        bucket = None
        if recent_start <= day <= today:
            bucket = "recent"
        elif prior_start <= day < recent_start:
            bucket = "prior"
        if bucket is None:
            continue
        entry = agg.setdefault(row["unit"], {"recent": [0, 0], "prior": [0, 0]})
        entry[bucket][0] += int(row["attempts"])
        entry[bucket][1] += int(row["errors"])
    out = {}
    for unit, entry in agg.items():
        r_att, r_err = entry["recent"]
        p_att, p_err = entry["prior"]
        if r_att < 10 or p_att < 10:
            continue
        recent_rate = r_err / r_att
        prior_rate = p_err / p_att
        out[unit] = {"recent_rate": recent_rate, "prior_rate": prior_rate,
                     "delta": recent_rate - prior_rate}
    return out
