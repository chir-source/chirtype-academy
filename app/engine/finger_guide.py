"""Finger-key mapping data + animated guide state machine (pure).

The guide teaches which finger owns each key. Sequences are stepped
by the UI timer; the state machine here is testable without Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.engine.layouts import FINGER_NAMES, LAYOUTS, hand_for_finger, key_for_char

HOME_KEYS = {"qwerty": "asdfjkl;", "probhat": ""}  # probhat labels vary
ANCHOR_KEYS = ("f", "j")   # tactile bumps on a real keyboard


@dataclass(frozen=True)
class GuideStep:
    char: str
    finger: int | None
    finger_name: str
    hand: str
    note: str


def step_for(char: str, layout: str = "qwerty") -> GuideStep:
    key = key_for_char(char, layout)
    if char == " ":
        return GuideStep(char, 9, "Thumbs", "both",
                         "Space — either thumb, hands stay on home row.")
    if key is None:
        return GuideStep(char, None, "—", "", f"“{char}”")
    name = FINGER_NAMES[key.finger]
    hand = hand_for_finger(key.finger)
    home = "home-row key" if key.home else "reach from home row, then return"
    anchor = " Feel the bump — this is your anchor." if char in ANCHOR_KEYS else ""
    return GuideStep(
        char, key.finger, name, hand,
        f"“{char}” — {name.lower()} finger, {home}.{anchor}")


SEQUENCES: dict[str, tuple[str, str]] = {
    # key -> (title, text to step through; spaces are steps too)
    "home_row": ("Home row — where fingers rest", "asdf jkl; fdsa ;lkj"),
    "reach": ("Reaching up and down, then back home",
              "frf juj ded kik sws lol aqa ;p;"),
    "word": ("A real word, finger by finger", "learn typing"),
    "both_hands": ("Both hands together", "asdfjkl; qwer uiop zxcv bnm,"),
}


def sequence_steps(name: str, layout: str = "qwerty") -> list[GuideStep]:
    _title, text = SEQUENCES.get(name, SEQUENCES["home_row"])
    return [step_for(ch, layout) for ch in text]


def keys_for_finger(finger: int, layout: str = "qwerty") -> list[str]:
    _title, rows = LAYOUTS.get(layout, LAYOUTS["qwerty"])
    return [k.label for row in rows for k in row if k.finger == finger]


@dataclass
class GuideAnimator:
    """Play/pause/stop/step state for the animated finger guide."""
    steps: list[GuideStep] = field(default_factory=list)
    index: int = -1          # -1 = not started
    playing: bool = False
    speed: float = 1.0       # 0.5 slow, 1 normal, 2 fast
    loop: bool = True

    def load(self, steps: list[GuideStep]) -> None:
        self.steps = list(steps)
        self.index = -1
        self.playing = False

    @property
    def current(self) -> GuideStep | None:
        if 0 <= self.index < len(self.steps):
            return self.steps[self.index]
        return None

    @property
    def finished(self) -> bool:
        return bool(self.steps) and self.index >= len(self.steps)

    def play(self) -> GuideStep | None:
        if not self.steps:
            return None
        if self.finished or self.index < 0:
            self.index = 0
        self.playing = True
        return self.current

    def pause(self) -> None:
        self.playing = False

    def stop(self) -> None:
        self.playing = False
        self.index = -1

    def advance(self) -> GuideStep | None:
        """Move to the next step (timer tick or manual Next)."""
        if not self.steps:
            return None
        if self.index < 0:
            self.index = 0
            return self.current
        self.index += 1
        if self.index >= len(self.steps):
            if self.loop and self.playing:
                self.index = 0
            else:
                self.playing = False
                return None
        return self.current

    def step_back(self) -> GuideStep | None:
        if self.index > 0:
            self.index -= 1
        elif self.steps:
            self.index = 0
        return self.current

    def set_speed(self, speed: float) -> None:
        self.speed = min(max(float(speed), 0.25), 3.0)

    @property
    def interval_ms(self) -> int:
        return int(650 / self.speed)
