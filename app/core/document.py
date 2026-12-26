"""Модель документа (заготовка). Хранение и открытие файлов — следующие части."""
from dataclasses import dataclass


@dataclass
class Document:
    title: str = "Без названия"
    text: str = ""
