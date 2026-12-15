# Linux Typing Academy — Development Roadmap

Phase-gated development. Every phase ends the same way: run the app,
test what was built, run the automated suite, fix bugs, verify earlier
features still work, take a backup, update `DEVELOPMENT_STATUS.md`.
A feature is never claimed complete without testing, and the sidebar
only ever shows modules that really work in that build.

Effort is relative (S/M/L), not a calendar promise — phases are done
when their exit criteria pass, not when a date arrives.

## Phase 1 — Architecture, shell, database, dashboard  ·  M

- Project skeleton per ARCHITECTURE.md §3; `launch.sh`,
  `requirements.txt`, logging, XDG paths, single-instance guard.
- SQLite layer: schema v1, migrations framework, repositories
  (DATABASE_DESIGN.md).
- Profile creation/selection (first-run flow), per-profile settings.
- Main window: sidebar navigation, dark/light themes, keyboard
  shortcuts, About page.
- Dashboard with **real** statistics from the database (correctly
  showing zeros/empty states for a new profile — no placeholder data),
  stat cards, weekly-progress chart, streak calculation.
- Settings page: theme, font size, sound on/off (stored; sounds arrive
  with the engine), cursor style.
- Tests: DB creation/migration, profile CRUD, streak/aggregate queries,
  offscreen UI smoke test.

**Exit:** app launches on VM and (via source or test build) on Mint;
create profile → dashboard shows true empty state → change theme →
restart → everything persisted. Suite green.

## Phase 2 — Typing engine, virtual keyboard, basic practice  ·  L

- `engine/`: grapheme segmentation, session state machine, metrics
  (ARCHITECTURE.md §4), text generation from word lists.
- Custom-painted typing view: per-unit states, cursor styles,
  line wrapping, live WPM/accuracy/time/errors, pause/resume/restart.
- Virtual keyboard widget: QWERTY layout data, next-key highlight,
  finger colours, wrong-key flash, home-row guidance.
- Practice page: duration, difficulty, category, word count, mode.
- Session results saved; dashboard and recent-results become live.
- Optional key sounds (small bundled samples, off by default).
- Tests: metrics golden values, grapheme corpus (English + Bengali
  strings even before Bengali mode), session state transitions,
  pause/timing with a fake clock.

**Exit:** full practice loop works end-to-end; hand-checked WPM/
accuracy against a stopwatch calculation; no visible typing lag;
results persist and move the dashboard numbers.

## Phase 3 — Structured curriculum  ·  L

- Curriculum JSON format + validator; English track, 5 levels:
  1. Beginner — keyboard intro, home row, finger placement, spacebar,
     capitals, basic punctuation.
  2. Elementary — upper/lower/number rows, combinations, short words,
     simple sentences, capitalization, punctuation.
  3. Intermediate — paragraphs, common vocabulary, numbers/symbols,
     mixed case, rhythm.
  4. Advanced — long-form, professional/technical text, programming
     text, complex punctuation, difficult combinations, speed work.
  5. Professional — high-speed, accuracy-focused, extended sessions,
     business correspondence, academic passages, transcription.
- Each lesson: objectives, instructions, exercises, keyboard guidance,
  evaluation, completion/mastery status, unlock progression.
- Lesson browser with level map and progress indicators.
- Tests: every lesson file validates; every exercise is typeable with
  the keys taught up to that point (checked mechanically).

**Exit:** a beginner can start at Lesson 1 and progress through the
course with mastery gates working; progress survives restart.

## Phase 4 — Typing tests  ·  M

- Durations 15 s / 30 s / 60 s / 2 / 3 / 5 / 10 min.
- Categories: random words, common English, sentences, paragraphs,
  numbers, punctuation, mixed.
- Gross/net WPM, accuracy, keystrokes, correct/incorrect units,
  backspaces, error %; detailed result screen with per-key error map
  and comparison to personal best.
- Personal records per duration/category; test history.
- Tests: timer accuracy with fake clock, category generators produce
  only allowed character sets, record-keeping rules.

**Exit:** results match hand calculation; records update only when
genuinely beaten; history feeds statistics.

## Phase 5 — Accuracy training & adaptive learning  ·  M

- Weak-key / weak-finger / slow-area analysis from stored statistics.
- Dedicated modes: accuracy, mistake reduction, rhythm (steady-pace
  feedback), difficult combinations, Key Master-style selected keys.
- Adaptive drill generator + dashboard recommendations with stated
  reasons; difficulty adjustment; mastery thresholds configurable.
- Tests: analysis on synthetic histories with known weaknesses
  (the drill must target the planted weak keys).

**Exit:** plant a weakness (e.g. always miss `s`), and the app finds
it, recommends the right drill, and the drill measurably targets it.

## Phase 6 — Statistics, charts, reports  ·  M

- Daily/weekly/monthly views; WPM & accuracy progression; practice
  time; error frequency; finger performance; lesson completion;
  personal records; improvement percentages.
- Custom chart widgets (line/bar), theme-aware, with data tables
  accessible for screen-reader/keyboard users.
- Export: CSV (sessions, daily stats) and PDF report (Qt `QPdfWriter`).
- Tests: aggregates against seeded database with known answers;
  CSV/PDF generation smoke tests.

**Exit:** every number on the statistics page traces to a query whose
answer was verified on seeded data; exports open correctly.

## Phase 7 — Games & custom practice  ·  M

- Games: Word Falling, Word Challenge, Time Attack, Accuracy
  Challenge, Key Master, Sentence Challenge. Lightweight `QPainter`
  rendering, fixed-timestep logic in pure Python, difficulty levels,
  game results recorded (kept separate from test records).
- Custom practice: paste text, import TXT (UTF-8, size-capped,
  sanitised), select paragraphs, save favourites, custom lessons,
  difficulty/duration choice.
- Tests: game logic (spawn/score/game-over) without UI; TXT import
  edge cases (BOM, CRLF, huge file, invalid UTF-8).

**Exit:** all six games playable start-to-finish; imported Bengali TXT
practices correctly at cluster level (input method permitting).

## Phase 8 — Bengali support & layouts  ·  L

- Bengali track: curriculum (vowel/consonant order designed for
  typing, conjuncts introduced gradually), word lists, passages.
- IME integration: preedit display, committed-cluster input,
  composition-aware backspace; IBus fixed layouts (Probhat/Jatiya
  layout data for finger guidance) and OpenBangla phonetic mode
  (best-effort guidance, honestly labelled).
- Layout manager: QWERTY + Bengali layouts selectable per track;
  OS-layout mismatch detection and guidance.
- **Real-hardware test matrix on the user's Mint PC** with IBus and
  OpenBangla — this phase is not done on VM evidence alone.
- Tests: Bengali grapheme corpus expanded (conjuncts, reph, ZWJ),
  curriculum validation for the Bengali track.

**Exit:** user types Bengali lessons/tests on Mint with their real
input method; scoring and cursor behave per ARCHITECTURE.md §7.

## Phase 9 — UI refinement, optimisation, accessibility  ·  M

- Visual polish pass (icons, spacing, transitions), full keyboard
  navigation, focus visibility, contrast check in both themes,
  scalable fonts, reduced-motion respect.
- Performance audit against ARCHITECTURE.md §10 budgets on
  4 GB-class constraints; startup profiling; memory check.
- Error-handling sweep: corrupt DB recovery path, unwritable data
  dir, missing fonts; user-facing messages in plain language.

**Exit:** budgets measured and met (or honestly reported); keyboard-only
walkthrough of every page succeeds.

## Phase 10 — Testing, packaging, release  ·  M

- Full test pass + manual Mint checklist (TESTING_STRATEGY.md).
- `.deb` with trimmed vendored PySide6 (proven route), desktop
  launcher, icon set, changelog; AppImage if practical.
- README/USER_MANUAL finalised; version 1.0.0; release notes.
- Backup of final source; optional public GitHub repo + release
  (user's decision, as with previous projects).

**Exit:** fresh install on the user's Mint PC from the `.deb` alone,
first-run profile creation, a lesson, a test, and a Bengali session
all work; uninstall leaves user data intact unless purged.

## Standing rules (every phase)

1. No fake buttons, no placeholder statistics, no dead menu items.
2. Scoring changes require updating ARCHITECTURE.md §4 and the golden
   tests in the same commit — never silently.
3. Existing working features are regression-tested before a phase is
   called done.
4. Backups before risky changes; nothing deleted without permission.
5. `DEVELOPMENT_STATUS.md` updated at each phase end with what was
   tested, how, and what remains unverified.
