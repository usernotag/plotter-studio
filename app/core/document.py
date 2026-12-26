"""Модель документа. Хранение — локальное, в user_data.

Формат файла документа — JSON: {"title": ..., "text": ...}.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class Document:
    title: str = "Без названия"
    text: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        if not isinstance(data, dict):
            return cls()
        return cls(title=str(data.get("title", "Без названия")),
                   text=str(data.get("text", "")))

    def stats(self) -> tuple[int, int]:
        """Возвращает (символов, слов)."""
        return len(self.text), len(self.text.split())
