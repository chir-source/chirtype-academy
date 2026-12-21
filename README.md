# Free Offline English & Bengali Typing Tutor for Windows & Linux — ChirType Academy

**ChirType Academy — English & Bengali Typing Tutor** is a free,
fully offline touch-typing tutor for **Windows 10/11** and **Linux**
(Mint, Ubuntu, Debian, Fedora, Arch, openSUSE): structured English
(QWERTY) and Bengali (Unicode) courses from home-row basics to
professional speed training, a day-by-day 30–60 day learning
schedule, real-time practice with a finger-guided virtual keyboard,
typing tests, adaptive accuracy training, statistics with charts and
reports, typing games and custom practice.

Formerly called **Linux Typing Academy** — renamed to ChirType
Academy in 0.4.0 when the Windows edition arrived. Existing Linux
users upgrade in place (same package, same data folder) and keep
every profile, record and setting.

- **Free and fully offline.** No account, no cloud, no advertisements,
  no telemetry. Works without internet, forever.
- **Learn touch typing in 30–60 days** with a day-by-day schedule
  (30, 45 or 60 days, English or Bengali) and a personalised daily plan.
- **Bengali typing tutor** with grapheme-correct scoring (ক্ত counts
  as one character), Probhat finger guidance and IME support.
- **Lightweight.** Designed for 4 GB RAM / Intel Core i3.
- **Local data only.** Profiles and progress live in one SQLite
  database on your machine; typed text is not stored.
- **Original software and curriculum**, MIT licensed.

## Screenshots

| ![Dashboard with speed, accuracy, streak and weekly progress](docs/screenshots/dashboard-dark.png) | ![Learn to Type lesson with finger-guided keyboard](docs/screenshots/lesson-dark.png) |
|---|---|
| ![Bengali typing practice with Probhat keyboard guidance](docs/screenshots/practice-bengali-dark.png) | ![30–60 Day Schedule in Deep Ocean theme](docs/screenshots/schedule-ocean.png) |
| ![Statistics with net WPM and accuracy charts](docs/screenshots/statistics-dark.png) | ![Settings in the Sunset colour theme](docs/screenshots/settings-sunset.png) |

## Download the Bengali typing tutor for Windows

Get the latest release from the
[GitHub releases](https://github.com/chir-source/chirtype-academy/releases)
page. All downloads are 64-bit and fully offline; verify them
against `SHA256SUMS-0.4.0.txt` on the release page.

### Windows 10/11 — installer (recommended)

Download **`ChirType-Academy-0.4.0-Windows-Setup.exe`** and run it.
It installs for your user account only (no administrator password),
adds a Start Menu shortcut (desktop shortcut optional), and upgrades
in place keeping your data in `%LOCALAPPDATA%\ChirTypeAcademy`.
Uninstall from Windows Settings → Apps; your data folder is kept
unless you delete it yourself.

The installer is **not code-signed**, so Windows SmartScreen may
show "Windows protected your PC" — click **More info → Run anyway**.
Checking the file against `SHA256SUMS-0.4.0.txt` confirms it is the
genuine release file.

### Windows — portable zip (no installation)

Download **`ChirType-Academy-0.4.0-Windows-Portable.zip`**, unzip
anywhere, and run `ChirTypeAcademy.exe`. Same data folder as the
installer edition. See `README-WINDOWS.txt` inside the zip,
including Bengali keyboard setup on Windows (Win+Space to switch).

## Download for Linux (Mint, Ubuntu, Debian, Fedora, Arch)

On Linux every format shares the same data folder
(`~/.local/share/linux-typing-academy/` — the folder keeps its old
name so your data carries over). A backup made on Linux restores on
Windows and vice versa.

### Debian / Ubuntu / Linux Mint — `.deb` (recommended)

```bash
sudo apt install ./ChirType-Academy-0.4.0-Linux-amd64.deb
chirtype-academy
```

(The internal package name remains `linux-typing-academy`, so this
upgrades your existing Linux Typing Academy install in place. The
old `typing-academy` command still works too.)

### Fedora / Arch / openSUSE / any distro — AppImage

```bash
chmod +x ChirType-Academy-0.4.0-Linux-x86_64.AppImage
./ChirType-Academy-0.4.0-Linux-x86_64.AppImage
```

### Any distro, no installation — portable tarball

```bash
tar -xzf ChirType-Academy-0.4.0-Linux-Portable.tar.gz
cd chirtype-academy-0.4.0
./chirtype-academy
```

Every Linux format bundles a trimmed PySide6 (Mint 22 ships no
`python3-pyside6` apt package). The AppImage and portable editions
use your system's `python3` (3.11 or newer — Fedora 38+, Arch,
openSUSE Leap 15.6+/Tumbleweed, Debian 12+, Ubuntu 23.04+, Mint 22+)
plus common desktop libraries (libGL/libEGL, fontconfig, libxcb).
See [USER_MANUAL.md](USER_MANUAL.md).

## Learn touch typing in 30–60 days

Pick a 30-day (intensive), 45-day (steady) or 60-day (gentle)
schedule in the app, in English or Bengali, and follow the
day-by-day plan: each day's lesson, drill and checkpoint test are
chosen for you, with rest days, catch-up for missed days, streaks
and one-click starts — from home row to a final 5-minute
exam-style typing test.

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
