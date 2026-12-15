import pytest

from app.engine.graphemes import segment
from app.engine.metrics import compute_metrics
from app.engine.session import TypingSession, UnitState


# -- graphemes ---------------------------------------------------------

@pytest.mark.parametrize("text,expected", [
    ("hello", ["h", "e", "l", "l", "o"]),
    ("কা", ["কা"]),                      # consonant + vowel sign
    ("কি", ["কি"]),
    ("ক্ত", ["ক্ত"]),                    # conjunct: 3 code points, 1 unit
    ("ক্ষ", ["ক্ষ"]),
    ("জ্ঞান", ["জ্ঞা", "ন"]),
    ("বাংলা", ["বাং", "লা"]),
    ("আমি", ["আ", "মি"]),
    ("স্কুল", ["স্কু", "ল"]),
    ("a ক b", ["a", " ", "ক", " ", "b"]),
    ("", []),
])
def test_segment(text, expected):
    assert segment(text) == expected


def test_segment_matches_qt_boundaries():
    """Cross-check against Qt QTextBoundaryFinder (grapheme mode)."""
    from PySide6.QtCore import QTextBoundaryFinder
    samples = ["hello world", "বাংলা ভাষা", "ক্ত ক্ষ জ্ঞ", "আমি স্কুলে যাই।",
               "কা কি কী কু কূ কৃ কে কৈ কো কৌ", "mixed বাংলা text 123"]
    for sample in samples:
        finder = QTextBoundaryFinder(
            QTextBoundaryFinder.BoundaryType.Grapheme, sample)
        boundaries = [0]
        while True:
            pos = finder.toNextBoundary()
            if pos < 0:
                break
            boundaries.append(pos)
        qt_clusters = [sample[a:b] for a, b in zip(boundaries, boundaries[1:])
                       if sample[a:b]]
        assert segment(sample) == qt_clusters, sample


# -- metrics golden values ----------------------------------------------

def test_metrics_golden():
    # 250 keystrokes, 240 correct, in 60s -> gross 50, net 48, acc 96%
    m = compute_metrics(total_keystrokes=250, correct_keystrokes=240,
                        correct_units=240, elapsed_s=60)
    assert m.gross_wpm == pytest.approx(50.0)
    assert m.net_wpm == pytest.approx(48.0)
    assert m.accuracy == pytest.approx(96.0)
    assert m.cpm == pytest.approx(240.0)
    assert m.error_percent == pytest.approx(4.0)


def test_metrics_half_minute():
    m = compute_metrics(total_keystrokes=100, correct_keystrokes=90,
                        correct_units=90, elapsed_s=30)
    assert m.net_wpm == pytest.approx(36.0)   # (90/5) / 0.5
    assert m.accuracy == pytest.approx(90.0)


def test_metrics_zero_time_and_empty():
    m = compute_metrics(total_keystrokes=0, correct_keystrokes=0,
                        correct_units=0, elapsed_s=0)
    assert m.net_wpm == 0 and m.accuracy == 100.0


# -- session -------------------------------------------------------------

class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def test_session_timing_starts_on_first_keystroke():
    clock = FakeClock()
    s = TypingSession("abcde", clock=clock)
    clock.advance(30)          # thinking time before starting
    assert s.elapsed_s() == 0
    s.feed("a")
    clock.advance(60)
    for ch in "bcde":
        s.feed(ch)
    result = s.result()
    assert result.completed
    assert result.elapsed_s == pytest.approx(60)
    assert result.metrics.net_wpm == pytest.approx(1.0)  # 5 units/5/1min


def test_session_pause_excludes_time():
    clock = FakeClock()
    s = TypingSession("abcd", clock=clock)
    s.feed("a")
    clock.advance(10)
    s.pause()
    clock.advance(100)         # paused: must not count
    assert s.feed("b") is None  # ignored while paused
    s.resume()
    clock.advance(10)
    for ch in "bcd":
        s.feed(ch)
    assert s.result().elapsed_s == pytest.approx(20)


def test_session_errors_and_backspace_accuracy():
    clock = FakeClock()
    s = TypingSession("abc", clock=clock)
    assert s.feed("a") is True
    assert s.feed("x") is False       # wrong, expected b
    assert s.states[1] is UnitState.INCORRECT
    assert s.backspace() is True
    assert s.feed("b") is True        # corrected
    clock.advance(60)
    s.feed("c")
    result = s.result()
    assert result.total_keystrokes == 4
    assert result.correct_keystrokes == 3
    assert result.backspaces == 1
    # Accuracy remembers the error even though text is now correct.
    assert result.metrics.accuracy == pytest.approx(75.0)
    assert result.correct_units == 3


def test_session_bengali_clusters():
    clock = FakeClock()
    s = TypingSession("বাংলা", clock=clock)   # clusters: বাং লা
    assert s.target == ["বাং", "লা"]
    assert s.feed_text("বাংলা") == [True, True]
    assert s.finished


def test_session_time_limit_and_finish():
    clock = FakeClock()
    s = TypingSession("abcdefghij", clock=clock, time_limit_s=60)
    s.feed("a")
    clock.advance(30)
    assert s.time_left_s() == pytest.approx(30)
    s.finish()
    assert s.finished
    assert s.result(completed=True).elapsed_s == pytest.approx(30)


def test_session_key_stats():
    s = TypingSession("aaab", clock=FakeClock())
    s.feed("a"); s.feed("x"); s.feed("a"); s.feed("b")
    assert s.key_stats["a"].attempts == 3
    assert s.key_stats["a"].errors == 1
    assert s.key_stats["b"].errors == 0


def test_session_restart():
    s = TypingSession("abc", clock=FakeClock())
    s.feed("a")
    s.restart()
    assert s.position == 0 and s.total_keystrokes == 0
    assert not s.started
