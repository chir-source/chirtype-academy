"""Keyboard layout data: rows, finger assignment, hand.

Finger numbers: 1-4 left index..pinky is NOT used; instead we number
1=left pinky ... 4=left index, 5=right index ... 8=right pinky,
9=left thumb, 10=right thumb (matches DATABASE_DESIGN finger_stats).
"""

from __future__ import annotations

from dataclasses import dataclass

FINGER_NAMES = {
    1: "Left pinky", 2: "Left ring", 3: "Left middle", 4: "Left index",
    5: "Right index", 6: "Right middle", 7: "Right ring", 8: "Right pinky",
    9: "Left thumb", 10: "Right thumb",
}
# Consistent finger colours everywhere (keyboard, charts, diagrams).
FINGER_COLOURS = {
    1: "#e5534b", 2: "#f59e0b", 3: "#10b981", 4: "#4f8ff7",
    5: "#8b5cf6", 6: "#ec4899", 7: "#14b8a6", 8: "#f97316",
    9: "#9aa3b2", 10: "#9aa3b2",
}


@dataclass(frozen=True)
class Key:
    label: str          # unshifted character / display label
    finger: int
    shifted: str = ""   # shifted character if different
    width: float = 1.0  # relative key width
    home: bool = False


def _row(spec: str, fingers: list[int], shifted: str = "") -> list[Key]:
    keys = []
    for i, ch in enumerate(spec):
        keys.append(Key(ch, fingers[i],
                        shifted[i] if i < len(shifted) else ""))
    return keys


_F_LEFT = [1, 1, 2, 3, 4, 4]
_F_RIGHT = [5, 5, 6, 7, 8, 8, 8]

QWERTY_ROWS: list[list[Key]] = [
    _row("`1234567890-=", [1, 1, 2, 3, 4, 4, 5, 5, 6, 7, 8, 8, 8],
         "~!@#$%^&*()_+"),
    _row("qwertyuiop[]\\", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8, 8, 8, 8],
         "QWERTYUIOP{}|"),
    _row("asdfghjkl;'", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8, 8],
         'ASDFGHJKL:"'),
    _row("zxcvbnm,./", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8], "ZXCVBNM<>?"),
]
# Mark home-row keys (with the usual tactile bumps on f and j).
for _key in QWERTY_ROWS[2]:
    object.__setattr__(_key, "home", True)

SPACE_KEY = Key(" ", 9, width=6.0)
SPACE_KEY_R = Key(" ", 10, width=6.0)

# Probhat (fixed Bengali layout) — main letter rows, for finger guidance.
# Labels are the Bengali characters produced by each physical key.
PROBHAT_ROWS: list[list[Key]] = [
    _row("১২৩৪৫৬৭৮৯০", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8]),
    [Key(c, f) for c, f in zip("দূীূটঠডঢণতথ", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8, 8])],
    [Key(c, f, home=True) for c, f in
     zip("ৃুিা্‌কখগঘঙ", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8])],
    [Key(c, f) for c, f in zip("োে্‌রলশষসহ", [1, 2, 3, 4, 4, 5, 5, 6, 7, 8])],
]

LAYOUTS = {
    "qwerty": ("English QWERTY", QWERTY_ROWS),
    "probhat": ("Bengali Probhat (fixed)", PROBHAT_ROWS),
}


def _build_char_map(rows: list[list[Key]]) -> dict[str, Key]:
    mapping: dict[str, Key] = {}
    for row in rows:
        for key in row:
            mapping.setdefault(key.label, key)
            if key.shifted:
                mapping.setdefault(key.shifted, key)
    mapping[" "] = SPACE_KEY
    return mapping


_CHAR_MAPS = {name: _build_char_map(rows) for name, (_t, rows) in LAYOUTS.items()}


def key_for_char(char: str, layout: str = "qwerty") -> Key | None:
    return _CHAR_MAPS.get(layout, _CHAR_MAPS["qwerty"]).get(char)


def finger_for_char(char: str, layout: str = "qwerty") -> int | None:
    key = key_for_char(char, layout)
    return key.finger if key else None


def hand_for_finger(finger: int) -> str:
    return "left" if finger in (1, 2, 3, 4, 9) else "right"


def needs_shift(char: str, layout: str = "qwerty") -> bool:
    key = key_for_char(char, layout)
    return bool(key and key.shifted == char and key.label != char)


def shift_instruction(char: str, layout: str = "qwerty") -> str:
    """Plain instruction, opposite-hand Shift (TypingMaster-style)."""
    key = key_for_char(char, layout)
    if not key or not needs_shift(char, layout):
        return ""
    shift_hand = "Right" if hand_for_finger(key.finger) == "left" else "Left"
    return f"hold {shift_hand} Shift + {FINGER_NAMES[key.finger]}"
