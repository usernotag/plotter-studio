"""Геометрия: прямоугольники и координатные преобразования.

Единицы — миллиметры. Ось X вправо, ось Y вниз (как на листе и на столе
плоттера). Точка — кортеж (x, y).
"""
from __future__ import annotations

from dataclasses import dataclass

Point = tuple[float, float]
StrokePoints = list[Point]


@dataclass(frozen=True)
class Rect:
    """Прямоугольник в миллиметрах."""

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    @property
    def left(self) -> float:
        return self.x

    @property
    def top(self) -> float:
        return self.y

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def is_empty(self, eps: float = 1e-9) -> bool:
        return self.width <= eps or self.height <= eps

    def moved(self, dx: float, dy: float) -> "Rect":
        return Rect(self.x + dx, self.y + dy, self.width, self.height)

    def clamped(self, min_width: float, min_height: float) -> "Rect":
        return Rect(self.x, self.y, max(self.width, min_width), max(self.height, min_height))


def rotate_point(point: Point, degrees: float) -> Point:
    """Поворот вокруг начала координат против часовой стрелки (в экранных осях)."""
    import math

    angle = math.radians(degrees)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    x, y = point
    return (x * cos_a - y * sin_a, x * sin_a + y * cos_a)
