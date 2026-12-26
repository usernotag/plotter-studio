"""Проект: текущий документ + бумага + выбранный почерк.

Хранится локально в user_data/project.json и связывает разделы приложения.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from app.core.paper import PaperSettings
from app.paths import user_data_dir


@dataclass
class ProjectData:
    title: str = "Без названия"
    text: str = ""
    paper: PaperSettings = field(default_factory=PaperSettings)
    profile_id: str = "default"
    seed: int = 1

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "text": self.text,
            "paper": self.paper.to_dict(),
            "profile_id": self.profile_id,
            "seed": self.seed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectData":
        if not isinstance(data, dict):
            return cls()
        return cls(
            title=str(data.get("title", "Без названия")),
            text=str(data.get("text", "")),
            paper=PaperSettings.from_dict(data.get("paper") or {}),
            profile_id=str(data.get("profile_id", "default")),
            seed=int(data.get("seed", 1)),
        )


class ProjectModel:
    """Данные проекта с уведомлениями об изменениях."""

    def __init__(self, data: ProjectData | None = None, path: Path | None = None):
        self.data = data or ProjectData()
        self.path = path or (user_data_dir() / "project.json")
        self._listeners: list = []

    # --- подписки ---------------------------------------------------------
    def subscribe(self, callback) -> None:
        self._listeners.append(callback)

    def _changed(self) -> None:
        for callback in list(self._listeners):
            callback()

    # --- файл -------------------------------------------------------------
    def load(self) -> str | None:
        if not self.path.exists():
            self.save()
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
            self.data = ProjectData.from_dict(data)
            return None
        except (OSError, ValueError, TypeError) as exc:
            return f"Не удалось загрузить {self.path.name}: {exc}. Используются значения по умолчанию."

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data.to_dict(), ensure_ascii=False, indent=1),
                             encoding="utf-8")

    # --- изменения --------------------------------------------------------
    def set_text(self, text: str) -> None:
        self.data.text = text
        self.save()
        self._changed()

    def set_title(self, title: str) -> None:
        self.data.title = title
        self.save()
        self._changed()

    def set_paper(self, paper: PaperSettings) -> None:
        self.data.paper = paper
        self.save()
        self._changed()

    def set_profile_id(self, profile_id: str) -> None:
        self.data.profile_id = profile_id
        self.save()
        self._changed()

    def set_seed(self, seed: int) -> None:
        self.data.seed = int(seed)
        self.save()
        self._changed()

    def reseed(self, seed: int | None = None) -> int:
        import random

        self.data.seed = random.randrange(1, 1_000_000) if seed is None else int(seed)
        self.save()
        self._changed()
        return self.data.seed
