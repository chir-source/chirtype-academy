"""Scoring definitions — the single source of truth (ARCHITECTURE §4).

Word = 5 units including spaces. Net WPM is the headline speed.
Accuracy = correct character keystrokes / all character keystrokes;
backspace neither raises nor lowers it, and correcting an error does
not erase it from accuracy.
"""

from __future__ import annotations

from dataclasses import dataclass

UNITS_PER_WORD = 5


@dataclass(frozen=True)
class Metrics:
    gross_wpm: float
    net_wpm: float
    accuracy: float        # percent 0..100
    cpm: float             # correct units per minute
    error_percent: float


def compute_metrics(*, total_keystrokes: int, correct_keystrokes: int,
                    correct_units: int, elapsed_s: float) -> Metrics:
    """total/correct keystrokes drive accuracy; correct_units (units
    currently correct in the text) drive net WPM/CPM. For a session
    typed without corrections the two correct counts coincide."""
    # Defensive clamping: inconsistent inputs (restored/edited data,
    # synthetic events) must never yield accuracy outside 0..100 or
    # negative speeds.
    total_keystrokes = max(int(total_keystrokes), 0)
    correct_keystrokes = min(max(int(correct_keystrokes), 0), total_keystrokes)
    correct_units = max(int(correct_units), 0)
    if elapsed_s <= 0:
        return Metrics(0.0, 0.0, 100.0 if total_keystrokes == 0 else
                       100.0 * correct_keystrokes / total_keystrokes,
                       0.0,
                       0.0 if total_keystrokes == 0 else
                       100.0 - 100.0 * correct_keystrokes / total_keystrokes)
    minutes = elapsed_s / 60.0
    gross = (total_keystrokes / UNITS_PER_WORD) / minutes
    net = (correct_units / UNITS_PER_WORD) / minutes
    accuracy = (100.0 * correct_keystrokes / total_keystrokes
                if total_keystrokes else 100.0)
    return Metrics(
        gross_wpm=gross, net_wpm=net, accuracy=accuracy,
        cpm=correct_units / minutes, error_percent=100.0 - accuracy,
    )
