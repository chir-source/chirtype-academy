"""Shared page context provided by the main window."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from app.data.db import Database
from app.data.repositories import SettingsRepository, record_session
from app.ui.sound import SoundPlayer
from app.ui.theme import Palette


@dataclass
class PageContext:
    db: Database
    sound: SoundPlayer
    profile_id: Callable[[], int]
    settings: SettingsRepository
    palette: Callable[[], Palette]

    def setting(self, key: str):
        return self.settings.get(self.profile_id(), key)

    def layout_for(self, language: str) -> str:
        if language == "bn":
            layout = str(self.setting("layout_bn") or "probhat")
            # Phonetic (OpenBangla) has no fixed key map; Probhat rows
            # are shown as best-effort guidance, labelled in Settings.
            return "probhat" if layout == "phonetic" else layout
        return str(self.setting("layout_en") or "qwerty")

    def record(self, *, kind, language, category, result,
               profile_id: int | None = None, **kwargs) -> int:
        # profile_id captured at session start wins over whoever is
        # active when the session ends.
        return record_session(
            self.db, profile_id if profile_id is not None else self.profile_id(),
            kind=kind, language=language,
            category=category, result=result,
            layout=self.layout_for(language), **kwargs)
