from app.data.backup import backup_database, is_valid_backup, reset_progress
from app.data.repositories import ProfileRepository


def test_backup_round_trip(db, tmp_path):
    ProfileRepository(db).create("Asha")
    dest = backup_database(db, tmp_path / "backup.db")
    assert dest.exists()
    assert is_valid_backup(dest)


def test_invalid_backup_rejected(tmp_path):
    junk = tmp_path / "junk.db"
    junk.write_bytes(b"not a database at all")
    assert not is_valid_backup(junk)
    assert not is_valid_backup(tmp_path / "missing.db")


def test_reset_progress_keeps_profile_and_settings(db):
    profiles = ProfileRepository(db)
    profile = profiles.create("Asha")
    db.conn.execute(
        "INSERT INTO sessions (profile_id, kind, language, started_at,"
        " duration_s, total_units, correct_units, completed)"
        " VALUES (?, 'test', 'en', '2026-12-15T10:00:00+00:00', 60, 250, 240, 1)",
        (profile.id,))
    db.conn.execute(
        "INSERT INTO settings (profile_id, key, value) VALUES (?, 'theme', '\"light\"')",
        (profile.id,))
    db.conn.commit()
    reset_progress(db, profile.id)
    assert db.conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 0
    assert profiles.get(profile.id) is not None
    assert db.conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 1
