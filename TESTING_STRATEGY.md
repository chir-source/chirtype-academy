# Linux Typing Academy — Testing Strategy

Rule zero: **never claim a feature is complete without testing it,**
and always say which kind of testing it was — automated, manual in
the VM, or manual on the user's real Linux Mint PC. Code inspection
is not a runtime test.

## 1. Automated tests (pytest, run every phase)

### Engine (pure Python, the highest-value tests)
- **Metrics golden values:** hand-computed cases for gross/net WPM,
  accuracy, CPM — including edge cases (0 units, sub-second sessions,
  all errors, backspace correction not restoring accuracy).
- **Grapheme segmentation:** curated corpus — English punctuation and
  capitals; Bengali vowel signs (কা কি কী), conjuncts (ক্ত ক্ষ জ্ঞ),
  reph (র্ক), ZWJ/ZWNJ forms, mixed Bengali+digits+Latin. Cross-checked
  against Qt `QTextBoundaryFinder` grapheme boundaries.
- **Session state machine:** start-on-first-keystroke, pause/resume
  excluding paused time (fake clock), restart, completion, abandon;
  timed-test cutoff at exactly the limit.
- **Text generation:** category generators emit only allowed character
  sets; lesson exercises use only keys taught up to that lesson
  (mechanical check over the whole curriculum).
- **Adaptive analysis:** synthetic histories with planted weak keys /
  fingers must produce drills targeting exactly those; decay behaviour
  verified.

### Database
- Fresh creation, migration from every prior schema version (fixture
  DBs), foreign-key cascade on profile delete.
- Aggregates (streak, weekly progress, records, improvement %) against
  seeded data with known answers, including timezone/day-boundary cases.
- Backup → restore round-trip; corrupt-file restore is refused safely;
  reset-progress deletes exactly what it promises.

### Curriculum & content
- Every lesson/layout/word-list JSON validates against its schema;
  ids unique and stable; every lesson has objectives, instructions
  and ≥1 exercise; Bengali content is valid Unicode (NFC) with no
  stray Latin in Bengali lessons (and vice versa, except where intended).

### UI smoke (Qt offscreen platform)
- App constructs, every sidebar page opens, theme switch applies,
  typing view accepts synthetic key events and updates state,
  virtual keyboard highlights the expected next key.
- These prove wiring, not look-and-feel; visuals are judged manually.

### Packaging (Phase 10)
- `.deb` builds, installs in a clean Ubuntu 24.04 container/VM,
  launches offscreen, desktop file validates, uninstall keeps user data.

## 2. Manual testing

### In the VM (each phase)
- Walk the phase's new feature end-to-end; screenshot key screens
  (dashboard, practice, keyboard, results) in both themes.
- Hand-verify one WPM/accuracy result with a stopwatch calculation.

### On the user's Linux Mint PC (the real test bench)
From Phase 2 onward, each phase that changes interaction ships a
short checklist for the Mint PC, because the VM cannot prove:
- real keyboard feel/latency and Cinnamon window behaviour,
- Bengali input via IBus / OpenBangla (Phase 8 matrix: each IME ×
  lesson, test, custom text, backspace-during-composition),
- font rendering of Bengali conjuncts at practice sizes,
- performance on 4 GB RAM / i3 (startup time, memory, typing lag).
A phase touching input is not "done" until its Mint checklist passes
or the user explicitly defers it.

## 3. Performance verification (Phase 9, spot-checked earlier)

Measured, not estimated, against ARCHITECTURE.md §10 budgets:
cold startup time, idle RAM/CPU (`/usr/bin/time -v`, `top`),
keystroke repaint behaviour at simulated 120 WPM, database size after
a seeded year of daily sessions. Results recorded in
DEVELOPMENT_STATUS.md with the machine they were measured on.

## 4. Regression discipline

- Full suite runs before any phase is declared complete; a red suite
  blocks the phase, full stop.
- Bug fixes land with a test that fails without the fix.
- Scoring-definition changes update ARCHITECTURE.md §4 and the golden
  tests in the same change.
- Backups of the project tree before each phase's risky work;
  DEVELOPMENT_STATUS.md records test counts actually run, separating
  re-run results from earlier reports.

## 5. Honest limits

- Offscreen UI tests cannot judge aesthetics, animation smoothness or
  real IME composition; those are manual/Mint items above.
- VirusTotal-style scanning, if wanted for release builds, is run only
  on the user's request for that build, as with previous projects.
