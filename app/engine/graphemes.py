"""Grapheme-cluster segmentation (the typing unit).

English: one cluster == one character. Bengali: vowel signs attach to
their consonant and virama conjuncts stay together, so ক্ত (3 code
points) and কা (2 code points) are each a single typing unit.
Cross-checked against Qt's QTextBoundaryFinder in the test suite.
"""

from __future__ import annotations

import unicodedata

_VIRAMAS = {"\u09cd", "\u094d", "\u0bcd", "\u0ccd", "\u0d4d"}  # bn, hi, ta, kn, ml
_ZWJ = "\u200d"
_ZWNJ = "\u200c"


def _joins_previous(ch: str, prev: str) -> bool:
    if prev == _ZWJ:
        return True                      # ZWJ glues the next character
    if ch in (_ZWJ, _ZWNJ):
        return True
    if prev in _VIRAMAS:
        return True                      # conjunct: consonant after virama
    category = unicodedata.category(ch)
    if category in ("Mn", "Mc", "Me"):   # combining / spacing marks
        return True
    if unicodedata.combining(ch):
        return True
    if "\ufe00" <= ch <= "\ufe0f":       # variation selectors
        return True
    if "\U0001f3fb" <= ch <= "\U0001f3ff":  # emoji skin tones
        return True
    return False


def _is_regional_indicator(ch: str) -> bool:
    return "\U0001f1e6" <= ch <= "\U0001f1ff"


def segment(text: str) -> list[str]:
    """Split text into grapheme clusters."""
    text = unicodedata.normalize("NFC", text)
    clusters: list[str] = []
    for ch in text:
        if clusters and ch == "\n" and clusters[-1].endswith("\r"):
            clusters[-1] += ch                      # CRLF is one cluster
        elif (clusters and _is_regional_indicator(ch)
              and len(clusters[-1]) == 1
              and _is_regional_indicator(clusters[-1])):
            clusters[-1] += ch                      # flag = RI pair
        elif clusters and _joins_previous(ch, clusters[-1][-1]):
            clusters[-1] += ch
        else:
            clusters.append(ch)
    return clusters


def cluster_count(text: str) -> int:
    return len(segment(text))
