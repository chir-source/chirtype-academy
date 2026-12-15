"""Pure game logic: Word Falling state and scoring helpers."""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class FallingWord:
    text: str
    x: float          # 0..1 across the field
    y: float          # 0 top .. 1 bottom
    speed: float      # fraction of field height per second
    typed: int = 0    # correct prefix length


@dataclass
class FallingGame:
    words_pool: list[str]
    rng: random.Random = field(default_factory=random.Random)
    lives: int = 3
    score: int = 0
    completed_words: int = 0
    missed_words: int = 0
    correct_keystrokes: int = 0
    total_keystrokes: int = 0
    active: list[FallingWord] = field(default_factory=list)
    _spawn_timer: float = 0.0
    elapsed: float = 0.0

    @property
    def game_over(self) -> bool:
        return self.lives <= 0

    @property
    def accuracy(self) -> float:
        if not self.total_keystrokes:
            return 100.0
        return 100.0 * self.correct_keystrokes / self.total_keystrokes

    def _spawn_interval(self) -> float:
        return max(2.6 - self.elapsed / 45.0, 1.1)

    def _fall_speed(self) -> float:
        return min(0.045 + self.elapsed / 900.0, 0.14)

    def update(self, dt: float) -> None:
        if self.game_over:
            return
        dt = min(max(dt, 0.0), 0.25)   # tab-switch/hiccup cannot teleport words
        self.elapsed += dt
        self._spawn_timer -= dt
        if self._spawn_timer <= 0 and self.words_pool:
            self._spawn_timer = self._spawn_interval()
            self.active.append(FallingWord(
                text=self.rng.choice(self.words_pool),
                x=self.rng.uniform(0.03, 0.82), y=0.0,
                speed=self._fall_speed() * self.rng.uniform(0.85, 1.2)))
        survivors = []
        for word in self.active:
            word.y += word.speed * dt
            if word.y >= 1.0:
                self.missed_words += 1
                self.lives -= 1
            else:
                survivors.append(word)
        self.active = survivors

    def target(self) -> FallingWord | None:
        """The lowest word (most urgent) is the typing target."""
        return max(self.active, key=lambda w: w.y) if self.active else None

    def type_char(self, char: str) -> bool | None:
        """Returns True/False for correct/wrong, None if no target."""
        word = self.target()
        if word is None or self.game_over:
            return None
        self.total_keystrokes += 1
        # Compare grapheme clusters so Bengali conjuncts type as one unit.
        from app.engine.graphemes import segment
        clusters = segment(word.text)
        typed_clusters = len(segment(word.text[:word.typed])) if word.typed else 0
        expected = clusters[typed_clusters] if typed_clusters < len(clusters) else ""
        if char == expected:
            self.correct_keystrokes += 1
            word.typed += len(char)   # cluster may be several code points
            if word.typed >= len(word.text):
                self.active.remove(word)
                self.completed_words += 1
                self.score += 10 + len(word.text)
            return True
        return False
