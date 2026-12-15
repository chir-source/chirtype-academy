"""Day-by-day 30/45/60-day typing schedule (pure Python, deterministic).

The schedule walks the existing curriculum in order — home row,
upper/lower rows, words, sentences, numbers/punctuation, speed and
exam-style tests — spreading every lesson across the active days of
the chosen plan length, with a rest/review day every seventh day.
Each day carries concrete tasks (lesson, drill, and on checkpoint
days a timed test) plus stage-appropriate accuracy/WPM guidance.

Generation is a pure function of (length, language, start date,
daily minutes, lesson list), so it is fully unit-testable and the
same plan is reproduced exactly after a restart or restore. Only
the plan parameters and per-day completion are stored (schema v4);
the days themselves are regenerated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

PLAN_LENGTHS = (30, 45, 60)
MIN_DAILY_MINUTES = 5
MAX_DAILY_MINUTES = 60

# (name, focus blurb) — five colour-coded phases, in order.
PHASES = (
    ("Foundations", "Home row, correct fingers, accuracy before speed"),
    ("Rows & words", "Upper/lower rows and common words"),
    ("Sentences", "Fluent sentences, capitals and punctuation"),
    ("Numbers & speed", "Numbers, symbols and faster steady typing"),
    ("Mastery & exam", "Long passages and exam-style timed tests"),
)


@dataclass(frozen=True)
class ScheduleTask:
    kind: str            # lesson | drill | test | review | rest
    title: str
    minutes: int
    lesson_id: str | None = None
    drill_mode: str = ""       # adaptive | accuracy | rhythm
    test_seconds: int = 0


@dataclass(frozen=True)
class ScheduleDay:
    day_number: int            # 1..length
    day_date: date
    phase_index: int
    phase_name: str
    title: str
    tasks: tuple[ScheduleTask, ...]
    minutes: int
    is_rest: bool
    target_accuracy: int       # percent guidance, not a pass mark
    target_wpm_low: int
    target_wpm_high: int

    @property
    def lesson_ids(self) -> tuple[str, ...]:
        return tuple(t.lesson_id for t in self.tasks if t.lesson_id)

    @property
    def week(self) -> int:
        return (self.day_number - 1) // 7 + 1


@dataclass
class ScheduleProgress:
    total_days: int
    completed_days: int
    percent: int
    streak: int
    today: ScheduleDay | None
    next_up: ScheduleDay | None      # earliest incomplete due/today day
    overdue: list[ScheduleDay] = field(default_factory=list)
    finished: bool = False


def validate_plan(length_days, language, daily_minutes) -> None:
    if length_days not in PLAN_LENGTHS:
        raise ValueError(
            f"Plan length must be one of {PLAN_LENGTHS} days.")
    if language not in ("en", "bn"):
        raise ValueError("Schedule language must be 'en' or 'bn'.")
    if not isinstance(daily_minutes, int) \
            or isinstance(daily_minutes, bool) \
            or not MIN_DAILY_MINUTES <= daily_minutes <= MAX_DAILY_MINUTES:
        raise ValueError(
            f"Daily minutes must be between {MIN_DAILY_MINUTES} and "
            f"{MAX_DAILY_MINUTES}.")


def _phase_for(day_number: int, length_days: int) -> int:
    fraction = (day_number - 1) / max(length_days, 1)
    if fraction < 0.18:
        return 0
    if fraction < 0.40:
        return 1
    if fraction < 0.62:
        return 2
    if fraction < 0.82:
        return 3
    return 4


def _targets(phase_index: int, language: str) -> tuple[int, int, int]:
    """(accuracy %, WPM low, WPM high) guidance per phase."""
    if language == "bn":
        table = [(90, 5, 10), (92, 8, 14), (94, 12, 18),
                 (95, 16, 24), (96, 20, 30)]
    else:
        table = [(90, 8, 14), (92, 12, 20), (94, 18, 26),
                 (95, 24, 34), (96, 30, 42)]
    return table[phase_index]


_DRILLS = (
    ("accuracy", "Accuracy drill — slow and exact"),
    ("adaptive", "Weak-key drill — your most-missed keys"),
    ("rhythm", "Rhythm drill — steady, even pace"),
)


def generate_schedule(*, length_days: int, language: str,
                      start_date: date, daily_minutes: int,
                      lessons: list[dict]) -> list[ScheduleDay]:
    """lessons: dicts with id/title/level in course order.

    Every lesson appears at least once: lessons are partitioned
    evenly across active (non-rest) days, so a 30-day English plan
    covers 40 lessons with some two-lesson days, while a 60-day
    plan revisits lessons for consolidation.
    """
    validate_plan(length_days, language, daily_minutes)
    if not isinstance(start_date, date):
        raise ValueError("Start date must be a date.")
    if not lessons:
        raise ValueError("Schedule needs at least one lesson.")

    rest_days = {d for d in range(1, length_days + 1)
                 if d % 7 == 0 and d < length_days}
    active_days = [d for d in range(1, length_days + 1)
                   if d not in rest_days]
    active_index = {day: i for i, day in enumerate(active_days)}
    total_lessons = len(lessons)
    total_active = len(active_days)

    days: list[ScheduleDay] = []
    for day_number in range(1, length_days + 1):
        phase_index = _phase_for(day_number, length_days)
        phase_name = PHASES[phase_index][0]
        accuracy, wpm_low, wpm_high = _targets(phase_index, language)
        day_date = start_date + timedelta(days=day_number - 1)

        if day_number in rest_days:
            review_minutes = max(5, daily_minutes // 3)
            days.append(ScheduleDay(
                day_number=day_number, day_date=day_date,
                phase_index=phase_index, phase_name=phase_name,
                title="Rest & light review",
                tasks=(
                    ScheduleTask(
                        kind="rest",
                        title="Rest — no new material today. "
                              "Fingers learn while you rest.",
                        minutes=0),
                    ScheduleTask(
                        kind="review",
                        title="Optional: gentle accuracy review of "
                              "this week's keys",
                        minutes=review_minutes, drill_mode="accuracy"),
                ),
                minutes=review_minutes, is_rest=True,
                target_accuracy=accuracy,
                target_wpm_low=wpm_low, target_wpm_high=wpm_high))
            continue

        i = active_index[day_number]
        start = i * total_lessons // total_active
        end = (i + 1) * total_lessons // total_active
        if end > start:
            todays_lessons = lessons[start:end]
            revisit = False
        else:
            # More active days than lessons: consolidation revisit.
            todays_lessons = [lessons[min(start, total_lessons - 1)]]
            revisit = True

        is_final = day_number == length_days
        is_checkpoint = is_final or (i % 3 == 2) or phase_index == 4
        lesson_minutes = max(4, daily_minutes // 2)
        drill_minutes = max(3, daily_minutes // 3)
        tasks: list[ScheduleTask] = []
        per_lesson = max(3, lesson_minutes // len(todays_lessons))
        for lesson in todays_lessons:
            prefix = "Revisit lesson" if revisit else "Lesson"
            tasks.append(ScheduleTask(
                kind="lesson",
                title=f"{prefix}: {lesson['title']}",
                minutes=per_lesson, lesson_id=lesson["id"]))
        drill_mode, drill_title = _DRILLS[i % len(_DRILLS)] \
            if phase_index < 4 else _DRILLS[1]
        tasks.append(ScheduleTask(
            kind="drill", title=drill_title, minutes=drill_minutes,
            drill_mode=drill_mode))
        if is_checkpoint:
            if is_final:
                test_seconds = 300
                test_title = "Final exam-style test — 5 minutes"
            elif phase_index >= 3:
                test_seconds = 120
                test_title = "Checkpoint test — 2 minutes"
            else:
                test_seconds = 60
                test_title = "Checkpoint test — 60 seconds"
            tasks.append(ScheduleTask(
                kind="test", title=test_title,
                minutes=max(2, test_seconds // 60),
                test_seconds=test_seconds))

        focus = todays_lessons[0]["title"]
        if is_final:
            title = "Final day — exam-style test & celebration"
        elif revisit:
            title = f"Consolidate: {focus}"
        else:
            title = focus
        days.append(ScheduleDay(
            day_number=day_number, day_date=day_date,
            phase_index=phase_index, phase_name=phase_name,
            title=title, tasks=tuple(tasks),
            minutes=sum(t.minutes for t in tasks), is_rest=False,
            target_accuracy=accuracy,
            target_wpm_low=wpm_low, target_wpm_high=wpm_high))
    return days


def day_status(day: ScheduleDay, completed: set[int],
               today: date) -> str:
    """done | today | overdue | upcoming (rest days use same rules)."""
    if day.day_number in completed:
        return "done"
    if day.day_date == today:
        return "today"
    if day.day_date < today:
        return "overdue"
    return "upcoming"


def schedule_progress(days: list[ScheduleDay], completed: set[int],
                      today: date) -> ScheduleProgress:
    """Progress, streak and catch-up view. Missed days never break
    the plan: they stay listed as overdue and `next_up` points at
    the earliest incomplete day that is due, so the learner simply
    continues from there."""
    done = {d.day_number for d in days} & set(completed)
    total = len(days)
    today_day = next((d for d in days if d.day_date == today), None)
    overdue = [d for d in days
               if d.day_date < today and d.day_number not in done]
    next_up = None
    for day in days:
        if day.day_number not in done and day.day_date <= today:
            next_up = day
            break
    if next_up is None:
        next_up = next((d for d in days if d.day_number not in done),
                       None)
    # Streak: consecutive completed scheduled days ending at the
    # most recent due day (today if due, else yesterday's day). An
    # incomplete today does not break yesterday's streak yet.
    due = [d for d in days if d.day_date <= today]
    streak = 0
    cursor = len(due) - 1
    if cursor >= 0 and due[cursor].day_date == today \
            and due[cursor].day_number not in done:
        cursor -= 1
    while cursor >= 0 and due[cursor].day_number in done:
        streak += 1
        cursor -= 1
    return ScheduleProgress(
        total_days=total, completed_days=len(done),
        percent=round(100 * len(done) / total) if total else 0,
        streak=streak, today=today_day, next_up=next_up,
        overdue=overdue, finished=total > 0 and len(done) == total)
