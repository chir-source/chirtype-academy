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

![30–60 Day Schedule in Deep Ocean theme](docs/screenshots/schedule-ocean.png)

## Download & install

Get the file for your distribution from the
[GitHub releases](https://github.com/chir-source/linux-typing-academy/releases)
page. All formats are x86_64, fully offline, and share the same data
folder (`~/.local/share/linux-typing-academy/`).

### Debian / Ubuntu / Linux Mint — `.deb` (recommended)

```bash
sudo apt install ./linux-typing-academy_0.3.0_amd64.deb
typing-academy
```

### Fedora / Arch / openSUSE / any distro — AppImage

```bash
chmod +x Linux-Typing-Academy-0.3.0-x86_64.AppImage
./Linux-Typing-Academy-0.3.0-x86_64.AppImage
```

### Any distro, no installation — portable tarball

```bash
tar -xzf linux-typing-academy-0.3.0-linux-x86_64.tar.gz
cd linux-typing-academy-0.3.0
./typing-academy
```

Every format bundles a trimmed PySide6 (Mint 22 ships no
`python3-pyside6` apt package). The AppImage and portable editions
use your system's `python3` (3.11 or newer — Fedora 38+, Arch,
openSUSE Leap 15.6+/Tumbleweed, Debian 12+, Ubuntu 23.04+, Mint 22+)
plus common desktop libraries (libGL/libEGL, fontconfig, libxcb).
Verify downloads against `SHA256SUMS-0.3.0.txt` on the release page.
See [USER_MANUAL.md](USER_MANUAL.md).

## Run from source

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./launch.sh
```

## Features

**30–60 Day Schedule** — a day-by-day plan (30, 45 or 60 days,
English or Bengali) from home row to a final exam-style test, with
rest days, checkpoint tests, catch-up for missed days and one-click
starts · **six colour themes** (Midnight, Daylight, Deep Ocean,
Forest, Sunset, Royal Violet) with gradient shading and live preview
in Settings · **My Plan** — a personalised daily plan built from your own weak
keys/fingers, lesson progress and accuracy, each item with its reason
and one-click start · **animated finger guide** (which finger presses
which key, click-to-inspect, play/step animation) · Dashboard ·
Learn to Type (English 5 levels/40 lessons, Bengali 4 levels/24
lessons; exercises adapt to your weak keys) · Typing Practice ·
Typing Tests (15 s–10 min, 7 categories, personal records) ·
Accuracy Training with adaptive weak-key drills + weak-key heatmap ·
6 Typing Games · Custom Practice (paste/TXT import/favourites) ·
Statistics with charts, heatmap + CSV/PDF export · multiple local
profiles · backup/restore/reset.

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
Bundled PySide6/Qt libraries are used under LGPL-3.0 and can be
replaced with your own build; all curriculum content is original.
