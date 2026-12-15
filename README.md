# Typing Academy (Linux + Windows)

A complete, professional-grade desktop typing tutor for **Linux**
(Mint 22+/Cinnamon, x86_64) and **Windows 10/11** (64-bit): structured courses from home-row basics to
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
page. All formats are x86_64, fully offline. On Linux every format
shares the same data folder (`~/.local/share/linux-typing-academy/`);
on Windows data lives in `%LOCALAPPDATA%\TypingAcademy`. A backup
made on one system restores on the other.

### Debian / Ubuntu / Linux Mint — `.deb` (recommended)

```bash
sudo apt install ./linux-typing-academy_0.4.0_amd64.deb
typing-academy
```

### Fedora / Arch / openSUSE / any distro — AppImage

```bash
chmod +x Linux-Typing-Academy-0.4.0-x86_64.AppImage
./Linux-Typing-Academy-0.4.0-x86_64.AppImage
```

### Any distro, no installation — portable tarball

```bash
tar -xzf linux-typing-academy-0.4.0-linux-x86_64.tar.gz
cd linux-typing-academy-0.4.0
./typing-academy
```

### Windows 10/11 (64-bit) — installer (recommended)

Download `Typing-Academy-0.4.0-windows-x64-setup.exe` and run it.
It installs for your user account only (no administrator password),
adds a Start Menu shortcut, and upgrades in place keeping your data
in `%LOCALAPPDATA%\TypingAcademy`. Uninstall from Windows Settings →
Apps; your data folder is kept unless you delete it yourself.

The installer is **not code-signed**, so Windows SmartScreen may
show "Windows protected your PC" — click **More info → Run anyway**.
Verify the download against `SHA256SUMS-0.4.0.txt` on the release
page if you want to be sure it is the genuine file.

### Windows — portable zip (no installation)

Download `Typing-Academy-0.4.0-windows-x64-portable.zip`, unzip
anywhere, and run `TypingAcademy.exe`. Same data folder as the
installer edition. See `README-WINDOWS.txt` inside the zip,
including Bengali keyboard setup on Windows (Win+Space to switch).

Every Linux format bundles a trimmed PySide6 (Mint 22 ships no
`python3-pyside6` apt package). The AppImage and portable editions
use your system's `python3` (3.11 or newer — Fedora 38+, Arch,
openSUSE Leap 15.6+/Tumbleweed, Debian 12+, Ubuntu 23.04+, Mint 22+)
plus common desktop libraries (libGL/libEGL, fontconfig, libxcb).
Verify downloads against `SHA256SUMS-0.4.0.txt` on the release page.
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
The Windows build is packaged with PyInstaller (GPL with an
exception permitting distribution of the bundled app) and its
installer is built with Inno Setup (its own permissive licence);
neither changes this app's MIT licence. Windows binaries are built
by GitHub Actions (`.github/workflows/build-windows.yml`) from this
source: test suite, PyInstaller build, smoke tests and a silent
install/uninstall check run on a Windows runner for every build.
