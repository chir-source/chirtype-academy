# Linux Typing Academy — Database Design

Single SQLite database per installation, all profiles inside it.
Location: `~/.local/share/linux-typing-academy/typing-academy.db`
(XDG data dir). WAL journal mode, foreign keys on, `busy_timeout` set.
Schema version stored in `PRAGMA user_version`; migrations are
numbered, forward-only, each in a transaction, and tested by upgrading
a fixture database from every previous version.

Design principles:

- **Aggregates, not surveillance.** Session summaries and per-key
  counters are stored; the text a user typed is not, except custom
  texts they explicitly save. Optional keystroke logging is a
  diagnostic toggle, off by default, in its own table that can be
  cleared independently.
- **Scores are stored with their inputs** (units, correct units,
  seconds) so any displayed number can be re-derived and audited;
  WPM/accuracy columns are caches of `engine/metrics.py`, never a
  second formula.
- **English and Bengali never mix** in statistics: every session and
  statistic row carries `language` (`en`/`bn`).

## Tables (schema v1, Phases 1–2; later phases add, never repurpose)

### profiles
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| name | TEXT NOT NULL | display name, unique case-insensitively |
| created_at | TEXT (ISO 8601 UTC) | |
| avatar_colour | TEXT | UI accent, no image files needed |
| is_default | INTEGER 0/1 | profile opened at startup |

### settings
| Column | Type | Notes |
|---|---|---|
| profile_id | INTEGER FK → profiles, cascade delete | |
| key | TEXT | e.g. `theme`, `font_size`, `sound_on`, `cursor_style`, `layout_en`, `layout_bn`, `headline_wpm` |
| value | TEXT | JSON-encoded scalar |
| PK | (profile_id, key) | unknown keys ignored on read (forward compatible) |

### sessions
One row per completed/abandoned practice, lesson exercise, test or game.

| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| profile_id | INTEGER FK | |
| kind | TEXT | `practice` / `lesson` / `test` / `game` / `custom` / `drill` |
| language | TEXT | `en` / `bn` |
| category | TEXT | test/practice category or game name |
| lesson_id | TEXT NULL | curriculum id when kind=lesson |
| started_at | TEXT ISO UTC | |
| duration_s | REAL | active typing time, pauses excluded |
| total_units | INTEGER | grapheme clusters typed (character keystrokes) |
| correct_units | INTEGER | |
| error_units | INTEGER | |
| backspaces | INTEGER | |
| gross_wpm / net_wpm / accuracy | REAL | cache of metrics.py output |
| completed | INTEGER 0/1 | finished vs abandoned (abandoned still counts practice time, never records) |
| target_duration_s | INTEGER NULL | for timed tests |

Indexes: `(profile_id, started_at)`, `(profile_id, kind, category)`.

### key_stats
Per-profile, per-language, per-target-unit aggregates — the fuel for
adaptive learning. Updated in the same transaction as the session row.

| Column | Type | Notes |
|---|---|---|
| profile_id, language, unit | PK parts | unit = grapheme cluster text |
| attempts | INTEGER | |
| errors | INTEGER | |
| latency_ema_ms | REAL | exponential moving average inter-key latency |
| last_seen_at | TEXT ISO UTC | for decay of old weakness |

### finger_stats
Same shape keyed by `(profile_id, language, finger)` where finger is
1–8 (index→pinky, left then right) or 9/10 thumbs; derived from the
active layout's finger map at session time.

### lesson_progress
| Column | Type | Notes |
|---|---|---|
| profile_id, lesson_id | PK | lesson_id from curriculum JSON, stable across versions |
| status | TEXT | `available` / `in_progress` / `completed` / `mastered` |
| best_accuracy, best_net_wpm | REAL | |
| attempts | INTEGER | |
| completed_at, mastered_at | TEXT NULL | |

### daily_stats
Rollup maintained transactionally with each session, so dashboard and
streak queries never scan history.

| Column | Type | Notes |
|---|---|---|
| profile_id, language, day | PK | day = local date `YYYY-MM-DD` (user's timezone — streaks are a local concept) |
| practice_s | REAL | |
| sessions | INTEGER | |
| units_typed, correct_units | INTEGER | |
| best_net_wpm | REAL | |

### personal_records
| Column | Type | Notes |
|---|---|---|
| profile_id, language, kind, category, target_duration_s | PK | |
| net_wpm, accuracy | REAL | |
| session_id | INTEGER FK | the session that set it |
| achieved_at | TEXT | |

### custom_texts
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| profile_id | INTEGER FK | |
| title, body | TEXT | body size-capped at import (e.g. 200 KB) |
| language | TEXT | detected, user-correctable |
| is_favourite | INTEGER | |
| created_at | TEXT | |

### keystroke_log (optional, diagnostic only)
Created only when the user enables it; cleared on disable.
`session_id, seq, unit_expected, unit_typed, correct, latency_ms`.
Never exported, never in backups unless present at backup time
(user is told).

## Derived data rules

- **Streak:** consecutive local days ending today (or yesterday, if
  today has no session yet) with `practice_s > 0` in `daily_stats`.
- **Current level:** highest curriculum level with ≥1 mastered lesson,
  else Level 1. **Lessons completed:** count of `completed`/`mastered`.
- **Weekly progress:** sum of `practice_s` and mean accuracy over the
  last 7 local days vs the 7 before.
- **Improvement %:** mean net WPM of last 10 completed tests vs the
  10 before (same language); shown only when both windows exist —
  otherwise the UI says "not enough data yet", never invents a number.

## Backup, restore, reset, export

- **Backup:** `VACUUM INTO` a timestamped file chosen by the user
  (consistent snapshot, integrity-checked with `PRAGMA integrity_check`).
- **Restore:** open candidate file read-only, verify it is a Typing
  Academy DB and `user_version` ≤ current; snapshot current DB first,
  then replace; run migrations if older.
- **Reset progress:** per profile, deletes sessions/stats/progress/
  records in one transaction, keeps profile + settings + custom texts
  (separate explicit option to delete those). Confirmed by typing the
  profile name.
- **Export user data:** CSV of sessions + daily stats; PDF report
  (Phase 6). Export is the user's data in open formats, always available.

## Integrity and failure handling

- `PRAGMA foreign_keys=ON`, all multi-table writes transactional.
- On startup: quick integrity check; on failure, offer restore from
  the automatic pre-migration backup rather than crashing or silently
  starting empty.
- Automatic backup taken before every schema migration, kept in the
  data dir (last 3).
