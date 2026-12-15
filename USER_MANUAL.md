# Linux Typing Academy — User Manual

Version 0.1.2 · For Linux Mint 22+ (Cinnamon, x86_64)

## Install

```bash
sudo apt install ./linux-typing-academy_0.1.2_amd64.deb
typing-academy
```

Or find **Linux Typing Academy** in the application menu. Uninstalling
keeps your typing data; remove `~/.local/share/linux-typing-academy`
yourself if you also want the data gone.

## First run

Create a profile with your name. Each learner should have their own
profile — progress, records and settings are kept separate, only on
this computer. No account or internet is needed, ever.

## The modules

- **Dashboard** — practice time, current/best speed, accuracy, words
  typed, lessons, level, daily streak, weekly chart, recent results
  and a recommendation based on your real history.
- **Learn to Type** — the structured course. English: 5 levels,
  40 lessons (home row → professional transcription). Bengali:
  4 levels, 24 lessons. A lesson is *mastered* (★) at ≥95% accuracy
  at level speed; any lesson may be practised at any time.
- **Typing Practice** — free practice: language, category, length and
  optional time limit, with live WPM/accuracy and finger guidance.
- **Typing Tests** — 15 seconds to 10 minutes; common words, random
  words, sentences, paragraphs, numbers, punctuation or mixed.
  Detailed results and personal records per duration/category.
- **Accuracy Training** — analyses your actual mistakes, names your
  weakest keys and fingers, and builds targeted drills.
- **Typing Games** — Word Falling, Word Challenge, Time Attack,
  Accuracy Challenge, Key Master, Sentence Challenge.
- **Custom Practice** — paste your own text, import a TXT file, save
  favourite passages and custom lessons.
- **Statistics** — speed/accuracy/practice charts, error and finger
  analysis, improvement percentage, CSV and PDF export.
- **User Profiles** — create, switch, rename, set default, delete.
- **Settings** — theme, font size, language, keyboard layouts, sound,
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

Switch your system input method to Bengali (IBus layout or OpenBangla
Keyboard), choose a Bengali course/practice, and type normally. The
app receives composed Bengali text from the input method and scores
whole characters. Finger guidance on the virtual keyboard is exact
for fixed layouts such as Probhat and best-effort for phonetic input,
where the same character can be typed several ways.

## Your data

Profiles and progress live in
`~/.local/share/linux-typing-academy/typing-academy.db`. The text you
type is not stored — only aggregate statistics and texts you save
yourself. Use **Settings → Back up data** before moving computers,
and **Restore backup** on the new machine. CSV/PDF exports are in
Statistics and Settings.

## Tips for learning

1. Accuracy first, speed second. Slow down until you stop missing.
2. Keep fingers on the home row (A S D F / J K L ;) and eyes on screen.
3. Short daily sessions beat one long weekly session — protect the streak.
4. When the Accuracy page names a weak key, drill it for five minutes.
