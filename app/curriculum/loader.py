"""Load and validate curriculum JSON content."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

CONTENT_DIR = Path(__file__).parent / "content"


@dataclass(frozen=True)
class Lesson:
    id: str
    language: str
    level: int
    title: str
    objectives: tuple[str, ...]
    instructions: str
    new_keys: tuple[str, ...]
    allowed_keys: tuple[str, ...]
    exercises: tuple[str, ...]


LANGUAGES = ("en", "bn")


def _check_language(language: str) -> str:
    if language not in LANGUAGES:
        raise ValueError(f"Unsupported language: {language!r}")
    return language


def _load_json(name: str):
    return json.loads((CONTENT_DIR / name).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def load_lessons(language: str) -> tuple[Lesson, ...]:
    raw = _load_json(f"{_check_language(language)}_lessons.json")
    lessons = []
    for item in raw:
        lesson = Lesson(
            id=item["id"], language=item["language"], level=int(item["level"]),
            title=item["title"], objectives=tuple(item["objectives"]),
            instructions=item["instructions"],
            new_keys=tuple(item["new_keys"]),
            allowed_keys=tuple(item["allowed_keys"]),
            exercises=tuple(item["exercises"]),
        )
        validate_lesson(lesson)
        lessons.append(lesson)
    return tuple(lessons)


def validate_lesson(lesson: Lesson) -> None:
    if not lesson.id or not lesson.title:
        raise ValueError(f"Lesson missing id/title: {lesson!r}")
    if lesson.language not in ("en", "bn"):
        raise ValueError(f"{lesson.id}: bad language {lesson.language}")
    if not (1 <= lesson.level <= 5):
        raise ValueError(f"{lesson.id}: bad level {lesson.level}")
    if not lesson.objectives or not lesson.instructions:
        raise ValueError(f"{lesson.id}: objectives/instructions required")
    if not lesson.exercises or any(not e.strip() for e in lesson.exercises):
        raise ValueError(f"{lesson.id}: at least one non-empty exercise required")


@lru_cache(maxsize=None)
def load_words(language: str) -> tuple[str, ...]:
    return tuple(_load_json(f"{_check_language(language)}_words.json"))


@lru_cache(maxsize=None)
def load_sentences(language: str) -> tuple[str, ...]:
    return tuple(_load_json(f"{_check_language(language)}_sentences.json"))


@lru_cache(maxsize=None)
def load_passages(language: str) -> tuple[str, ...]:
    return tuple(_load_json(f"{_check_language(language)}_passages.json"))
