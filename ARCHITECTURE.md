# Linux Typing Academy — Architecture

Status: **approved 2026-12-15; implemented as v0.1.0**
(see DEVELOPMENT_STATUS.md). This document was the Phase 0 deliverable
requested before implementation.

## 1. Environment inspected

Development/verification environment (this VM) vs. target machine:

| Item | This VM (verified 2026-12-15) | Target (user's PC) |
|---|---|---|
| OS | Ubuntu 24.04.5 LTS, x86_64 | Linux Mint 22+, Cinnamon, x86_64 |
| Python | 3.12.3 | 3.12 (Mint 22 default) |
| SQLite | 3.45.1 (stdlib) | same |
| PySide6 | not installed in VM system Python; pip-only | no apt package on Mint 22 (proven during Linux Data Recovery Professional) |
| Bengali fonts | Noto Sans/Serif Bengali present | Noto Bengali ships with Mint |
| Packaging tools | `dpkg-deb` present | — |

Reusable, already-proven assets from Linux Data Recovery Professional:
the trimmed-PySide6 vendoring script (~60–83 MB instead of the ~666 MB
wheel), the `.deb` build script pattern, desktop-file/icon handling,
and the phase-gated workflow with `DEVELOPMENT_STATUS.md`.

## 2. Technology decision

**Python 3.12 + PySide6 (QtCore/QtGui/QtWidgets only) + SQLite (stdlib).**
No other runtime dependencies.

Why:

- **Fits the hardware.** A Qt Widgets app of this scope idles at roughly
  60–120 MB RAM and starts in about a second on an i3. Typing input is
  event-driven; there is no per-frame work except in games.
- **Fits the platform.** Native look on Cinnamon, proper keyboard and
  input-method (IBus) integration through Qt, good Bengali text shaping
  via HarfBuzz inside Qt.
- **Fits the team.** Same stack as Linux Data Recovery Professional;
  packaging route already solved and tested on the user's real Mint PC.
- **Offline by construction.** No network code at all.

Deliberately avoided:

- **QtCharts** — extra vendored libraries and GPL-licensed module;
  charts here are simple (line/bar) and will be small custom
  `QPainter` widgets: lighter, theme-aware, fully under our control.
- **QML / QtWebEngine** — heavy, unnecessary; the reason the trimmed
  vendor tree stays small.
- **reportlab / matplotlib / pandas** — PDF export uses Qt's own
  `QPdfWriter` + `QTextDocument`; CSV uses the stdlib. Statistics are
  plain SQL aggregates.
- **Electron / web wrapper** — memory cost alone disqualifies it on 4 GB.

Dev-only dependencies: `pytest` (and `pytest-qt` only if it earns its
place; offscreen Qt smoke tests can run without it).

## 3. Module architecture

```
linux-typing-academy/
├── app/
│   ├── main.py                  # entry point, single-instance, logging setup
│   ├── config.py                # paths (XDG), app constants, settings keys
│   ├── engine/                  # PURE PYTHON — no Qt imports, fully unit-tested
│   │   ├── session.py           # TypingSession state machine
│   │   ├── metrics.py           # WPM / accuracy / CPM — single source of truth
│   │   ├── graphemes.py         # grapheme-cluster segmentation (Bengali-safe)
│   │   ├── textgen.py           # word/sentence/drill generation from corpora
│   │   └── adaptive.py          # weak-key/finger analysis, drill recommendation
│   ├── data/
│   │   ├── db.py                # SQLite connection, migrations, transactions
│   │   ├── repositories.py      # profiles, sessions, progress, stats queries
│   │   └── backup.py            # export / restore / reset
│   ├── curriculum/
│   │   ├── loader.py            # loads + validates lesson JSON
│   │   └── content/             # versioned JSON: levels, lessons, word lists
│   │       ├── en/  bn/         # English and Bengali tracks, kept separate
│   ├── ui/
│   │   ├── main_window.py       # sidebar shell, page stack, shortcuts
│   │   ├── theme.py             # dark/light palettes, stylesheet generation
│   │   ├── widgets/
│   │   │   ├── typing_view.py   # custom-painted practice text (see §5)
│   │   │   ├── virtual_keyboard.py
│   │   │   ├── charts.py        # line/bar chart widgets (QPainter)
│   │   │   └── stat_card.py
│   │   └── pages/               # dashboard, learn, practice, tests,
│   │                            # accuracy, games, custom, statistics,
│   │                            # profiles, settings, about
│   ├── games/                   # game logic (pure) + thin Qt views
│   └── reports/                 # CSV + PDF report builders
├── tests/                       # engine, db, curriculum, ui smoke (offscreen)
├── packaging/                   # vendor-pyside6.sh, build-deb.sh, icon, .desktop
├── launch.sh
├── requirements.txt
└── docs (README, ARCHITECTURE, ROADMAP, DATABASE_DESIGN,
          TESTING_STRATEGY, DEVELOPMENT_STATUS)
```

Rules that keep this honest:

1. **`engine/` never imports Qt.** Every calculation that decides a
   score is testable without a display and cannot be broken by UI work.
2. **UI pages are thin.** They render engine state and forward key
   events; they contain no scoring logic.
3. **Curriculum is data, not code.** Lessons, word lists and keyboard
   layouts are versioned JSON, validated by tests. Adding a lesson
   never means editing Python.
4. **One metrics module.** Dashboard, tests, games and reports all call
   `engine/metrics.py`. There is exactly one WPM formula in the app.

## 4. Typing engine and scoring rules (fixed definitions)

These definitions are the contract; changing them later would silently
rewrite every user's history, so they are decided now and documented
in-app (About / test result screen).

- **Unit of typing = grapheme cluster** (what a reader sees as one
  character). For English this equals one character. For Bengali,
  ক্ত is 3 code points but **one** unit; vowel signs (া ি ী …) attach
  to their consonant. Segmentation is implemented in
  `engine/graphemes.py` (combining marks, virama conjuncts, ZWJ/ZWNJ)
  and cross-checked against Qt's `QTextBoundaryFinder` in tests.
- **Word = 5 units including spaces** (the international typing-test
  convention), so scores are comparable with other tutors.
- **Gross WPM** = (all units typed ÷ 5) ÷ minutes.
- **Net WPM** = (correct units ÷ 5) ÷ minutes. Headline speed is net.
- **Accuracy** = correct character keystrokes ÷ all character
  keystrokes × 100. Backspace is counted and reported separately; it
  neither raises nor lowers accuracy, and correcting an error does not
  erase it from accuracy (it does fix the text). This prevents
  backspace-farming and matches professional tutors.
- **CPM** (characters per minute, correct units) shown alongside WPM;
  it is the fairer headline for Bengali, where words are longer.
- **Timing** uses a monotonic clock, starts on the **first keystroke**
  (not on page open), and paused time is excluded. Test durations end
  the session at the limit; lesson/practice sessions end on completion
  or user stop.
- **Per-key statistics** record, for each target unit: attempts,
  errors, and mean inter-key latency (EMA). Finger statistics derive
  from the layout's finger map. These power adaptive training.
- A settings option may *display* gross instead of net as headline,
  but both are always stored; stored history never changes meaning.

## 5. Practice view rendering

The practice text is a **custom-painted widget**, not a `QTextEdit`:

- Only visible lines are laid out and painted; a keystroke repaints
  one line region. No rich-text document is rebuilt per keystroke —
  this is what keeps typing latency invisible on an i3.
- States per unit: pending, current (cursor block/underline/bar,
  configurable), correct, incorrect (with the wrong unit optionally
  shown). Colour is never the only signal (underline/weight too) for
  colour-blind users.
- Line wrapping is computed on grapheme clusters with proper Bengali
  shaping per line via `QTextLayout`; the cursor advances by cluster.

## 6. Virtual keyboard and finger guidance

- Layouts are JSON data: rows of keys with label, shifted label,
  finger (1–8 + thumbs), hand, and home-row flag. QWERTY ships first;
  the format admits Dvorak/Colemak and Bengali layouts later without
  code changes.
- Finger colour coding is consistent everywhere (keyboard, lesson
  diagrams, finger-performance chart).
- Next required key is highlighted; a wrong physical key flashes.
  Physical-key identification uses Qt key codes + native scan code
  where available, so guidance stays correct even if the OS layout
  differs from the training layout (mismatch is detected and the user
  is told, rather than silently mis-scored).

## 7. Bengali support — the hard part, designed honestly

Physical keys, OS layouts and input methods are three different things:

- **English mode:** key events carry the character directly
  (`QKeyEvent.text()`). Straightforward.
- **Bengali mode:** the user types through an input method — IBus with
  a Bengali layout (e.g. Probhat/Jatiya fixed layouts) or OpenBangla
  Keyboard (Avro phonetic). Qt receives **composition** events:
  preedit text while composing, then a committed string that may be
  several code points at once. The engine therefore consumes
  *committed grapheme clusters*, not raw keystrokes, in Bengali mode,
  and the practice view shows the preedit inline.
- Consequences, stated plainly:
  - Scoring (correct/incorrect clusters, WPM/CPM, accuracy) works
    identically in both languages.
  - **Per-finger guidance in Bengali mode is best-effort**: with a
    phonetic IME there is no fixed key→character map, so the virtual
    keyboard highlights the target cluster and, for fixed layouts
    (Probhat/Jatiya definitions we ship as data), the key. The UI says
    which mode it is in instead of pretending.
  - Backspace during composition belongs to the IME first; the engine
    only sees it when no composition is active.
- Bengali curriculum is a **separate track** (its own lessons, word
  lists, progress), not a translation skin over English lessons.
- This needs real-hardware verification with IBus/OpenBangla on the
  user's Mint PC in Phase 8; the VM cannot prove IME behaviour.
  The engine's cluster-based design is what makes that phase feasible
  without rework.

## 8. Adaptive learning (local, explainable)

No external AI, no black box. From stored per-key statistics:

- **Weakness score** per unit = weighted error rate + latency penalty,
  decayed over time so old weakness fades as the user improves.
- **Drill generator** builds practice text over-representing weak
  units inside real words where possible (not random letter soup,
  except in early key-drills where that is the point).
- **Mastery gate:** a lesson is "mastered" at configurable thresholds
  (default ≥ 95% accuracy and level-appropriate WPM, over the lesson's
  exercises). The next lesson unlocks on mastery; **manual practice of
  anything is always allowed** — gates guide, they do not imprison.
- **Recommendations** on the dashboard name their reason
  ("Your left ring finger misses 's' often — 5-minute drill"),
  because a recommendation the user cannot inspect is not trustworthy.

## 9. Data, privacy, safety

- SQLite at `~/.local/share/linux-typing-academy/` (XDG), settings in
  the same DB per profile; logs at `~/.local/state/...`, rotated, and
  containing no typed content.
- **Typed text is not stored** beyond aggregate statistics and session
  summaries. Custom practice texts are stored only when the user saves
  them. Optional per-keystroke logging is off by default and exists
  only as a diagnostic toggle.
- Backup = copy of the DB file (with integrity check); restore
  validates schema version before replacing; reset-progress is
  per-profile and confirmed. Schema migrations are versioned and
  tested (see DATABASE_DESIGN.md).

## 10. Performance budgets (acceptance criteria, not hopes)

| Metric | Budget on target hardware |
|---|---|
| Cold startup to interactive dashboard | ≤ 1.5 s |
| Idle RAM | ≤ 150 MB |
| Idle CPU | ~0% (no timers running when idle) |
| Keystroke → highlight repaint | one frame; no visible lag at 120 WPM |
| Database size after a year of daily use | < 20 MB (aggregates, not keystroke logs) |
| `.deb` size | ≤ ~35 MB (trimmed vendored PySide6, compressed) |

## 11. Technical risks

| Risk | Impact | Mitigation |
|---|---|---|
| Bengali IME composition behaviour differs between IBus layouts and OpenBangla | Broken scoring/cursor in Bengali mode | Cluster-based engine from day one; Phase 8 real-hardware test matrix; preedit handled explicitly |
| Grapheme segmentation edge cases (conjuncts, ZWJ, reph) | Cursor lands mid-character; unfair errors | Own segmenter + property tests vs Qt `QTextBoundaryFinder`; curated Bengali test corpus |
| OS keyboard layout ≠ training layout | Wrong finger guidance, confusing errors | Detect via key/scan codes, warn, offer layout switch guidance |
| WPM definition disputes / inconsistency | Scores not comparable; user distrust | Single metrics module, definitions fixed in §4, shown in-app, golden-value tests |
| PySide6 not in Mint apt | Install failure for end users | Proven trimmed-vendor `.deb` route from previous project |
| Scope creep across 11 modules | Nothing finished | Phase gates with exit criteria; each phase ships working software; no fake buttons — unfinished pages do not appear in the sidebar until real |
| Font/rendering differences on Mint vs VM | Layout overflow, clipped Bengali | Test on user's Mint PC each phase from Phase 2; font fallbacks pinned (Noto Sans / Noto Sans Bengali) |
| Long-term DB growth / corruption | Lost progress | Aggregates only, WAL mode, integrity check, backup/restore, migration tests |

## 12. Decisions (approved by the user, 2026-12-15)

1. Stack: Python 3.12 + PySide6 Widgets + SQLite, custom charts. *(§2)*
2. Scoring definitions exactly as §4 (net WPM headline, accuracy
   immune to backspace correction, 5-unit word).
3. Bengali as separate track; finger guidance best-effort under
   phonetic IME, exact under fixed layouts. *(§7)*
4. Mastery gates unlock lessons, manual practice always allowed. *(§8)*
5. Package name `linux-typing-academy`, command `typing-academy`,
   `.deb` first, AppImage second.
6. Licence MIT; curriculum/texts original, written for this app.
7. Sidebar shows only modules that are actually implemented in the
   current build (no placeholder pages), growing phase by phase.
