"""Typing session state machine (pure Python, fake-clock friendly)."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum

from app.engine.graphemes import segment
from app.engine.metrics import Metrics, compute_metrics


class UnitState(Enum):
    PENDING = "pending"
    CORRECT = "correct"
    INCORRECT = "incorrect"


@dataclass
class KeyStat:
    attempts: int = 0
    errors: int = 0
    latency_ema_ms: float = 0.0


@dataclass
class SessionResult:
    total_keystrokes: int
    correct_keystrokes: int
    error_keystrokes: int
    backspaces: int
    correct_units: int
    elapsed_s: float
    completed: bool
    metrics: Metrics
    key_stats: dict[str, KeyStat] = field(default_factory=dict)


class TypingSession:
    """Feed committed grapheme clusters; English key events and Bengali
    IME commits both arrive here as clusters."""

    def __init__(self, target_text: str, clock=time.monotonic,
                 time_limit_s: float | None = None):
        self.target: list[str] = segment(target_text)
        self._clock = clock
        self.time_limit_s = time_limit_s
        self.position = 0
        self.states: list[UnitState] = [UnitState.PENDING] * len(self.target)
        self.typed: list[str] = [""] * len(self.target)
        self.total_keystrokes = 0
        self.correct_keystrokes = 0
        self.backspaces = 0
        self.key_stats: dict[str, KeyStat] = {}
        self._started_at: float | None = None
        self._paused_at: float | None = None
        self._paused_total = 0.0
        self._last_key_at: float | None = None
        self._finished_elapsed: float | None = None

    # -- state ---------------------------------------------------------
    @property
    def started(self) -> bool:
        return self._started_at is not None

    @property
    def paused(self) -> bool:
        return self._paused_at is not None

    @property
    def finished(self) -> bool:
        return self.position >= len(self.target) or self._finished_elapsed is not None

    @property
    def current_unit(self) -> str | None:
        return self.target[self.position] if self.position < len(self.target) else None

    @property
    def remaining(self) -> int:
        return len(self.target) - self.position

    def elapsed_s(self) -> float:
        if self._finished_elapsed is not None:
            return self._finished_elapsed
        if self._started_at is None:
            return 0.0
        now = self._paused_at if self.paused else self._clock()
        return max(now - self._started_at - self._paused_total, 0.0)

    def time_left_s(self) -> float | None:
        if self.time_limit_s is None:
            return None
        return max(self.time_limit_s - self.elapsed_s(), 0.0)

    # -- input ---------------------------------------------------------
    def feed(self, cluster: str) -> bool | None:
        """Type one cluster. Returns True if correct, False if wrong,
        None if ignored (finished/paused/empty)."""
        if not cluster or self.paused or self.position >= len(self.target) \
                or self._finished_elapsed is not None:
            return None   # finished (expiry/completion/stop): input dead
        if (self.time_limit_s is not None and self.started
                and self.elapsed_s() >= self.time_limit_s):
            self.finish()          # clock already expired: ignore input
            return None
        now = self._clock()
        if self._started_at is None:
            self._started_at = now
            self._last_key_at = now
        expected = self.target[self.position]
        correct = cluster == expected
        self.typed[self.position] = cluster
        self.states[self.position] = (
            UnitState.CORRECT if correct else UnitState.INCORRECT)
        self.position += 1
        self.total_keystrokes += 1
        if correct:
            self.correct_keystrokes += 1
        stat = self.key_stats.setdefault(expected, KeyStat())
        stat.attempts += 1
        if not correct:
            stat.errors += 1
        if self._last_key_at is not None and self.total_keystrokes > 1:
            latency_ms = (now - self._last_key_at) * 1000.0
            if 0 < latency_ms < 5000:  # ignore thinking pauses
                stat.latency_ema_ms = (
                    latency_ms if stat.latency_ema_ms == 0
                    else 0.8 * stat.latency_ema_ms + 0.2 * latency_ms)
        self._last_key_at = now
        if self.position >= len(self.target):
            self._finished_elapsed = self.elapsed_s()
        return correct

    def feed_text(self, text: str) -> list[bool]:
        """Feed a committed string (e.g. an IME commit) cluster by cluster."""
        results = []
        for cluster in segment(text):
            result = self.feed(cluster)
            if result is not None:
                results.append(result)
        return results

    def backspace(self) -> bool:
        if self.paused or self.position == 0 or self._finished_elapsed is not None:
            return False
        self.position -= 1
        self.states[self.position] = UnitState.PENDING
        self.typed[self.position] = ""
        self.backspaces += 1
        return True

    # -- control -------------------------------------------------------
    def pause(self) -> None:
        if self.started and not self.paused and not self.finished:
            self._paused_at = self._clock()

    def resume(self) -> None:
        if self.paused:
            self._paused_total += self._clock() - self._paused_at
            self._paused_at = None
            self._last_key_at = self._clock()

    def finish(self) -> None:
        """End now (timed test cutoff or user stop)."""
        if self._finished_elapsed is None:
            if self.paused:
                self.resume()
            elapsed = self.elapsed_s()
            if self.time_limit_s is not None:
                # Timer ticks overshoot by up to one interval; a 60 s
                # test must never report 1m 01s or score on extra time.
                elapsed = min(elapsed, self.time_limit_s)
            self._finished_elapsed = elapsed

    def restart(self) -> None:
        self.__init__("".join(self.target), clock=self._clock,
                      time_limit_s=self.time_limit_s)

    # -- scoring -------------------------------------------------------
    @property
    def correct_units(self) -> int:
        return sum(1 for s in self.states if s is UnitState.CORRECT)

    @property
    def error_units(self) -> int:
        return sum(1 for s in self.states if s is UnitState.INCORRECT)

    def metrics(self) -> Metrics:
        return compute_metrics(
            total_keystrokes=self.total_keystrokes,
            correct_keystrokes=self.correct_keystrokes,
            correct_units=self.correct_units,
            elapsed_s=self.elapsed_s(),
        )

    def result(self, completed: bool | None = None) -> SessionResult:
        if completed is None:
            completed = self.position >= len(self.target)
        return SessionResult(
            total_keystrokes=self.total_keystrokes,
            correct_keystrokes=self.correct_keystrokes,
            error_keystrokes=self.total_keystrokes - self.correct_keystrokes,
            backspaces=self.backspaces,
            correct_units=self.correct_units,
            elapsed_s=self.elapsed_s(),
            completed=completed,
            metrics=self.metrics(),
            key_stats=dict(self.key_stats),
        )
