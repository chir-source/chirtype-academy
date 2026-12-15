"""Practice/test text generation from bundled corpora (original texts)."""

from __future__ import annotations

import random
import string

from app.curriculum.loader import load_passages, load_sentences, load_words

CATEGORIES = [
    "common_words", "random_words", "sentences", "paragraphs",
    "numbers", "punctuation", "mixed",
]
CATEGORY_LABELS = {
    "common_words": "Common words", "random_words": "Random words",
    "sentences": "Sentences", "paragraphs": "Paragraphs",
    "numbers": "Numbers", "punctuation": "Punctuation", "mixed": "Mixed content",
}


def words_text(language: str, count: int, rng: random.Random) -> str:
    words = load_words(language)
    return " ".join(rng.choice(words) for _ in range(count))


def sentences_text(language: str, count: int, rng: random.Random) -> str:
    sentences = load_sentences(language)
    return " ".join(rng.choice(sentences) for _ in range(count))


def paragraph_text(language: str, rng: random.Random,
                   word_count: int = 0) -> str:
    """One passage, repeated (shuffled) until it covers word_count
    words — a 10-minute paragraph test must not run out of text."""
    passages = list(load_passages(language))
    rng.shuffle(passages)
    parts, total, i = [], 0, 0
    while total < max(word_count, 1):
        passage = passages[i % len(passages)]
        parts.append(passage)
        total += len(passage.split())
        i += 1
        if word_count <= 0:
            break
    return " ".join(parts)


def numbers_text(count: int, rng: random.Random) -> str:
    groups = []
    for _ in range(count):
        length = rng.randint(2, 6)
        groups.append("".join(rng.choice(string.digits) for _ in range(length)))
    return " ".join(groups)


def punctuation_text(language: str, count: int, rng: random.Random) -> str:
    words = load_words(language)
    marks = [",", ".", ";", ":", "!", "?", "'", '"', "-", "(", ")"]
    out = []
    for i in range(count):
        word = rng.choice(words)
        if language == "en" and rng.random() < 0.2:
            word = word.capitalize()
        if rng.random() < 0.35:
            word += rng.choice(marks)
        out.append(word)
    return " ".join(out)


def mixed_text(language: str, count: int, rng: random.Random) -> str:
    words = load_words(language)
    out = []
    for _ in range(count):
        roll = rng.random()
        if roll < 0.15:
            out.append(numbers_text(1, rng))
        elif roll < 0.3 and language == "en":
            out.append(rng.choice(words).capitalize())
        else:
            out.append(rng.choice(words))
    return " ".join(out)


def generate(category: str, language: str = "en", word_count: int = 50,
             rng: random.Random | None = None) -> str:
    rng = rng or random.Random()
    word_count = min(max(int(word_count), 1), 5000)
    if category == "sentences":
        return sentences_text(language, max(2, word_count // 12), rng)
    if category == "paragraphs":
        return paragraph_text(language, rng, word_count)
    if category == "numbers":
        return numbers_text(word_count, rng)
    if category == "punctuation":
        return punctuation_text(language, word_count, rng)
    if category == "mixed":
        return mixed_text(language, word_count, rng)
    # common_words / random_words
    return words_text(language, word_count, rng)


def key_drill(keys: list[str], length: int = 60,
              rng: random.Random | None = None) -> str:
    """Letter-group drill over a key set, e.g. 'asdf fdsa sadf ...'."""
    rng = rng or random.Random()
    keys = [k for k in keys if k and k != " "] or ["a", "s", "d", "f"]
    groups = []
    total = 0
    while total < length:
        size = rng.randint(3, 5)
        group = "".join(rng.choice(keys) for _ in range(size))
        groups.append(group)
        total += size + 1
    return " ".join(groups)


def weak_key_drill(weak_units: list[str], language: str = "en",
                   word_count: int = 40,
                   rng: random.Random | None = None) -> str:
    """Real words over-representing weak units, topped up with groups."""
    rng = rng or random.Random()
    weak = [u for u in weak_units if u and u != " "]
    if not weak:
        return words_text(language, word_count, rng)
    words = [w for w in load_words(language) if any(u in w for u in weak)]
    out: list[str] = []
    while len(out) < word_count:
        if words and rng.random() < 0.75:
            out.append(rng.choice(words))
        else:
            out.append("".join(rng.choice(weak) for _ in range(rng.randint(3, 5))))
    return " ".join(out)
