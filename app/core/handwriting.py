"""Генерация почерка — Часть 2. Здесь только интерфейс."""
from abc import ABC, abstractmethod

from app.core.toolpath import Stroke


class HandwritingEngine(ABC):
    @abstractmethod
    def render_line(self, text: str, size_mm: float) -> list[Stroke]:
        """Строка текста -> штрихи относительно начала базовой линии."""
