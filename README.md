# Linux Typing Academy

A complete, professional-grade desktop typing tutor for **Linux Mint 22+**
(Cinnamon, x86_64): structured courses from home-row basics to
professional speed training, real-time practice with a finger-guided
virtual keyboard, timed tests, adaptive accuracy training, statistics
with charts and reports, typing games, custom practice, and both
**English (QWERTY)** and **Bengali (Unicode)** training.

- **Fully offline.** No account, no cloud, no advertisements, no telemetry.
- **Lightweight.** Designed for 4 GB RAM / Intel Core i3.
- **Local data only.** Profiles and progress live in one SQLite
  database on your machine; typed text is not stored.
- **Original software and curriculum**, MIT licensed.

![Dashboard](docs/screenshots/dashboard-dark.png)

## Install (Linux Mint 22+)

```bash
sudo apt install ./linux-typing-academy_0.1.1_amd64.deb
typing-academy
```

The `.deb` bundles a trimmed PySide6 (Mint 22 ships no
`python3-pyside6` apt package). See [USER_MANUAL.md](USER_MANUAL.md).

## Run from source

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./launch.sh
```

## Features

Dashboard · Learn to Type (English 5 levels/40 lessons, Bengali
4 levels/24 lessons) · Typing Practice · Typing Tests (15 s–10 min,
7 categories, personal records) · Accuracy Training with adaptive
weak-key drills · 6 Typing Games · Custom Practice (paste/TXT import/
favourites) · Statistics with charts + CSV/PDF export · multiple
local profiles · dark/light themes · backup/restore/reset.

Scoring: net WPM headline, 5 characters = 1 word, accuracy immune to
backspace correction, Bengali conjuncts count as one character.
Definitions in [ARCHITECTURE.md](ARCHITECTURE.md) §4 and in-app (About).

## Development

Python 3.12 + PySide6 (Widgets) + SQLite, custom charts, pure-Python
typing engine. Docs: [ARCHITECTURE.md](ARCHITECTURE.md),
[DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md),
[DATABASE_DESIGN.md](DATABASE_DESIGN.md),
[TESTING_STRATEGY.md](TESTING_STRATEGY.md),
[DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md).

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest
packaging/build-deb.sh
```

## Licence

MIT — Copyright © 2026 Sathi Patra. See [LICENSE](LICENSE).
