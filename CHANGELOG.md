# Changelog

## 0.4.1 — 2026-12-25

- **Next button after drills:** weak-key/accuracy/test result now
  offers “Next: …” for the next unfinished plan practice.
- **My Plan moves on:** a completed lesson is no longer repeated
  as “continue previous exercise”; the next unfinished lesson is
  recommended. Dashboard gains **Start next practice**.
- **Line wrap fixed:** the space at a line break no longer paints
  over the next line's first character.
- **Shift guidance:** capitals/symbols instruct the opposite-hand
  Shift (highlighted on the virtual keyboard); wrong case shows a
  clear “Wrong case … counted as an error” message.
- No schema change; existing data and internal ids preserved.

## 0.4.0 — 2026-12-15

- **Renamed: ChirType Academy — English & Bengali Typing Tutor**
  (formerly Linux Typing Academy), on both Windows and Linux.
  Linux package name (`linux-typing-academy`), desktop-file id,
  icon name and data paths are deliberately unchanged, so existing
  installs upgrade in place and keep all data; the app menu,
  window and About show the new name, and a `chirtype-academy`
  command is added alongside `typing-academy`.
- **Now on Windows.** The same app — six colour themes, 30–60 day
  schedule, English + Bengali courses, My Plan, finger guide, tests,
  games, statistics — as a per-user installer
  (`ChirType-Academy-0.4.0-Windows-Setup.exe`, no admin rights,
  Start Menu shortcut, in-place upgrades) and a portable zip
  (`ChirType-Academy-0.4.0-Windows-Portable.zip`). Linux assets are
  renamed consistently (`ChirType-Academy-0.4.0-Linux-amd64.deb`,
  `-Linux-x86_64.AppImage`, `-Linux-Portable.tar.gz`,
  `-Source.zip`); one SHA256SUMS covers Linux + Windows + source.
- Platform paths: Windows data/logs/lock in
  `%LOCALAPPDATA%\ChirTypeAcademy` (survives upgrade/uninstall),
  macOS Application Support, Linux XDG unchanged;
  `TYPING_ACADEMY_DATA_DIR` override works everywhere. Backups are
  cross-platform (make one on Linux, restore it on Windows).
- Windows fixes found by running the full suite on a real Windows
  runner: font fallbacks (Segoe UI + Nirmala UI for Bengali
  shaping), key sounds via winsound (QtMultimedia excluded from the
  Windows bundle), backup validation URI handling for drive letters
  / spaces / `#` in paths, no POSIX chmod on Windows, dashboard
  stat cards wrap instead of overflowing at narrow widths with
  wider Windows fonts, fractional-DPI (125%/150%) rounding policy,
  app icon + version resource on the .exe.
- `--smoke-test` headless self-check (real main window + throwaway
  database, user data untouched) and `--version`.
- Windows binaries are built and verified on a GitHub Actions
  Windows runner (`.github/workflows/build-windows.yml`): full test
  suite on Windows, PyInstaller onedir build (pinned 6.22.3),
  smoke tests of the built, portable and silently-installed exe,
  Inno Setup installer, silent uninstall. The installer is
  unsigned, so SmartScreen may warn (More info → Run anyway) —
  stated in the README and release notes.
- No schema change (still v4); existing data is kept on every
  platform. Suite 135 → 143 tests.

## 0.3.0 — 2026-12-15

- **Colour-shaded UI with six themes.** Midnight Dark and Daylight
  Light (unchanged base colours) plus Deep Ocean, Forest, Sunset and
  Royal Violet. Gradient sidebar and primary buttons, shaded stat
  cards in different hues, colour-coded schedule phases, multi-hue
  weekly chart, finger-zone shading on the virtual keyboard, and a
  live preview (swatches + description) in Settings — applied
  immediately and saved per profile. Every theme is checked
  programmatically for WCAG contrast (all text/background pairs
  ≥ 4.5:1); correct/incorrect feedback keeps its underline/symbol
  marks, never colour alone. Narrow-window overflow in the schedule
  setup and Settings data buttons fixed with wrapping grids
  (regression-tested at the 900×600 minimum size).
- **30–60 Day Schedule.** New page: choose a 30, 45 or 60-day plan,
  English or Bengali course, start date and daily minutes target.
  Day-by-day tasks generated deterministically from the curriculum
  (every lesson covered; home row → rows/words → sentences →
  numbers/punctuation/speed → mastery), rest/review every seventh
  day, checkpoint tests, a final 5-minute exam-style test, and
  stage-appropriate accuracy/WPM guidance. Today/next-up hero card
  with progress bar, streak and catch-up for missed days (the plan
  never breaks), week-by-week colour-coded day list, tick days
  complete, one-click start into Learn/Accuracy/Tests, and a
  schedule summary on the Dashboard. Restarting/changing length
  keeps lesson progress. Schema v4 (schedule plans/completions),
  migrated automatically with a pre-migration backup; old backups
  still restore and migrate.
- Suite 111 → 135 tests (schedule engine/storage/migration, theme
  contrast/persistence, narrow-width layout).

## 0.2.0 — 2026-12-15

- Fixed the result-panel display overlapping/clipping on the Learn
  page (reported from a real Linux Mint PC with screenshot): stat
  blocks in a responsive scrollable panel, and the duplicate
  "Start exercise" button hides while a session/result is shown.
- **My Plan — personalised daily learning.** A plan generated from
  your own weak keys/fingers, lesson progress and recent accuracy:
  weak-key drill first (with the reason and error rates), next
  lesson (mastery-aware), then accuracy work or a check-up test
  depending on difficulty (accuracy-first below 90%, speed push at
  97%+). One-click start, estimated minutes, today's completion
  tracked, summary card on the Dashboard. New users get an honest
  starter plan. Lesson exercises and plan drills now over-use your
  weak keys inside real words — using only keys the course has
  taught so far. Weak-key improvement trend (this week vs last)
  shown from new daily per-key statistics (schema v3, migrated
  automatically with backup).
- **Animated finger guide.** Colour legend for every finger, home-row
  anchors (F/J bumps), click any key to see its finger and all its
  keys, finger names on keys, and Play/Pause/Stop/Step animation
  with speed control that pulses each key in its finger colour
  while naming the finger. Reduce-motion setting in Settings.
- Weak-key heatmap keyboard in Statistics and as a toggle in
  Accuracy Training (red = more errors).
- Suite 101 → 111 tests.

## 0.1.3 — 2026-12-15

- Fixed the session finish state looking stuck (reported from a real
  Linux Mint PC after a 60 s test: "it stuck here"). Finishing —
  timer expiry, text completed, or Stop — now replaces the typing
  area with a prominent result screen (net/gross WPM, accuracy,
  correct characters/min, errors, backspaces, time, keystrokes,
  personal-record note on tests), disables typing input, clears the
  cursor / next-key hint / remaining count / keyboard highlight, and
  offers Try again (same settings, new text), Next exercise/lesson
  in Lessons, and Change settings. Enter retries, Esc returns to
  setup. Stop mid-session shows a clearly labelled "Stopped early"
  result that does not count as a record; stopping before typing
  returns to setup. Results are recorded exactly once. Applies to
  Tests, Practice, Lessons, Accuracy Training, Custom Practice and
  runner-based games. Regression tests added (suite 93 → 101 tests).

## 0.1.2 — 2026-12-15

- Fixed typing text not scrolling (reported from a real Linux Mint
  PC): the practice view fitted only one line and showed the previous
  line, so upcoming words were invisible. The view now always shows
  at least three lines — previous, current and upcoming — and scrolls
  as typing advances, in Practice, Lessons, Tests, Accuracy Training,
  Custom Practice and games, English and Bengali. Regression tests
  added (suite 87 → 93 tests).

## 0.1.1 — 2026-12-15

Professional QA + security audit release. Verified bugs fixed
(regression tests added; suite 67 → 87 tests):

- Restore/backup hardening: strict backup validation (columns,
  foreign keys, no triggers/views, size cap), atomic restore with
  rollback, refusal to back up onto / restore from the live database,
  URI-safe paths. Corrupt database now reports cleanly instead of
  crashing; database/data folders are private (0600/0700).
- CSV formula-injection and PDF markup-injection neutralised;
  statistics daily-CSV export no longer overwrites the sessions CSV.
- Sessions record the profile/language/category/duration/lesson
  captured at start (mid-session changes no longer rewrite history);
  lesson exercise progression fixed (exercise 2 follows exercise 1).
- Paragraph tests/practice generate enough text for the full
  duration; input after the time limit is ignored; paste-faking a
  session is capped per input event.
- Corrupt/wrong-type settings fall back to defaults instead of
  crashing; headline-WPM and default-test-duration settings now work;
  OpenBangla/phonetic layout choice persists distinctly.
- Long custom texts: practice capped at 20,000 characters with a
  notice, line layout cached (repaint ~1 ms), single very long words
  wrap instead of painting off-screen. TXT import reads with a hard
  cap and strips control characters.
- Word Falling pauses when leaving the page, types Bengali clusters,
  and cannot teleport words after a hiccup.
- Metrics clamped to sane ranges; dashboard accuracy uses the same
  keystroke definition as session accuracy (schema v2 migration).
- Profile-name validation shared by create/rename; custom texts are
  profile-scoped; launcher uses safe module path; .deb Depends
  completed from actual library needs; pytest pin raised past
  CVE-2025-71176 (dev-only).

## 0.1.0 — 2026-12-15

First complete release.

- Dashboard with real statistics, weekly chart, streak, recommendations.
- Structured curriculum: English 5 levels / 40 lessons, Bengali
  4 levels / 24 lessons, mastery gates, manual practice always allowed.
- Real-time practice with custom-painted typing view, live metrics,
  pause/resume/restart, finger-guided virtual keyboard.
- Typing tests: 15 s–10 min, 7 categories, detailed results,
  personal records.
- Accuracy training and adaptive drills from weak-key/finger analysis.
- Statistics: WPM/accuracy/practice charts, error and finger analysis,
  improvement percentage, CSV and PDF export.
- Six games: Word Falling, Word Challenge, Time Attack, Accuracy
  Challenge, Key Master, Sentence Challenge.
- Custom practice: paste, TXT import, favourites, custom lessons.
- Bengali Unicode support with grapheme-cluster scoring and IME
  composition handling; Probhat layout guidance.
- Multiple local profiles, dark/light themes, settings, backup /
  restore / reset / export. Fully offline, MIT licence.
- Debian package with trimmed vendored PySide6 for Linux Mint 22+.
