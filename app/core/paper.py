"""Бумага и разметка — Часть 2. Здесь только базовая модель листа."""
from dataclasses import dataclass


@dataclass
class PaperSheet:
    name: str = "A4"
    width_mm: float = 210.0
    height_mm: float = 297.0
