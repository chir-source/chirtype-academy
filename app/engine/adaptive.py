"""Adaptive analysis: weak keys/fingers from stored statistics.

Explainable and local: weakness = error rate weighted by evidence,
plus a latency penalty, decayed by how long ago the key was last seen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime

from app.engine.layouts import FINGER_NAMES, finger_for_char


@dataclass
class WeakUnit:
    unit: str
    attempts: int
    errors: int
    error_rate: float
    latency_ema_ms: float
    score: float
    finger: int | None


@dataclass
class WeakFinger:
    finger: int
    name: str
    attempts: int
    errors: int
    error_rate: float
    score: float


def _decay(last_seen_at: str | None, today: date) -> float:
    if not last_seen_at:
        return 1.0
    try:
        seen = datetime.fromisoformat(last_seen_at).date()
    except ValueError:
        return 1.0
    days = max((today - seen).days, 0)
    return math.exp(-days / 30.0)  # half-life ~21 days


def weak_units(rows, layout: str = "qwerty", today: date | None = None,
               limit: int = 10, min_attempts: int = 5) -> list[WeakUnit]:
    """rows: mappings with unit/attempts/errors/latency_ema_ms/last_seen_at."""
    today = today or date.today()
    result = []
    for row in rows:
        attempts = int(row["attempts"])
        if attempts < min_attempts:
            continue
        errors = int(row["errors"])
        error_rate = min(max(errors, 0), attempts) / attempts if attempts else 0.0
        latency = float(row["latency_ema_ms"] or 0)
        # Evidence weight: 5 attempts counts half, 50+ counts fully.
        evidence = min(attempts / 50.0, 1.0) * 0.5 + 0.5
        latency_penalty = min(max(latency - 250.0, 0.0) / 1000.0, 0.3)
        score = (error_rate + latency_penalty) * evidence * _decay(
            row["last_seen_at"], today)
        if score <= 0:
            continue
        result.append(WeakUnit(
            unit=row["unit"], attempts=attempts, errors=errors,
            error_rate=error_rate, latency_ema_ms=latency, score=score,
            finger=finger_for_char(row["unit"], layout),
        ))
    result.sort(key=lambda w: w.score, reverse=True)
    return result[:limit]


def weak_fingers(rows, limit: int = 5, min_attempts: int = 10) -> list[WeakFinger]:
    result = []
    for row in rows:
        attempts = int(row["attempts"])
        if attempts < min_attempts:
            continue
        errors = int(row["errors"])
        error_rate = min(max(errors, 0), attempts) / attempts if attempts else 0.0
        if error_rate <= 0:
            continue
        result.append(WeakFinger(
            finger=int(row["finger"]),
            name=FINGER_NAMES.get(int(row["finger"]), "?"),
            attempts=attempts, errors=errors, error_rate=error_rate,
            score=error_rate * min(attempts / 100.0, 1.0),
        ))
    result.sort(key=lambda w: w.score, reverse=True)
    return result[:limit]


def mastery_met(accuracy: float, net_wpm: float, level: int) -> bool:
    """Lesson mastery gate: accuracy first, level-appropriate speed."""
    required_wpm = {1: 10, 2: 15, 3: 22, 4: 30, 5: 40}.get(level, 15)
    return accuracy >= 95.0 and net_wpm >= required_wpm
