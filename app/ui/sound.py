"""Key sounds without extra Qt modules.

Bundled WAV tones are played with QSoundEffect when QtMultimedia is
available, otherwise via paplay/aplay on Linux or winsound on
Windows, and silently skipped if none exists. Sound is off by default.
The Windows build deliberately excludes QtMultimedia (smaller, fewer
codecs) and uses winsound.
"""

from __future__ import annotations

import logging
import shutil
import sys
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)
SOUNDS_DIR = Path(__file__).resolve().parent.parent / "assets" / "sounds"


class SoundPlayer:
    def __init__(self):
        self.enabled = False
        self._effects = {}
        self._player_cmd = shutil.which("paplay") or shutil.which("aplay")
        try:
            from PySide6.QtMultimedia import QSoundEffect
            from PySide6.QtCore import QUrl
            for name in ("click", "error", "finish"):
                path = SOUNDS_DIR / f"{name}.wav"
                if path.exists():
                    effect = QSoundEffect()
                    effect.setSource(QUrl.fromLocalFile(str(path)))
                    effect.setVolume(0.5)
                    self._effects[name] = effect
        except Exception:  # QtMultimedia not vendored/available
            self._effects = {}

    _NAMES = ("click", "error", "finish")

    def play(self, name: str) -> None:
        if not self.enabled or name not in self._NAMES:
            return
        effect = self._effects.get(name)
        if effect is not None:
            effect.play()
            return
        path = SOUNDS_DIR / f"{name}.wav"
        if sys.platform == "win32" and path.exists():
            try:
                import winsound
                winsound.PlaySound(
                    str(path),
                    winsound.SND_FILENAME | winsound.SND_ASYNC)
            except Exception:
                log.debug("Sound playback failed", exc_info=True)
            return
        if self._player_cmd and path.exists():
            # Never flood the system with a process per keystroke:
            # skip while a previous tone is still playing.
            proc = getattr(self, "_proc", None)
            if proc is not None and proc.poll() is None:
                return
            try:
                self._proc = subprocess.Popen(
                    [self._player_cmd, str(path)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                log.debug("Sound playback failed", exc_info=True)
