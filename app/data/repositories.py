"""Repositories: profiles, settings and dashboard aggregates.

All dashboard numbers come from real rows. A brand-new profile yields
honest zeros / ``None`` (rendered as an empty state), never invented
placeholder statistics.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, timedelta

from app.config import SETTING_DEFAULTS
from app.data.db import Database, utc_now_iso

AVATAR_COLOURS = [
    "#3b82f6", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#14b8a6", "#f97316",
]


class ProfileError(ValueError):
    pass


@dataclass
class Profile:
    id: int
    name: str
    created_at: str
    avatar_colour: str
    is_default: bool

    @classmethod
    def from_row(cls, row) -> "Profile":
        return cls(
            id=row["id"], name=row["name"], created_at=row["created_at"],
            avatar_colour=row["avatar_colour"], is_default=bool(row["is_default"]),
        )


_BIDI_CONTROLS = {"\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
                  "\u2066", "\u2067", "\u2068", "\u2069"}


def validate_profile_name(name: str) -> str:
    """Normalise + validate a profile name (create and rename alike)."""
    name = " ".join(str(name).split())   # collapse whitespace/newlines
    if not name:
        raise ProfileError("Profile name cannot be empty.")
    if len(name) > 60:
        raise ProfileError("Profile name is too long (60 characters maximum).")
    if any(ord(c) < 32 or ord(c) == 127 or c in _BIDI_CONTROLS for c in name):
        raise ProfileError("Profile name contains unsupported characters.")
    return name


class ProfileRepository:
    def __init__(self, db: Database):
        self.db = db

    def list(self) -> list[Profile]:
        rows = self.db.conn.execute(
            "SELECT * FROM profiles ORDER BY name COLLATE NOCASE"
        ).fetchall()
        return [Profile.from_row(r) for r in rows]

    def get(self, profile_id: int) -> Profile | None:
        row = self.db.conn.execute(
            "SELECT * FROM profiles WHERE id=?", (profile_id,)
        ).fetchone()
        return Profile.from_row(row) if row else None

    def default_profile(self) -> Profile | None:
        row = self.db.conn.execute(
            "SELECT * FROM profiles ORDER BY is_default DESC, id LIMIT 1"
        ).fetchone()
        return Profile.from_row(row) if row else None

    def create(self, name: str) -> Profile:
        name = validate_profile_name(name)
        count = self.db.conn.execute("SELECT COUNT(*) FROM profiles").fetchone()[0]
        colour = AVATAR_COLOURS[count % len(AVATAR_COLOURS)]
        try:
            with self.db.conn:
                cur = self.db.conn.execute(
                    "INSERT INTO profiles (name, created_at, avatar_colour, is_default)"
                    " VALUES (?, ?, ?, ?)",
                    (name, utc_now_iso(), colour, 1 if count == 0 else 0),
                )
        except Exception as exc:  # UNIQUE(name COLLATE NOCASE)
            raise ProfileError(f"A profile named “{name}” already exists.") from exc
        profile = self.get(cur.lastrowid)
        assert profile is not None
        return profile

    def rename(self, profile_id: int, name: str) -> Profile:
        name = validate_profile_name(name)
        try:
            with self.db.conn:
                self.db.conn.execute(
                    "UPDATE profiles SET name=? WHERE id=?", (name, profile_id)
                )
        except Exception as exc:
            raise ProfileError(f"A profile named “{name}” already exists.") from exc
        profile = self.get(profile_id)
        if profile is None:
            raise ProfileError("Profile no longer exists.")
        return profile

    def set_default(self, profile_id: int) -> None:
        with self.db.conn:
            self.db.conn.execute("UPDATE profiles SET is_default=0")
            self.db.conn.execute(
                "UPDATE profiles SET is_default=1 WHERE id=?", (profile_id,)
            )

    def delete(self, profile_id: int) -> None:
        """Delete a profile; child rows cascade. Last profile is kept."""
        profiles = self.list()
        if len(profiles) <= 1:
            raise ProfileError(
                "This is the only profile. Create another profile before "
                "deleting this one."
            )
        was_default = any(p.id == profile_id and p.is_default for p in profiles)
        with self.db.conn:
            self.db.conn.execute("DELETE FROM profiles WHERE id=?", (profile_id,))
            if was_default:
                self.db.conn.execute(
                    "UPDATE profiles SET is_default=1 WHERE id="
                    "(SELECT id FROM profiles ORDER BY id LIMIT 1)"
                )


def _validated_setting(key: str, value):
    """Return value if it has the right type/range for key, else None.

    A corrupt or hand-edited settings row must fall back to the
    default, never crash the UI (e.g. font_size = "huge")."""
    enums = {
        "theme": {"dark", "light", "ocean", "forest", "sunset", "violet"},
        "cursor_style": {"block", "underline", "bar"},
        "headline_wpm": {"net", "gross"},
        "language": {"en", "bn"},
        "layout_en": {"qwerty"},
        "layout_bn": {"probhat", "phonetic"},
    }
    if key in enums:
        return value if isinstance(value, str) and value in enums[key] else None
    if key == "font_size":
        return value if isinstance(value, int) and not isinstance(value, bool) \
            and 9 <= value <= 16 else None
    if key == "test_duration":
        return value if isinstance(value, int) and not isinstance(value, bool) \
            and value in (15, 30, 60, 120, 180, 300, 600) else None
    if key in ("sound_on", "reduce_motion"):
        return value if isinstance(value, bool) else None
    return None


class SettingsRepository:
    def __init__(self, db: Database):
        self.db = db

    def get_all(self, profile_id: int) -> dict[str, object]:
        values = dict(SETTING_DEFAULTS)
        rows = self.db.conn.execute(
            "SELECT key, value FROM settings WHERE profile_id=?", (profile_id,)
        ).fetchall()
        for row in rows:
            if row["key"] in values:  # unknown keys ignored (forward compatible)
                try:
                    parsed = json.loads(row["value"])
                except (ValueError, TypeError):
                    continue  # corrupt value: keep default rather than crash
                checked = _validated_setting(row["key"], parsed)
                if checked is not None:
                    values[row["key"]] = checked
        return values

    def get(self, profile_id: int, key: str):
        return self.get_all(profile_id).get(key, SETTING_DEFAULTS.get(key))

    def set(self, profile_id: int, key: str, value) -> None:
        with self.db.conn:
            self.db.conn.execute(
                "INSERT INTO settings (profile_id, key, value) VALUES (?, ?, ?)"
                " ON CONFLICT(profile_id, key) DO UPDATE SET value=excluded.value",
                (profile_id, key, json.dumps(value)),
            )

    def set_many(self, profile_id: int, values: dict[str, object]) -> None:
        with self.db.conn:
            self.db.conn.executemany(
                "INSERT INTO settings (profile_id, key, value) VALUES (?, ?, ?)"
                " ON CONFLICT(profile_id, key) DO UPDATE SET value=excluded.value",
                [(profile_id, k, json.dumps(v)) for k, v in values.items()],
            )


# ----------------------------------------------------------------------
# Dashboard aggregates
# ----------------------------------------------------------------------

@dataclass
class SessionSummary:
    id: int
    kind: str
    language: str
    category: str
    started_at: str
    duration_s: float
    net_wpm: float
    accuracy: float
    completed: bool


@dataclass
class DashboardSummary:
    total_practice_s: float
    current_wpm: float | None      # most recent completed session
    best_wpm: float | None
    avg_accuracy: float | None     # weighted: correct / total units
    total_words: float             # total units / 5
    lessons_completed: int
    current_level: int
    streak_days: int
    weekly_minutes: list[float]    # last 7 local days, oldest first
    weekly_labels: list[str]       # weekday short names, same order
    this_week_s: float
    last_week_s: float
    recent_sessions: list[SessionSummary]
    session_count: int
    recommendation: str


def compute_streak(active_days: set[date], today: date) -> int:
    """Consecutive active days ending today, or yesterday if today is
    not active yet (the streak is not broken until the day ends)."""
    cursor = today if today in active_days else today - timedelta(days=1)
    streak = 0
    while cursor in active_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


_LEVEL_RE = re.compile(r"(?:level[-_ ]?|l)(\d+)", re.IGNORECASE)


def level_of_lesson(lesson_id: str) -> int | None:
    match = _LEVEL_RE.search(lesson_id or "")
    return int(match.group(1)) if match else None


class StatsRepository:
    def __init__(self, db: Database):
        self.db = db

    def dashboard(self, profile_id: int, today: date | None = None) -> DashboardSummary:
        today = today or date.today()
        conn = self.db.conn

        totals = conn.execute(
            "SELECT COALESCE(SUM(duration_s),0) AS practice_s,"
            " COALESCE(SUM(total_units),0) AS units,"
            " COALESCE(SUM(correct_keystrokes),0) AS correct,"
            " COUNT(*) AS n FROM sessions WHERE profile_id=?",
            (profile_id,),
        ).fetchone()

        latest = conn.execute(
            "SELECT net_wpm FROM sessions WHERE profile_id=? AND completed=1"
            " ORDER BY started_at DESC, id DESC LIMIT 1",
            (profile_id,),
        ).fetchone()
        best = conn.execute(
            "SELECT MAX(net_wpm) AS wpm FROM sessions"
            " WHERE profile_id=? AND completed=1",
            (profile_id,),
        ).fetchone()

        lessons_completed = conn.execute(
            "SELECT COUNT(*) FROM lesson_progress WHERE profile_id=?"
            " AND status IN ('completed','mastered')",
            (profile_id,),
        ).fetchone()[0]
        mastered = conn.execute(
            "SELECT lesson_id FROM lesson_progress"
            " WHERE profile_id=? AND status='mastered'",
            (profile_id,),
        ).fetchall()
        levels = [lv for lv in (level_of_lesson(r["lesson_id"]) for r in mastered)
                  if lv is not None]
        current_level = max(levels) if levels else 1

        # Daily rollup drives streak + weekly chart (local days).
        day_rows = conn.execute(
            "SELECT day, SUM(practice_s) AS s FROM daily_stats"
            " WHERE profile_id=? GROUP BY day",
            (profile_id,),
        ).fetchall()
        per_day: dict[date, float] = {}
        for row in day_rows:
            try:
                per_day[date.fromisoformat(row["day"])] = float(row["s"] or 0)
            except ValueError:
                continue
        active = {d for d, s in per_day.items() if s > 0}
        streak = compute_streak(active, today)

        week_days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
        weekly_minutes = [per_day.get(d, 0.0) / 60.0 for d in week_days]
        weekly_labels = [d.strftime("%a") for d in week_days]
        this_week_s = sum(per_day.get(d, 0.0) for d in week_days)
        last_week_s = sum(
            per_day.get(today - timedelta(days=offset), 0.0)
            for offset in range(7, 14)
        )

        recent = [
            SessionSummary(
                id=r["id"], kind=r["kind"], language=r["language"],
                category=r["category"], started_at=r["started_at"],
                duration_s=r["duration_s"], net_wpm=r["net_wpm"],
                accuracy=r["accuracy"], completed=bool(r["completed"]),
            )
            for r in conn.execute(
                "SELECT * FROM sessions WHERE profile_id=?"
                " ORDER BY started_at DESC, id DESC LIMIT 8",
                (profile_id,),
            ).fetchall()
        ]

        avg_accuracy = (
            100.0 * totals["correct"] / totals["units"] if totals["units"] else None
        )
        summary = DashboardSummary(
            total_practice_s=float(totals["practice_s"]),
            current_wpm=float(latest["net_wpm"]) if latest else None,
            best_wpm=float(best["wpm"]) if best and best["wpm"] is not None else None,
            avg_accuracy=avg_accuracy,
            total_words=totals["units"] / 5.0,
            lessons_completed=int(lessons_completed),
            current_level=int(current_level),
            streak_days=streak,
            weekly_minutes=weekly_minutes,
            weekly_labels=weekly_labels,
            this_week_s=float(this_week_s),
            last_week_s=float(last_week_s),
            recent_sessions=recent,
            session_count=int(totals["n"]),
            recommendation="",
        )
        summary.recommendation = self._recommend(summary, today, active)
        return summary

    @staticmethod
    def _recommend(s: DashboardSummary, today: date, active: set[date]) -> str:
        if s.session_count == 0:
            return (
                "Welcome! Your profile is ready. Start with Lesson 1 in "
                "Learn to Type — this dashboard will "
                "then fill with your real speed, accuracy and streak."
            )
        if s.avg_accuracy is not None and s.avg_accuracy < 90:
            return (
                f"Your average accuracy is {s.avg_accuracy:.0f}%. Slow down a "
                "little and aim for accuracy first — speed follows correct "
                "finger placement."
            )
        if today not in active:
            return (
                "You have not practised today yet. A short session keeps "
                f"your {s.streak_days}-day streak alive."
                if s.streak_days
                else "You have not practised today yet. A short session is "
                     "the best way to restart your rhythm."
            )
        if s.this_week_s < s.last_week_s and s.last_week_s > 0:
            return (
                "Practice time is lower than last week. One extra short "
                "session will bring your weekly progress back up."
            )
        return (
            "Good rhythm — accuracy and practice time are healthy. Keep "
            "sessions regular and your speed will keep climbing."
        )


# ----------------------------------------------------------------------
# Session recording + statistics queries + custom texts
# ----------------------------------------------------------------------

from datetime import datetime  # noqa: E402

from app.engine.adaptive import mastery_met  # noqa: E402
from app.engine.layouts import finger_for_char  # noqa: E402
from app.engine.session import SessionResult  # noqa: E402


def record_session(db: Database, profile_id: int, *, kind: str, language: str,
                   category: str, result: SessionResult,
                   lesson_id: str | None = None, lesson_level: int | None = None,
                   target_duration_s: int | None = None,
                   layout: str = "qwerty",
                   started_at: str | None = None,
                   local_day: date | None = None) -> int:
    """Insert a session and update every rollup in one transaction."""
    started_at = started_at or utc_now_iso()
    local_day = local_day or date.today()
    m = result.metrics
    with db.conn:
        cur = db.conn.execute(
            "INSERT INTO sessions (profile_id, kind, language, category,"
            " lesson_id, started_at, duration_s, total_units, correct_units,"
            " error_units, backspaces, gross_wpm, net_wpm, accuracy,"
            " completed, target_duration_s, correct_keystrokes)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (profile_id, kind, language, category, lesson_id, started_at,
             result.elapsed_s, result.total_keystrokes, result.correct_units,
             result.error_keystrokes, result.backspaces, m.gross_wpm,
             m.net_wpm, m.accuracy, 1 if result.completed else 0,
             target_duration_s, result.correct_keystrokes),
        )
        session_id = cur.lastrowid
        db.conn.execute(
            "INSERT INTO daily_stats (profile_id, language, day, practice_s,"
            " sessions, units_typed, correct_units, best_net_wpm)"
            " VALUES (?,?,?,?,1,?,?,?)"
            " ON CONFLICT(profile_id, language, day) DO UPDATE SET"
            " practice_s=practice_s+excluded.practice_s,"
            " sessions=sessions+1,"
            " units_typed=units_typed+excluded.units_typed,"
            " correct_units=correct_units+excluded.correct_units,"
            " best_net_wpm=MAX(best_net_wpm, excluded.best_net_wpm)",
            (profile_id, language, local_day.isoformat(), result.elapsed_s,
             result.total_keystrokes, result.correct_units,
             m.net_wpm if result.completed else 0),
        )
        finger_totals: dict[int, list] = {}
        for unit, stat in result.key_stats.items():
            db.conn.execute(
                "INSERT INTO key_stats (profile_id, language, unit, attempts,"
                " errors, latency_ema_ms, last_seen_at) VALUES (?,?,?,?,?,?,?)"
                " ON CONFLICT(profile_id, language, unit) DO UPDATE SET"
                " attempts=attempts+excluded.attempts,"
                " errors=errors+excluded.errors,"
                " latency_ema_ms=CASE WHEN excluded.latency_ema_ms>0"
                "  THEN 0.7*latency_ema_ms+0.3*excluded.latency_ema_ms"
                "  ELSE latency_ema_ms END,"
                " last_seen_at=excluded.last_seen_at",
                (profile_id, language, unit, stat.attempts, stat.errors,
                 stat.latency_ema_ms, started_at),
            )
            db.conn.execute(
                "INSERT INTO key_daily_stats (profile_id, language, unit,"
                " day, attempts, errors) VALUES (?,?,?,?,?,?)"
                " ON CONFLICT(profile_id, language, unit, day) DO UPDATE SET"
                " attempts=attempts+excluded.attempts,"
                " errors=errors+excluded.errors",
                (profile_id, language, unit, local_day.isoformat(),
                 stat.attempts, stat.errors),
            )
            finger = finger_for_char(unit, layout)
            if finger is not None:
                agg = finger_totals.setdefault(finger, [0, 0, 0.0, 0])
                agg[0] += stat.attempts
                agg[1] += stat.errors
                if stat.latency_ema_ms:
                    agg[2] += stat.latency_ema_ms * stat.attempts
                    agg[3] += stat.attempts
        for finger, (attempts, errors, lat_sum, lat_n) in finger_totals.items():
            db.conn.execute(
                "INSERT INTO finger_stats (profile_id, language, finger,"
                " attempts, errors, latency_ema_ms, last_seen_at)"
                " VALUES (?,?,?,?,?,?,?)"
                " ON CONFLICT(profile_id, language, finger) DO UPDATE SET"
                " attempts=attempts+excluded.attempts,"
                " errors=errors+excluded.errors,"
                " latency_ema_ms=CASE WHEN excluded.latency_ema_ms>0"
                "  THEN 0.7*latency_ema_ms+0.3*excluded.latency_ema_ms"
                "  ELSE latency_ema_ms END,"
                " last_seen_at=excluded.last_seen_at",
                (profile_id, language, finger, attempts, errors,
                 lat_sum / lat_n if lat_n else 0, started_at),
            )
        if lesson_id:
            mastered = bool(result.completed and lesson_level and
                            mastery_met(m.accuracy, m.net_wpm, lesson_level))
            status = ("mastered" if mastered else
                      "completed" if result.completed else "in_progress")
            rank = {"available": 0, "in_progress": 1, "completed": 2, "mastered": 3}
            row = db.conn.execute(
                "SELECT status FROM lesson_progress"
                " WHERE profile_id=? AND lesson_id=?",
                (profile_id, lesson_id)).fetchone()
            best_status = status
            if row and rank.get(row["status"], 0) > rank[status]:
                best_status = row["status"]
            db.conn.execute(
                "INSERT INTO lesson_progress (profile_id, lesson_id, status,"
                " best_accuracy, best_net_wpm, attempts, completed_at, mastered_at)"
                " VALUES (?,?,?,?,?,1,?,?)"
                " ON CONFLICT(profile_id, lesson_id) DO UPDATE SET"
                " status=?,"
                " best_accuracy=MAX(best_accuracy, excluded.best_accuracy),"
                " best_net_wpm=MAX(best_net_wpm, excluded.best_net_wpm),"
                " attempts=attempts+1,"
                " completed_at=COALESCE(completed_at, excluded.completed_at),"
                " mastered_at=COALESCE(mastered_at, excluded.mastered_at)",
                (profile_id, lesson_id, best_status, m.accuracy, m.net_wpm,
                 started_at if result.completed else None,
                 started_at if mastered else None, best_status),
            )
        if kind == "test" and result.completed:
            db.conn.execute(
                "INSERT INTO personal_records (profile_id, language, kind,"
                " category, target_duration_s, net_wpm, accuracy, session_id,"
                " achieved_at) VALUES (?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(profile_id, language, kind, category,"
                " target_duration_s) DO UPDATE SET"
                " net_wpm=excluded.net_wpm, accuracy=excluded.accuracy,"
                " session_id=excluded.session_id,"
                " achieved_at=excluded.achieved_at"
                " WHERE excluded.net_wpm > personal_records.net_wpm",
                (profile_id, language, kind, category,
                 target_duration_s or 0, m.net_wpm, m.accuracy,
                 session_id, started_at),
            )
    return int(session_id)


class StatisticsQueries:
    def __init__(self, db: Database):
        self.db = db

    def daily_series(self, profile_id: int, days: int = 30,
                     today: date | None = None):
        today = today or date.today()
        start = today - timedelta(days=days - 1)
        rows = self.db.conn.execute(
            "SELECT day, SUM(practice_s) s, SUM(units_typed) u,"
            " SUM(correct_units) c, MAX(best_net_wpm) w FROM daily_stats"
            " WHERE profile_id=? AND day>=? GROUP BY day ORDER BY day",
            (profile_id, start.isoformat())).fetchall()
        by_day = {r["day"]: r for r in rows}
        series = []
        for offset in range(days):
            day = start + timedelta(days=offset)
            row = by_day.get(day.isoformat())
            series.append({
                "day": day,
                "practice_min": (row["s"] / 60.0) if row else 0.0,
                "accuracy": (100.0 * row["c"] / row["u"])
                            if row and row["u"] else None,
                "best_wpm": float(row["w"]) if row and row["w"] else None,
            })
        return series

    def session_history(self, profile_id: int, limit: int = 200):
        return self.db.conn.execute(
            "SELECT * FROM sessions WHERE profile_id=? AND completed=1"
            " ORDER BY started_at DESC, id DESC LIMIT ?",
            (profile_id, limit)).fetchall()

    def improvement_percent(self, profile_id: int, language: str = "en"):
        rows = self.db.conn.execute(
            "SELECT net_wpm FROM sessions WHERE profile_id=? AND language=?"
            " AND kind='test' AND completed=1"
            " ORDER BY started_at DESC, id DESC LIMIT 20",
            (profile_id, language)).fetchall()
        if len(rows) < 20:
            return None
        recent = sum(r["net_wpm"] for r in rows[:10]) / 10
        before = sum(r["net_wpm"] for r in rows[10:]) / 10
        if before <= 0:
            return None
        return 100.0 * (recent - before) / before

    def key_stat_rows(self, profile_id: int, language: str):
        return self.db.conn.execute(
            "SELECT * FROM key_stats WHERE profile_id=? AND language=?",
            (profile_id, language)).fetchall()

    def finger_stat_rows(self, profile_id: int, language: str):
        return self.db.conn.execute(
            "SELECT * FROM finger_stats WHERE profile_id=? AND language=?"
            " ORDER BY finger", (profile_id, language)).fetchall()

    def error_frequency(self, profile_id: int, language: str, limit: int = 12):
        return self.db.conn.execute(
            "SELECT unit, attempts, errors FROM key_stats"
            " WHERE profile_id=? AND language=? AND errors>0"
            " ORDER BY errors DESC LIMIT ?",
            (profile_id, language, limit)).fetchall()

    def key_daily_rows(self, profile_id: int, language: str,
                       days: int = 14, today: date | None = None):
        today = today or date.today()
        start = today - timedelta(days=days - 1)
        return self.db.conn.execute(
            "SELECT unit, day, attempts, errors FROM key_daily_stats"
            " WHERE profile_id=? AND language=? AND day>=?",
            (profile_id, language, start.isoformat())).fetchall()

    def sessions_today(self, profile_id: int, today: date | None = None):
        """Sessions whose local day is today (started_at is UTC ISO;
        convert per-row). Returns list of dicts kind/category/lesson_id."""
        today = today or date.today()
        rows = self.db.conn.execute(
            "SELECT kind, category, lesson_id, started_at, accuracy,"
            " net_wpm, completed FROM sessions WHERE profile_id=?"
            " ORDER BY started_at DESC, id DESC LIMIT 200",
            (profile_id,)).fetchall()
        out = []
        for r in rows:
            try:
                when = datetime.fromisoformat(r["started_at"]).astimezone()
            except ValueError:
                continue
            if when.date() == today:
                out.append({k: r[k] for k in r.keys()})
        return out

    def recent_accuracy(self, profile_id: int, language: str,
                        limit: int = 5) -> float | None:
        rows = self.db.conn.execute(
            "SELECT accuracy FROM sessions WHERE profile_id=?"
            " AND language=? AND completed=1 AND total_units>=20"
            " ORDER BY started_at DESC, id DESC LIMIT ?",
            (profile_id, language, limit)).fetchall()
        if not rows:
            return None
        return sum(r["accuracy"] for r in rows) / len(rows)

    def records(self, profile_id: int):
        return self.db.conn.execute(
            "SELECT * FROM personal_records WHERE profile_id=?"
            " ORDER BY language, target_duration_s", (profile_id,)).fetchall()

    def lesson_statuses(self, profile_id: int) -> dict[str, str]:
        return {r["lesson_id"]: r["status"] for r in self.db.conn.execute(
            "SELECT lesson_id, status FROM lesson_progress WHERE profile_id=?",
            (profile_id,)).fetchall()}


@dataclass
class CustomText:
    id: int
    title: str
    body: str
    language: str
    is_favourite: bool
    created_at: str


class CustomTextRepository:
    MAX_BODY_BYTES = 200_000

    def __init__(self, db: Database):
        self.db = db

    def list(self, profile_id: int) -> list[CustomText]:
        return [CustomText(r["id"], r["title"], r["body"], r["language"],
                           bool(r["is_favourite"]), r["created_at"])
                for r in self.db.conn.execute(
                    "SELECT * FROM custom_texts WHERE profile_id=?"
                    " ORDER BY is_favourite DESC, id DESC", (profile_id,))]

    MAX_TITLE_CHARS = 120

    def add(self, profile_id: int, title: str, body: str,
            language: str) -> CustomText:
        if language not in ("en", "bn"):
            raise ValueError("Unsupported language for custom text.")
        title = " ".join(str(title).split())[:self.MAX_TITLE_CHARS]
        body = _strip_controls(body).strip()
        if not body:
            raise ValueError("Text cannot be empty.")
        if len(body.encode("utf-8")) > self.MAX_BODY_BYTES:
            raise ValueError("Text is too large (200 KB maximum).")
        with self.db.conn:
            cur = self.db.conn.execute(
                "INSERT INTO custom_texts (profile_id, title, body, language,"
                " created_at) VALUES (?,?,?,?,?)",
                (profile_id, title or "Untitled", body, language,
                 utc_now_iso()))
        return CustomText(cur.lastrowid, title, body, language, False, "")

    def set_favourite(self, text_id: int, favourite: bool,
                      profile_id: int | None = None) -> None:
        with self.db.conn:
            if profile_id is None:
                self.db.conn.execute(
                    "UPDATE custom_texts SET is_favourite=? WHERE id=?",
                    (1 if favourite else 0, text_id))
            else:  # a profile can only touch its own texts
                self.db.conn.execute(
                    "UPDATE custom_texts SET is_favourite=?"
                    " WHERE id=? AND profile_id=?",
                    (1 if favourite else 0, text_id, profile_id))

    def delete(self, text_id: int, profile_id: int | None = None) -> None:
        with self.db.conn:
            if profile_id is None:
                self.db.conn.execute(
                    "DELETE FROM custom_texts WHERE id=?", (text_id,))
            else:
                self.db.conn.execute(
                    "DELETE FROM custom_texts WHERE id=? AND profile_id=?",
                    (text_id, profile_id))


def detect_language(text: str) -> str:
    bengali = sum(1 for ch in text if "\u0980" <= ch <= "\u09ff")
    latin = sum(1 for ch in text if ch.isalpha() and ord(ch) < 0x250)
    return "bn" if bengali > latin else "en"


def _strip_controls(text: str) -> str:
    """Drop NUL/control/escape characters (keep tab/newline as space)."""
    return "".join(
        ch if (ch in "\t\n\r" or (ord(ch) >= 32 and ord(ch) != 127))
        else " " for ch in text)


def import_txt_file(path) -> str:
    """Read a TXT file defensively: regular-file check, capped read
    (a huge file or /dev/zero symlink cannot exhaust memory), BOM,
    CRLF, bad UTF-8, control characters."""
    import stat as _stat
    from pathlib import Path as _Path
    p = _Path(path)
    try:
        info = p.stat()
    except OSError as exc:
        raise ValueError(f"Could not read that file: {exc}") from exc
    if not _stat.S_ISREG(info.st_mode):
        raise ValueError("That is not a regular text file.")
    if info.st_size > CustomTextRepository.MAX_BODY_BYTES:
        raise ValueError("File is too large (200 KB maximum).")
    with p.open("rb") as handle:
        data = handle.read(CustomTextRepository.MAX_BODY_BYTES + 1)
    if len(data) > CustomTextRepository.MAX_BODY_BYTES:
        raise ValueError("File is too large (200 KB maximum).")
    text = data.decode("utf-8-sig", errors="replace")
    text = _strip_controls(text)
    return " ".join(text.split())
