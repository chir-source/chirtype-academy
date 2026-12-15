"""About page: version, licence, scoring definitions, privacy."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from app import APP_FULL_NAME, APP_NAME, __version__

_TEXT = f"""
<h2>{APP_FULL_NAME} {__version__}</h2>
<p>A free, fully offline English &amp; Bengali typing tutor for
Windows and Linux (formerly Linux Typing Academy) — structured lessons,
real-time practice, speed tests, adaptive accuracy training and
statistics for English and Bengali typing. Includes a day-by-day
30–60 day schedule and six colour themes (Settings).</p>

<h3>How speed and accuracy are calculated</h3>
<ul>
<li><b>One word = 5 characters</b>, including spaces — the international
typing-test convention, so scores compare fairly with other tutors.</li>
<li><b>Net WPM</b> (the headline speed) = correct characters ÷ 5 ÷ minutes.</li>
<li><b>Gross WPM</b> = all characters typed ÷ 5 ÷ minutes.</li>
<li><b>Accuracy</b> = correct keystrokes ÷ all character keystrokes.
Backspace is counted separately; correcting a mistake fixes the text
but does not erase the error from accuracy.</li>
<li>Timing starts on your first keystroke, and paused time is excluded.</li>
<li>Bengali text is measured in whole characters (grapheme clusters):
a conjunct such as ক্ত counts as one character, as it should.</li>
</ul>

<h3>Privacy</h3>
<p>{APP_NAME} works completely offline. There is no account, no cloud
service, no advertising and no telemetry. Profiles, progress and
settings are stored in a local database on this computer, and the text
you type is not stored — only aggregate statistics.</p>

<h3>Licence</h3>
<p>Copyright © 2026 Sathi Patra. Released under the MIT Licence.
Built with Python and PySide6/Qt, which are used under the
LGPL-3.0 licence; the bundled Qt libraries can be replaced with
your own build. All lessons and text in this app are original.</p>
"""


class AboutPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        title = QLabel("About")
        title.setObjectName("pageTitle")
        body = QLabel(_TEXT)
        body.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(body)
        layout.addStretch(1)
