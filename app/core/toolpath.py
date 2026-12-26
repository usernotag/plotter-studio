"""Траектория пера — общий формат между генератором почерка и плоттером.

Единицы: миллиметры. Начало координат — левый верхний угол листа, Y вниз.
Штрих (Stroke) — ломаная, которая рисуется без отрыва пера.
"""
from __future__ import annotations

from dataclasses import dataclass, field

Point = tuple[float, float]
Stroke = list[Point]


@dataclass
class Toolpath:
    name: str
    strokes: list[Stroke] = field(default_factory=list)

    def points(self):
        for stroke in self.strokes:
            yield from stroke
