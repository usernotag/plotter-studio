"""Превращает траекторию и ручные действия в список команд по конфигу."""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.config.plotter_config import PlotterConfig
from app.core.toolpath import Point, Toolpath


@dataclass(frozen=True)
class Command:
    line: str  # текст, уходящий в порт
    comment: str = ""
    duration_s: float = 0.0  # оценка времени выполнения (для симуляции)
    position: Point | None = None  # новая позиция в мм листа
    pen_down: bool | None = None  # новое состояние пера


class CommandBuilder:
    def __init__(self, config: PlotterConfig):
        self.config = config

    def init(self) -> list[Command]:
        return [Command(line, "инициализация") for line in self.config.commands.init]

    def home(self) -> list[Command]:
        # Сначала поднимаем перо, чтобы не прочертить лист
        result = [self.pen_up()]
        result += [Command(line, "поиск нуля", 1.0) for line in self.config.commands.home]
        last = result[-1]
        result[-1] = Command(last.line, last.comment, last.duration_s, (0.0, 0.0))
        return result

    def set_origin(self) -> Command:
        return Command(self.config.commands.set_origin, "текущая точка = ноль", position=(0.0, 0.0))

    def finish(self) -> list[Command]:
        return [Command(line, "завершение") for line in self.config.commands.finish]

    def pen_up(self) -> Command:
        pen = self.config.pen
        line = self.config.commands.pen_up.format(value=_number(pen.up_value))
        return Command(line, "перо вверх", pen_down=False)

    def pen_down(self) -> Command:
        pen = self.config.pen
        line = self.config.commands.pen_down.format(value=_number(pen.down_value))
        return Command(line, "перо вниз", pen_down=True)

    def pen_delay(self) -> Command:
        ms = self.config.pen.delay_ms
        line = self.config.commands.dwell.format(ms=ms, seconds=ms / 1000)
        return Command(line, "ожидание пера", ms / 1000)

    def move(self, start: Point, end: Point, draw: bool) -> Command:
        self.check_bounds(end)
        m = self.config.motion
        x, y = end
        if m.swap_xy:
            x, y = y, x
        x *= m.units_per_mm_x * (-1 if m.invert_x else 1)
        y *= m.units_per_mm_y * (-1 if m.invert_y else 1)
        feed_mm = m.draw_feed if draw else m.travel_feed
        template = self.config.commands.draw if draw else self.config.commands.travel
        # TODO [PLOTTER_CONFIG]: сюда нужно подставить точные данные после проверки плоттера
        # (скорость переводится в единицы прошивки по масштабу оси X)
        line = template.format(x=x, y=y, feed=feed_mm * m.units_per_mm_x)
        duration = math.dist(start, end) / feed_mm * 60
        return Command(line, "письмо" if draw else "холостой ход", duration, end)

    def check_bounds(self, point: Point) -> None:
        m = self.config.motion
        x, y = point
        if not (0 <= x <= m.work_width_mm and 0 <= y <= m.work_height_mm):
            raise ValueError(
                f"Точка ({x:.1f}; {y:.1f}) мм вне рабочей области "
                f"{m.work_width_mm:g}×{m.work_height_mm:g} мм"
            )

    def job(self, path: Toolpath, start: Point = (0.0, 0.0)) -> list[Command]:
        """Полное задание. Границы проверяются целиком до отправки первой команды."""
        for point in path.points():
            self.check_bounds(point)

        result = self.init() + [self.pen_up(), self.pen_delay()]
        current = start
        for stroke in path.strokes:
            if len(stroke) < 2:
                continue
            result.append(self.move(current, stroke[0], draw=False))
            result += [self.pen_down(), self.pen_delay()]
            current = stroke[0]
            for point in stroke[1:]:
                result.append(self.move(current, point, draw=True))
                current = point
            result += [self.pen_up(), self.pen_delay()]
        result.append(self.move(current, (0.0, 0.0), draw=False))
        return result + self.finish()


def _number(value: float):
    return int(value) if float(value).is_integer() else value
