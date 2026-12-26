"""Тестовая фигура для проверки каркаса и (позже) калибровки станка."""
import math

from app.core.toolpath import Toolpath


def build_test_figure() -> Toolpath:
    square = [(10, 10), (60, 10), (60, 60), (10, 60), (10, 10)]
    diagonal_a = [(10, 10), (60, 60)]
    diagonal_b = [(60, 10), (10, 60)]
    circle = [
        (95 + 25 * math.cos(2 * math.pi * i / 36), 35 + 25 * math.sin(2 * math.pi * i / 36))
        for i in range(37)
    ]
    # Асимметричная «F» — по ней видно зеркальность и перепутанные оси
    letter_f = [(15, 100), (15, 70), (35, 70)]
    letter_f_bar = [(15, 84), (29, 84)]
    return Toolpath("Тестовая фигура", [square, diagonal_a, diagonal_b, circle, letter_f, letter_f_bar])
