# ChirType Academy — English & Bengali Typing Tutor — User Manual

Version 0.4.0 · For Linux Mint 22+ (Cinnamon, x86_64) and Windows 10/11 (64-bit)

## Install

```bash
sudo apt install ./ChirType-Academy-0.4.0-Linux-amd64.deb
chirtype-academy
```

Or find **ChirType Academy** in the application menu. (Formerly
Linux Typing Academy; the package and data folder keep their old
names, so upgrading keeps all your data. The old `typing-academy`
command still works.) Uninstalling
keeps your typing data; remove `~/.local/share/linux-typing-academy`
yourself if you also want the data gone.

### Windows

Run `ChirType-Academy-0.4.0-Windows-Setup.exe` (per-user install,
no administrator password; Start Menu shortcut, optional desktop
shortcut), or unzip `ChirType-Academy-0.4.0-Windows-Portable.zip`
anywhere and run `ChirTypeAcademy.exe`. The installer is not
code-signed, so SmartScreen may say "Windows protected your PC" —
click **More info → Run anyway**. Upgrading keeps your data;
uninstalling (Windows Settings → Apps) also keeps it. Your data
lives in `%LOCALAPPDATA%\ChirTypeAcademy`.

## First run

Create a profile with your name. Each learner should have their own
profile — progress, records and settings are kept separate, only on
this computer. No account or internet is needed, ever.

## The modules

- **Dashboard** — practice time, current/best speed, accuracy, words
  typed, lessons, level, daily streak, weekly chart, recent results,
  today's plan summary and a recommendation from your real history.
- **30–60 Day Schedule** — choose a 30-day (intensive), 45-day
  (steady, recommended) or 60-day (gentle) plan, English or Bengali,
  a start date and a daily minutes target. Each day shows exactly
  what to do: the day's lesson(s), a drill, and on checkpoint days a
  timed test, with accuracy/WPM guidance for your stage. Every
  seventh day is rest/light review, and the final day is a 5-minute
  exam-style test. Use the Start buttons to jump straight into the
  lesson, drill or test, and tick **Done** when finished. Missed a
  day? It stays open as catch-up — the plan never breaks, just
  continue from the next open day. Restarting or changing length
  keeps all lesson progress.
- **Learn to Type** — **My Plan** at the top: today's personalised
  plan (weak-key drill with reasons, next lesson, accuracy work or a
  check-up test), each item one click to start, ticked off as you
  complete it. Below it, the structured course. English: 5 levels,
  40 lessons (home row → professional transcription). Bengali:
  4 levels, 24 lessons. A lesson is *mastered* (★) at ≥95% accuracy
  at level speed; any lesson may be practised at any time. Lesson
  exercises adapt: your weak keys appear more often, using only keys
  taught so far. The **Finger guide** button opens the animated
  finger-key mapping guide (Play/Pause/Step, speed, click any key).
  If animation bothers you, enable *Reduce motion* in Settings.
- **Typing Practice** — free practice: language, category, length and
  optional time limit, with live WPM/accuracy and finger guidance.
- **Typing Tests** — 15 seconds to 10 minutes; common words, random
  words, sentences, paragraphs, numbers, punctuation or mixed.
  Detailed results and personal records per duration/category.
- **Accuracy Training** — analyses your actual mistakes, names your
  weakest keys and fingers, builds targeted drills, and can colour
  the keyboard as a weak-key heatmap.
- **Typing Games** — Word Falling, Word Challenge, Time Attack,
  Accuracy Challenge, Key Master, Sentence Challenge.
- **Custom Practice** — paste your own text, import a TXT file, save
  favourite passages and custom lessons.
- **Statistics** — speed/accuracy/practice charts, error and finger
  analysis, weak-key heatmap keyboard, improvement percentage,
  CSV and PDF export.
- **User Profiles** — create, switch, rename, set default, delete.
- **Settings** — colour theme (Midnight Dark, Daylight Light, Deep
  Ocean, Forest, Sunset, Royal Violet — preview swatches, applies
  immediately, saved per profile), font size, language, keyboard layouts, sound,
  cursor style, headline speed, test defaults, backup/restore/reset.
- **About** — scoring definitions, privacy and licence.

Keyboard shortcuts: `Ctrl+1` … `Ctrl+9`, `Ctrl+0` switch pages,
`Ctrl+Q` quits.

## How scoring works

- One word = 5 characters including spaces.
- **Net WPM** (headline) = correct characters ÷ 5 ÷ minutes.
- **Gross WPM** = all characters typed ÷ 5 ÷ minutes.
- **Accuracy** = correct keystrokes ÷ all character keystrokes.
  Backspace is counted separately; correcting a mistake fixes the
  text but does not erase the error from accuracy.
- Timing starts on your first keystroke; paused time is excluded.
- Bengali conjuncts (ক্ত, ক্ষ, জ্ঞ) count as one character each.

## Bengali typing

Switch your system input method to Bengali — on Linux an IBus layout
or OpenBangla Keyboard; on Windows add a Bengali keyboard in
Settings → Time & language and switch with Win+Space — choose a
Bengali course/practice, and type normally. The
app receives composed Bengali text from the input method and scores
whole characters. Finger guidance on the virtual keyboard is exact
for fixed layouts such as Probhat and best-effort for phonetic input,
where the same character can be typed several ways.

## Your data

Profiles and progress live in
`~/.local/share/linux-typing-academy/typing-academy.db` on Linux and
`%LOCALAPPDATA%\ChirTypeAcademy\typing-academy.db` on Windows. The text you
type is not stored — only aggregate statistics and texts you save
yourself. Use **Settings → Back up data** before moving computers,
and **Restore backup** on the new machine. CSV/PDF exports are in
Statistics and Settings.

## Tips for learning

1. Accuracy first, speed second. Slow down until you stop missing.
2. Keep fingers on the home row (A S D F / J K L ;) and eyes on screen.
3. Short daily sessions beat one long weekly session — protect the streak.
4. When the Accuracy page names a weak key, drill it for five minutes.
