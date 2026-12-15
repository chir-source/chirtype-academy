import unicodedata

from app.curriculum.loader import load_lessons, load_passages, load_words


def test_english_curriculum_shape():
    lessons = load_lessons("en")
    assert len(lessons) == 40
    assert {l.level for l in lessons} == {1, 2, 3, 4, 5}
    for level in range(1, 6):
        assert sum(1 for l in lessons if l.level == level) == 8
    assert len({l.id for l in lessons}) == len(lessons)


def test_bengali_curriculum_shape():
    lessons = load_lessons("bn")
    assert len(lessons) == 24
    assert {l.level for l in lessons} == {1, 2, 3, 4}
    assert len({l.id for l in lessons}) == len(lessons)


def test_early_english_exercises_use_only_taught_keys():
    """Levels 1-2 drill/word exercises must not require untaught keys."""
    for lesson in load_lessons("en"):
        if lesson.level > 2:
            continue
        allowed = set(lesson.allowed_keys)
        allowed |= {c.upper() for c in allowed if c.isalpha()}
        for exercise in lesson.exercises:
            used = set(exercise)
            assert used <= allowed, (
                f"{lesson.id}: uses untaught {used - allowed} in {exercise!r}")


def test_bengali_content_is_bengali_and_nfc():
    for lesson in load_lessons("bn"):
        for exercise in lesson.exercises:
            assert exercise == unicodedata.normalize("NFC", exercise)
            assert any("\u0980" <= ch <= "\u09ff" for ch in exercise)
    assert len(load_words("bn")) > 100
    assert len(load_words("en")) > 500
    assert load_passages("en") and load_passages("bn")
