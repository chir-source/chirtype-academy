"""Backup, restore validation and reset-progress (database layer).

Restore is treated as importing untrusted data: the candidate file is
validated strictly (integrity, schema version, required tables AND
columns, foreign-key consistency, no triggers/views that could run
code-like SQL on later writes, sane size) before it may replace the
live database, and the swap is atomic with rollback to a safety copy.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from app.data.db import SCHEMA_VERSION, Database, DatabaseError

MAX_BACKUP_BYTES = 500_000_000

_REQUIRED_COLUMNS = {
    "profiles": {"id", "name", "created_at", "avatar_colour", "is_default"},
    "settings": {"profile_id", "key", "value"},
    "sessions": {"id", "profile_id", "kind", "language", "category",
                 "started_at", "duration_s", "total_units", "correct_units",
                 "error_units", "backspaces", "gross_wpm", "net_wpm",
                 "accuracy", "completed"},
    "key_stats": {"profile_id", "language", "unit", "attempts", "errors"},
    "finger_stats": {"profile_id", "language", "finger", "attempts", "errors"},
    "lesson_progress": {"profile_id", "lesson_id", "status"},
    "daily_stats": {"profile_id", "language", "day", "practice_s"},
    "personal_records": {"profile_id", "language", "kind", "net_wpm"},
    "custom_texts": {"id", "profile_id", "title", "body", "language"},
}


def _same_file(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def backup_database(db: Database, destination: Path | str) -> Path:
    """Consistent snapshot via VACUUM INTO, then integrity-checked."""
    destination = Path(destination)
    if _same_file(destination, db.path):
        raise DatabaseError(
            "Choose a different file for the backup — that is the live "
            "database itself.")
    if destination.is_dir():
        raise DatabaseError("Backup destination is a folder, not a file.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        destination.unlink()
    db.conn.execute("VACUUM INTO ?", (str(destination),))
    if os.name != "nt":
        try:
            destination.chmod(0o600)
        except OSError:
            pass
    if not is_valid_backup(destination):
        destination.unlink(missing_ok=True)
        raise DatabaseError("Backup failed its integrity check and was removed.")
    return destination


def is_valid_backup(path: Path | str) -> bool:
    """True only if the file is a Typing Academy DB this app can open."""
    path = Path(path)
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return False
        if path.stat().st_size > MAX_BACKUP_BYTES:
            return False
    except OSError:
        return False
    # as_uri() percent-encodes '?'/'#'/spaces (and handles Windows
    # drive letters) so a filename cannot inject URI parameters.
    uri = path.resolve().as_uri() + "?mode=ro"
    try:
        conn = sqlite3.connect(uri, uri=True)
        try:
            if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                return False
            if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
                return False
            version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            if version < 1 or version > SCHEMA_VERSION:
                return False
            objects = conn.execute(
                "SELECT type, name FROM sqlite_master"
                " WHERE name NOT LIKE 'sqlite_%'").fetchall()
            # Triggers/views in a restored file could execute SQL on
            # ordinary app writes; a genuine backup never contains any.
            if any(t in ("trigger", "view") for t, _n in objects):
                return False
            tables = {name for t, name in objects if t == "table"}
            required_columns = dict(_REQUIRED_COLUMNS)
            if version >= 4:
                # v4 backups must carry the schedule tables; older
                # backups legitimately lack them and are migrated
                # to v4 on restore.
                required_columns["schedule_plans"] = {
                    "id", "profile_id", "language", "length_days",
                    "start_date", "daily_minutes", "is_active"}
                required_columns["schedule_completions"] = {
                    "plan_id", "day_number", "completed_at"}
            if not set(required_columns) <= tables:
                return False
            for table, required in required_columns.items():
                columns = {r[1] for r in conn.execute(
                    f"PRAGMA table_info({table})")}
                if not required <= columns:
                    return False
            return True
        finally:
            conn.close()
    except sqlite3.Error:
        return False


def restore_database(db: Database, source: Path | str) -> Path:
    """Replace the live database with a validated backup, atomically.

    Returns the safety-copy path of the previous database. On any
    failure the previous database is put back and reopened, so the
    app is never left with a closed/corrupt connection.
    """
    source = Path(source)
    if _same_file(source, db.path):
        raise DatabaseError(
            "That file is the current database; nothing to restore.")
    if not is_valid_backup(source):
        raise DatabaseError(
            "That file is not a valid ChirType Academy backup. "
            "Nothing has been changed.")
    db_path = db.path
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safety = db_path.with_name(f"{db_path.stem}.before-restore-{stamp}.db")
    incoming = db_path.with_name(f".{db_path.name}.restore-incoming")
    db.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    shutil.copy2(db_path, safety)
    try:
        shutil.copy2(source, incoming)
        if os.name != "nt":
            try:
                incoming.chmod(0o600)
            except OSError:
                pass
        db.conn.close()
        os.replace(incoming, db_path)          # atomic swap
        for suffix in ("-wal", "-shm"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)
        reopened = Database(db_path)            # migrates if older
        db.conn = reopened.conn
    except Exception as exc:
        # Roll back: restore safety copy and reopen whatever we can.
        try:
            incoming.unlink(missing_ok=True)
            os.replace(safety, db_path)
            for suffix in ("-wal", "-shm"):
                Path(str(db_path) + suffix).unlink(missing_ok=True)
            db.conn = Database(db_path).conn
        except Exception:
            pass
        raise DatabaseError(
            f"Restore failed and your previous data was put back: {exc}"
        ) from exc
    return safety


def reset_progress(db: Database, profile_id: int,
                   include_custom_texts: bool = False) -> None:
    """Clear a profile's progress; keep profile and settings."""
    with db.conn:
        # Schedule plans are progress too: completions cascade
        # from plans, so deleting plans clears both.
        db.conn.execute(
            "DELETE FROM schedule_plans WHERE profile_id=?", (profile_id,))
        for table in ("sessions", "key_stats", "finger_stats",
                      "key_daily_stats", "lesson_progress",
                      "daily_stats", "personal_records"):
            db.conn.execute(f"DELETE FROM {table} WHERE profile_id=?", (profile_id,))
        if include_custom_texts:
            db.conn.execute(
                "DELETE FROM custom_texts WHERE profile_id=?", (profile_id,)
            )
