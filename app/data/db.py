"""SQLite connection and schema migrations.

Schema follows DATABASE_DESIGN.md. Migrations are numbered,
forward-only and each runs in a transaction. Before migrating an
existing database a backup copy is taken next to it (last 3 kept).
``keystroke_log`` is deliberately NOT created here: per the design it
exists only while the user enables diagnostic keystroke logging
(a later phase), and is dropped when they disable it.
"""

from __future__ import annotations

import logging
import os
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)

SCHEMA_VERSION = 4

_SCHEMA_V1 = """
CREATE TABLE profiles (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    avatar_colour TEXT NOT NULL DEFAULT '#3b82f6',
    is_default    INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1))
);
CREATE UNIQUE INDEX idx_profiles_name_nocase
    ON profiles (name COLLATE NOCASE);

CREATE TABLE settings (
    profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    key        TEXT NOT NULL,
    value      TEXT NOT NULL,
    PRIMARY KEY (profile_id, key)
);

CREATE TABLE sessions (
    id                INTEGER PRIMARY KEY,
    profile_id        INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    kind              TEXT NOT NULL CHECK (kind IN
                        ('practice','lesson','test','game','custom','drill')),
    language          TEXT NOT NULL CHECK (language IN ('en','bn')),
    category          TEXT NOT NULL DEFAULT '',
    lesson_id         TEXT,
    started_at        TEXT NOT NULL,
    duration_s        REAL NOT NULL DEFAULT 0 CHECK (duration_s >= 0),
    total_units       INTEGER NOT NULL DEFAULT 0 CHECK (total_units >= 0),
    correct_units     INTEGER NOT NULL DEFAULT 0 CHECK (correct_units >= 0),
    error_units       INTEGER NOT NULL DEFAULT 0 CHECK (error_units >= 0),
    backspaces        INTEGER NOT NULL DEFAULT 0 CHECK (backspaces >= 0),
    gross_wpm         REAL NOT NULL DEFAULT 0,
    net_wpm           REAL NOT NULL DEFAULT 0,
    accuracy          REAL NOT NULL DEFAULT 0,
    completed         INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    target_duration_s INTEGER
);
CREATE INDEX idx_sessions_profile_started
    ON sessions (profile_id, started_at);
CREATE INDEX idx_sessions_profile_kind_category
    ON sessions (profile_id, kind, category);

CREATE TABLE key_stats (
    profile_id     INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    language       TEXT NOT NULL CHECK (language IN ('en','bn')),
    unit           TEXT NOT NULL,
    attempts       INTEGER NOT NULL DEFAULT 0,
    errors         INTEGER NOT NULL DEFAULT 0,
    latency_ema_ms REAL NOT NULL DEFAULT 0,
    last_seen_at   TEXT NOT NULL,
    PRIMARY KEY (profile_id, language, unit)
);

CREATE TABLE finger_stats (
    profile_id     INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    language       TEXT NOT NULL CHECK (language IN ('en','bn')),
    finger         INTEGER NOT NULL CHECK (finger BETWEEN 1 AND 10),
    attempts       INTEGER NOT NULL DEFAULT 0,
    errors         INTEGER NOT NULL DEFAULT 0,
    latency_ema_ms REAL NOT NULL DEFAULT 0,
    last_seen_at   TEXT NOT NULL,
    PRIMARY KEY (profile_id, language, finger)
);

CREATE TABLE lesson_progress (
    profile_id    INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    lesson_id     TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'available' CHECK (status IN
                    ('available','in_progress','completed','mastered')),
    best_accuracy REAL NOT NULL DEFAULT 0,
    best_net_wpm  REAL NOT NULL DEFAULT 0,
    attempts      INTEGER NOT NULL DEFAULT 0,
    completed_at  TEXT,
    mastered_at   TEXT,
    PRIMARY KEY (profile_id, lesson_id)
);

CREATE TABLE daily_stats (
    profile_id    INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    language      TEXT NOT NULL CHECK (language IN ('en','bn')),
    day           TEXT NOT NULL,
    practice_s    REAL NOT NULL DEFAULT 0,
    sessions      INTEGER NOT NULL DEFAULT 0,
    units_typed   INTEGER NOT NULL DEFAULT 0,
    correct_units INTEGER NOT NULL DEFAULT 0,
    best_net_wpm  REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (profile_id, language, day)
);

CREATE TABLE personal_records (
    profile_id        INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    language          TEXT NOT NULL CHECK (language IN ('en','bn')),
    kind              TEXT NOT NULL,
    category          TEXT NOT NULL DEFAULT '',
    target_duration_s INTEGER NOT NULL DEFAULT 0,
    net_wpm           REAL NOT NULL,
    accuracy          REAL NOT NULL,
    session_id        INTEGER REFERENCES sessions(id) ON DELETE SET NULL,
    achieved_at       TEXT NOT NULL,
    PRIMARY KEY (profile_id, language, kind, category, target_duration_s)
);

CREATE TABLE custom_texts (
    id           INTEGER PRIMARY KEY,
    profile_id   INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    title        TEXT NOT NULL,
    body         TEXT NOT NULL,
    language     TEXT NOT NULL DEFAULT 'en' CHECK (language IN ('en','bn')),
    is_favourite INTEGER NOT NULL DEFAULT 0 CHECK (is_favourite IN (0, 1)),
    created_at   TEXT NOT NULL
);
"""

# v2: store correct keystrokes separately so dashboard accuracy uses
# the same definition as session accuracy (correct keystrokes / all
# character keystrokes) instead of mixing in corrected units.
_SCHEMA_V2 = """
ALTER TABLE sessions ADD COLUMN correct_keystrokes INTEGER NOT NULL DEFAULT 0;
UPDATE sessions SET correct_keystrokes = correct_units;
"""

# v3: daily per-key aggregates so weak-key improvement can be shown
# as a trend (last 7 days vs the 7 before), not just a lifetime rate.
_SCHEMA_V3 = """
CREATE TABLE key_daily_stats (
    profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    language   TEXT NOT NULL CHECK (language IN ('en','bn')),
    unit       TEXT NOT NULL,
    day        TEXT NOT NULL,
    attempts   INTEGER NOT NULL DEFAULT 0,
    errors     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (profile_id, language, unit, day)
);
"""

# v4: 30/45/60-day schedule plans. Only the plan parameters and
# per-day completion are stored; the days are regenerated
# deterministically by app/engine/schedule.py.
_SCHEMA_V4 = """
CREATE TABLE schedule_plans (
    id            INTEGER PRIMARY KEY,
    profile_id    INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    language      TEXT NOT NULL CHECK (language IN ('en','bn')),
    length_days   INTEGER NOT NULL CHECK (length_days IN (30, 45, 60)),
    start_date    TEXT NOT NULL,
    daily_minutes INTEGER NOT NULL CHECK (daily_minutes BETWEEN 5 AND 60),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT NOT NULL
);
CREATE UNIQUE INDEX idx_schedule_one_active
    ON schedule_plans (profile_id, language) WHERE is_active = 1;
CREATE TABLE schedule_completions (
    plan_id      INTEGER NOT NULL REFERENCES schedule_plans(id)
                 ON DELETE CASCADE,
    day_number   INTEGER NOT NULL CHECK (day_number BETWEEN 1 AND 60),
    completed_at TEXT NOT NULL,
    PRIMARY KEY (plan_id, day_number)
);
"""

# version -> SQL script that upgrades version-1 to version
MIGRATIONS: dict[int, str] = {1: _SCHEMA_V1, 2: _SCHEMA_V2, 3: _SCHEMA_V3,
                              4: _SCHEMA_V4}


class DatabaseError(RuntimeError):
    pass


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    """Owns one SQLite connection; repositories share it."""

    def __init__(self, path: Path | str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":  # Windows: per-user ACLs; chmod is a no-op
            try:
                self.path.parent.chmod(0o700)  # profiles are private
            except OSError:
                pass
        existed = self.path.exists() and self.path.stat().st_size > 0
        try:
            self.conn = sqlite3.connect(str(self.path))
        except sqlite3.Error as exc:
            raise DatabaseError(f"Could not open database: {exc}") from exc
        self.conn.row_factory = sqlite3.Row
        try:
            self.conn.execute("PRAGMA journal_mode=WAL")
            self.conn.execute("PRAGMA foreign_keys=ON")
            self.conn.execute("PRAGMA busy_timeout=5000")
            self._check_integrity()
            self._migrate(existed)
        except DatabaseError:
            self.conn.close()
            raise
        except sqlite3.Error as exc:
            # Corrupt / non-database file: report, never traceback.
            self.conn.close()
            raise DatabaseError(
                f"Database file is damaged or not a ChirType Academy "
                f"database ({exc}).") from exc
        if os.name != "nt":
            try:
                self.path.chmod(0o600)
            except OSError:
                pass

    # -- schema ------------------------------------------------------
    @property
    def schema_version(self) -> int:
        return int(self.conn.execute("PRAGMA user_version").fetchone()[0])

    def _check_integrity(self) -> None:
        row = self.conn.execute("PRAGMA quick_check").fetchone()
        if not row or row[0] != "ok":
            raise DatabaseError(
                f"Database integrity check failed: {row[0] if row else 'no result'}"
            )

    def _migrate(self, existed: bool) -> None:
        version = self.schema_version
        if version > SCHEMA_VERSION:
            raise DatabaseError(
                f"Database schema v{version} is newer than this app "
                f"(v{SCHEMA_VERSION}). Please update ChirType Academy."
            )
        if version == SCHEMA_VERSION:
            return
        if existed and version > 0:
            self._pre_migration_backup(version)
        while version < SCHEMA_VERSION:
            target = version + 1
            script = MIGRATIONS.get(target)
            if script is None:
                raise DatabaseError(f"No migration defined to schema v{target}")
            log.info("Migrating database schema v%d -> v%d", version, target)
            try:
                with self.conn:  # one transaction per migration
                    self.conn.executescript("BEGIN;\n" + script)
                    self.conn.execute(f"PRAGMA user_version={target}")
            except sqlite3.Error as exc:
                raise DatabaseError(
                    f"Migration to schema v{target} failed: {exc}"
                ) from exc
            version = target

    def _pre_migration_backup(self, from_version: int) -> Path:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = self.path.with_name(
            f"{self.path.stem}.pre-migration-v{from_version}-{stamp}.db"
        )
        # Flush WAL so the plain file copy is consistent.
        self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        shutil.copy2(self.path, backup)
        log.info("Pre-migration backup written: %s", backup.name)
        # Keep only the last 3 pre-migration backups.
        siblings = sorted(self.path.parent.glob(f"{self.path.stem}.pre-migration-*.db"))
        for old in siblings[:-3]:
            old.unlink(missing_ok=True)
        return backup

    # -- lifecycle ---------------------------------------------------
    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
