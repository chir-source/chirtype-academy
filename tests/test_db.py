import sqlite3

import pytest

from app.data.db import SCHEMA_VERSION, Database, DatabaseError

EXPECTED_TABLES = {
    "profiles", "settings", "sessions", "key_stats", "finger_stats",
    "lesson_progress", "daily_stats", "personal_records", "custom_texts",
}


def tables(db):
    return {r[0] for r in db.conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}


def test_fresh_database_creates_schema_v1(db):
    assert db.schema_version == SCHEMA_VERSION == 4
    assert EXPECTED_TABLES <= tables(db)
    # Diagnostic keystroke log must not exist until explicitly enabled.
    assert "keystroke_log" not in tables(db)


def test_foreign_keys_and_wal_enabled(db):
    assert db.conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert db.conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"


def test_reopen_keeps_data_and_version(tmp_path):
    path = tmp_path / "app.db"
    db = Database(path)
    db.conn.execute(
        "INSERT INTO profiles (name, created_at) VALUES ('Asha', '2026-12-15')")
    db.conn.commit()
    db.close()
    db2 = Database(path)
    assert db2.schema_version == 4
    assert db2.conn.execute("SELECT name FROM profiles").fetchone()[0] == "Asha"
    db2.close()


def test_migration_from_empty_v0_file(tmp_path):
    """An existing zero-version file migrates to v1."""
    path = tmp_path / "old.db"
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE legacy (x INTEGER)")
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.schema_version == 4
    assert EXPECTED_TABLES <= tables(db)
    db.close()


def test_newer_schema_is_refused(tmp_path):
    path = tmp_path / "future.db"
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA user_version=99")
    conn.commit()
    conn.close()
    with pytest.raises(DatabaseError):
        Database(path)
