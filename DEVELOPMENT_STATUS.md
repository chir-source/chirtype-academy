# ChirType Academy — Development Status

Last updated: 2026-12-15 (v0.4.0 — Windows release)

## Current state

**Complete application, version 0.4.0 (Linux + Windows).** Built phase by phase
(1–10) in one continuous development run after the user approved the
architecture and asked for only the final outcome.

Delivered:

- **Dashboard** — real DB statistics, weekly chart, streak,
  recommendations, recent results, honest empty states.
- **Learn to Type** — English 5 levels / 40 lessons, Bengali
  4 levels / 24 lessons (original curriculum JSON), objectives,
  instructions, mastery gates (≥95% accuracy at level speed),
  manual practice always allowed.
- **Typing Practice** — custom-painted typing view, live WPM /
  accuracy / time / errors / remaining, pause/resume/restart,
  language/category/length/duration selection.
- **Virtual keyboard** — QWERTY + Probhat layout data, next-key
  highlight, finger colour coding + named finger guidance,
  wrong-key flash, home-row markers.
- **Typing Tests** — 15 s / 30 s / 60 s / 2 / 3 / 5 / 10 min,
  7 categories, gross/net WPM, accuracy, keystrokes, backspaces,
  error %, detailed result, personal records.
- **Accuracy Training + adaptive learning** — weak-key/finger
  analysis from real history, adaptive drills, rhythm/accuracy/
  combination/Key Master modes.
- **Statistics** — WPM/accuracy/practice charts (7/30/90 days),
  error-frequency and finger-performance charts, improvement %,
  personal records, CSV + PDF export.
- **Games** — Word Falling, Word Challenge, Time Attack, Accuracy
  Challenge, Key Master, Sentence Challenge.
- **Custom Practice** — paste, TXT import (BOM/CRLF/size/invalid
  UTF-8 handled), saved texts, favourites, custom lessons.
- **Bengali** — grapheme-cluster engine (ক্ত = 1 unit), IME
  composition handling (preedit + committed clusters), separate
  curriculum track, Probhat guidance, phonetic best-effort labelled.
- **Profiles/settings** — multiple local profiles, dark/light themes,
  font size, language, layouts, sound (bundled WAV tones via
  QSoundEffect or paplay/aplay fallback), cursor style, headline WPM,
  test defaults, backup/restore/reset/export.
- **Packaging** — `.deb` (24 MB) with trimmed vendored PySide6
  (QtCore/QtGui/QtWidgets), desktop file, icons 16–256 px,
  `typing-academy` launcher, README/USER_MANUAL/CHANGELOG/LICENSE.
  AppImage deferred: the .deb covers Mint (the target); an AppImage
  would add ~80 MB of duplicated Qt for no target-platform benefit.

## Colour themes + 30–60 day schedule (2026-12-15, v0.3.0)

Plan (decided autonomously per standing instruction): extend the
palette system rather than restyle pages individually — six named
themes drive one generated stylesheet (gradients, tinted stat
cards, phase colours, progress bars) plus palette-aware painting
(keyboard finger-zone wash, multi-hue chart, success colour).
Schedule as a pure deterministic engine (`app/engine/schedule.py`)
over the existing curriculum + schema v4 storing only plan
parameters/completions, so restarts/restores regenerate identical
days and old backups migrate losslessly.

Delivered: themes Midnight/Daylight (base colours unchanged),
Deep Ocean, Forest, Sunset, Royal Violet; Settings live preview;
WCAG contrast ≥4.5:1 verified programmatically for every
text/background pair incl. tints/phases. Schedule page with
30/45/60-day English/Bengali plans, start date, daily minutes,
today/next-up hero, progress/streak/catch-up, week-grouped
colour-coded days, per-day completion, one-click lesson/drill/test
starts, Dashboard summary. Narrow-width (900×600) overflow found
by new regression test in schedule setup + Settings buttons and
fixed with wrapping grids. Suite 111 → 135 passed. Screenshots
added: dashboard-ocean, schedule-ocean, schedule-sunset,
settings-sunset, learn-violet. Not yet tested on the user's Mint
PC or with a real Bengali IME (same honest limit as before).

## Verification (actually run, 2026-12-15, VM Ubuntu 24.04)

- **Automated tests: 87 passed** (67 original + 20 audit regression tests in tests/test_audit_fixes.py) (`QT_QPA_PLATFORM=offscreen pytest`):
  metrics golden values, grapheme corpus cross-checked against Qt
  QTextBoundaryFinder, session timing/pause/backspace with fake
  clock, DB schema/migrations/cascade, streak/weekly/dashboard
  aggregates with known answers, curriculum validation incl.
  keys-taught check for early lessons, adaptive planted-weakness,
  game logic, TXT import edges, backup/reset, offscreen UI smoke
  (all 11 pages, theme/font/profile switching, first-run logic).
- **Screenshots**: 13 rendered from a throwaway seeded DB
  (docs/screenshots/), visually inspected; clipping found and fixed
  (keyboard overflow, practice controls, lesson layout).
- **Launch smoke**: app started offscreen via `launch.sh` and stayed
  running (killed by timeout as expected).
- **Performance spot-check (VM, offscreen)**: startup to dashboard
  1.01 s including interpreter/Qt import; max RSS 88 MB. Budgets
  (≤1.5 s, ≤150 MB) met on the VM; not measured on the target i3.
- **.deb**: built (24,877,000 bytes), `dpkg-deb --info/--contents`
  verified (142 files: app, curriculum, sounds, vendored Qt,
  launcher, desktop file, icons, docs).

## Honest limits / not tested

- **Not tested on the user's real Linux Mint PC** — install, Cinnamon
  behaviour, real keyboard feel and performance on the 4 GB i3
  remain to be confirmed there.
- **Real IBus / OpenBangla hardware behaviour not tested** (impossible
  in the VM). Bengali composition handling follows Qt's input-method
  contract and cluster scoring is unit-tested, but the Phase 8 Mint
  IME matrix still needs a real-hardware pass.
- The packaged .deb was not extracted/installed in the VM (execution-
  risk check on the package listing); contents were verified by
  listing, and the same code runs from source. First real install
  test is on Mint.
- Probhat row labels are best-effort layout data; phonetic guidance
  is labelled best-effort in-app.
- Sound playback depends on QtMultimedia (source installs) or
  paplay/aplay (packaged install); silent if neither is available.

## Phase checklist

- [x] Phase 0 — Planning & architecture documents
- [x] Phase 1 — Shell, database, dashboard
- [x] Phase 2 — Typing engine, virtual keyboard, practice
- [x] Phase 3 — Structured curriculum (English, 5 levels)
- [x] Phase 4 — Typing tests
- [x] Phase 5 — Accuracy training & adaptive learning
- [x] Phase 6 — Statistics, charts, reports (CSV/PDF)
- [x] Phase 7 — Games & custom practice
- [x] Phase 8 — Bengali support & keyboard layouts (Mint IME matrix pending hardware)
- [x] Phase 9 — UI refinement, optimisation, accessibility
- [x] Phase 10 — Testing, packaging (.deb; AppImage deferred, see above)

## QA / security audit (2026-12-15, v0.1.1)

Full professional audit: code review of every module, adversarial
probes (metrics bounds, corrupt DB, backup/restore attacks, CSV/PDF
injection, settings corruption, mid-session profile/category changes,
long-text layout performance, 10k-session aggregates), OSV dependency
check (PySide6/shiboken6 6.9.2 clean; pytest dev-only CVE-2025-71176,
pin raised to 9.0.3), packaging verification (dpkg-deb info/contents,
ldd/readelf dependency audit, no personal data in zip/.deb).
All verified Critical/High/Medium findings fixed; see CHANGELOG 0.1.1.
Post-fix spot-checks (VM, offscreen): startup 0.54 s, max RSS 100 MB,
20k-char practice repaint ~1 ms after first layout, dashboard query
over 10,002 sessions 6 ms. VirusTotal was not run (user approval
required per build). Mint hardware + real IME limits unchanged.

## Multi-format release (2026-12-15, v0.1.1)

At the user's request ("upload release of different version so any
linux user can use it"), v0.1.1 (the audited build — v0.1.0 is NOT
released) is packaged in three formats for the GitHub release:
`.deb` (Debian/Ubuntu/Mint, 24 MB), AppImage (universal, 30 MB,
packaging/build-appimage.sh) and portable tar.gz (32 MB,
packaging/build-portable.sh), plus source zip and SHA256SUMS.
AppImage/portable bundle the trimmed PySide6 but use host
python3 >= 3.11 (bundled Qt needs glibc >= 2.28) and common desktop
libs. Verified in VM: AppImage extracted AppRun, AppImage direct
(--appimage-extract-and-run) and extracted portable tarball each
started offscreen with a throwaway data dir and created their DB;
tarball listing clean (121 files, no DBs/caches/personal data).
GitHub release v0.1.1 created as DRAFT; asset upload from the
assistant side fails (uploads.github.com), so the user attaches the
files in the browser and publishes. Mint hardware + real IME limits
unchanged.

## Typing-view scrolling fix (2026-12-15, v0.1.2)

First real-hardware feedback: user ran the app on his Linux Mint PC
and reported in Accuracy Training that "all the words which i have to
type is not displaying. it is fixed at a certain place" — screenshot
showed one fully-typed line with 138 characters remaining invisible.
Root cause: the typing view's 140 px height fitted exactly one line
under the old paint formula (1.55 line spacing), and that line was the
previous one, so current/upcoming text was never painted. Reproduced
offscreen at 900x140 (identical one-line display). Fix: tighter line
spacing, minimum height fitting three lines, visible-line calculation
from real geometry, scroll logic guaranteeing the current line is
visible and never last while upcoming text exists, view stretches in
the session layout. Applies everywhere the typing view is used,
English and Bengali. Six regression tests added
(tests/test_typing_view.py); suite 87 -> 93 passed. All formats
rebuilt as 0.1.2; GitHub release draft retargeted to v0.1.2.

## Session finish-state fix (2026-12-15, v0.1.3)

Second real-hardware report: user finished a 60 s test on Mint
(22 WPM, 100% accuracy, record updated, scrolling fix confirmed
working) but wrote "it stuck here" — the typing view still showed
text with cursor, "945 characters left", "Next: Space" and
Pause/Restart/Stop, with only small result text at the bottom and
typing silently dead. Root cause: SessionRunner._show_result only
set a small label; no finish state existed. Fix: single finish path
(timer expiry / completion / Stop) landing in a result panel that
replaces the typing area (net/gross WPM, accuracy, CPM, errors,
backspaces, time, keystrokes, personal-record note on tests),
input disabled in view + engine, cursor/next-key/remaining/keyboard
highlight cleared, Pause/Stop replaced by Try again (same settings,
new text via page handlers), Next exercise/lesson (Lessons) and
Change settings; Enter retries, Esc goes to setup (result state
only). Stop mid-session shows labelled "Stopped early" result (not
a record); stop before typing returns to idle. Recorded exactly
once (guard + regression tests). Elapsed capped at time limit.
Eight regression tests added (tests/test_finish_state.py);
suite 93 -> 101 passed. Screenshot:
docs/screenshots/test-result-state.png. All formats rebuilt as
0.1.3; GitHub release draft retargeted to v0.1.3. Not yet
re-tested on the user's Mint PC; real IME behaviour still untested.

## Personalised learning + finger guide (2026-12-15, v0.2.0)

Third real-hardware report (Mint screenshot, Learn page, Exercise
complete 9 net WPM): result stats grid overlapped/clipped in the
narrow right pane and the big "Start exercise 2" button showed above
the result panel duplicating Try again/Next/Change settings. User
also asked for personalised learning focused on difficult keys, a
clear finger-key mapping guide with animation, and other improvements
at our choice.

Fixes/features:
- Result panel rebuilt: stat blocks (value over caption) in a
  2-column grid inside a scroll area, smaller headline, short
  captions — scrolls instead of overlapping at any pane width.
  SessionRunner emits state_changed; Learn hides Start button,
  objectives and plan card while running/finished (single action
  row). Keyboard/session buttons only show while typing. Lesson
  list items have full-title tooltips.
- My Plan (engine/plan.py, pure + explainable): daily plan from weak
  keys/fingers, lesson statuses, recent accuracy and today's
  sessions — weak-key drill with error-rate/finger reasons, next
  lesson (mastery-aware), accuracy drill vs 60 s test by difficulty
  (accuracy-first <90%, speed push >=97%). One-click start on Learn,
  summary + Open-my-plan on Dashboard, completion ticked from real
  sessions recorded today (plan categories). New user: honest
  starter plan (guide, lesson 1, home-row drill).
- Adaptive text: personalised_text() over-uses weak keys inside real
  words/groups using ONLY taught keys; used by plan drills and
  blended into lesson exercises when weak keys are in the lesson's
  allowed set.
- Weak-key trend: schema v3 key_daily_stats (migration with
  pre-migration backup; reset/backup updated), trend = last 7 days
  vs prior 7, shown on Learn plan card when evidence suffices.
- Finger guide dialog: colour legend for all fingers, home-row/F-J
  anchor explanation, finger names on keys (toggle), click any key
  to inspect its finger + all that finger's keys, animated sequences
  (home row / reach / word / both hands) pulsing keys in finger
  colour with Play/Pause/Stop/Step-back/Step and speed control;
  engine/finger_guide.py state machine is unit-tested. Reduce-motion
  setting disables pulsing. Bengali Probhat shown; phonetic
  best-effort note kept.
- Weak-key heatmap keyboard in Statistics and as an Accuracy
  Training toggle (red wash by error rate).
- Tests: 10 new (tests/test_personalised.py); suite 101 -> 111.
  Screenshots: my-plan-dark, learn-result-fixed,
  finger-guide-animation, statistics-heatmap, dashboard-plan
  (seeded throwaway DB, visually inspected; plan-card overflow and
  guide-control overflow found and fixed).
- All formats rebuilt as 0.2.0. Not yet re-tested on the user's Mint
  PC; real IBus/OpenBangla IME behaviour still untested.


## Windows release + rename (2026-12-15, v0.4.0)

Decisions: version 0.4.0 ("now on Windows" + rename is a feature
release, not a patch) with Linux formats rebuilt at the same
version so one release/SHA256SUMS covers everything. Product name
on BOTH platforms: **ChirType Academy — English & Bengali Typing
Tutor** (Sathi's decision; formerly Linux Typing Academy). Internal
Linux ids deliberately unchanged for clean upgrades: deb package
`linux-typing-academy`, desktop file `linux-typing-academy.desktop`,
icon `linux-typing-academy`, XDG data/state paths, DB filename;
new `chirtype-academy` command added, `typing-academy` kept.
Windows data in `%LOCALAPPDATA%\ChirTypeAcademy` (state subfolder
for log/lock), per-user Inno Setup installer into
`%LOCALAPPDATA%\Programs\ChirType Academy` (no admin), portable
zip, PyInstaller onedir windowed `ChirTypeAcademy.exe` with
multi-size .ico + version resource, QtMultimedia excluded
(winsound for key sounds), font fallbacks Segoe UI/Nirmala UI,
backup-URI/chmod/dashboard-overflow Windows fixes (found by the
first Windows CI run: 4 failures — POSIX mode assert, `?` illegal
in Windows filenames x2, stat-card overflow with Segoe UI),
`--smoke-test`/`--version`. Asset names: ChirType-Academy-0.4.0-
Windows-Setup.exe / -Windows-Portable.zip / -Linux-amd64.deb /
-Linux-x86_64.AppImage / -Linux-Portable.tar.gz / -Source.zip.
Repo slug stays chir-source/linux-typing-academy (rename optional
later; GitHub redirects old slug, but not done without Sathi's
explicit go-ahead). Real Windows build via GitHub Actions
windows-latest (`.github/workflows/build-windows.yml`, read-only
permissions; workflow_dispatch via API token returned 403
"Resource not accessible by personal access token", so builds are
triggered by pushing the v0.4.0 tag): full suite on Windows,
PyInstaller 6.22.3 pinned (CVE-2025-59042 affected <6.0.0 only),
smoke tests of built + portable + silently installed exe, Inno
Setup compile, silent uninstall, artifacts uploaded. Installer
unsigned — SmartScreen "More info -> Run anyway" documented; no
signing claim. Honest limits: built/smoke-tested on a GitHub
Windows runner, not yet on a real Windows PC; Bengali IME on
Windows untested.
