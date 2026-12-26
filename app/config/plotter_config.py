"""Все параметры станка в одном месте.

ВАЖНО: значения ниже — ПРЕДПОЛОЖЕНИЯ (в стиле G-code / GRBL), а не данные
вашего плоттера. Они годятся только для симуляции.

Значения по умолчанию задаются здесь, а рабочая копия сохраняется в
user_data/plotter.json — её можно править без изменения кода.
Значения из JSON имеют приоритет над значениями из этого файла.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from app.paths import config_path


@dataclass
class SerialSettings:
    # TODO [PLOTTER_CONFIG]: сюда нужно подставить точные данные после проверки плоттера
    port: str = "COM3"
    baudrate: int = 115200
    timeout_s: float = 5.0
    line_ending: str = "\n"
    ok_response: str = "ok"  # ответ прошивки «команда принята»


@dataclass
class CommandSet:
    """Шаблоны команд. {x} {y} {feed} {value} {ms} подставляются автоматически."""

    # TODO [PLOTTER_CONFIG]: сюда нужно подставить точные данные после проверки плоттера
    init: list[str] = field(default_factory=lambda: ["G21", "G90"])  # мм, абсолютные координаты
    home: list[str] = field(default_factory=lambda: ["$H"])  # нужны концевики!
    set_origin: str = "G92 X0 Y0"
    travel: str = "G0 X{x:.2f} Y{y:.2f} F{feed:.0f}"  # холостой ход
    draw: str = "G1 X{x:.2f} Y{y:.2f} F{feed:.0f}"  # письмо
    pen_up: str = "M3 S{value}"  # для оси Z, например: "G0 Z{value}"
    pen_down: str = "M3 S{value}"
    dwell: str = "G4 P{seconds:.2f}"  # пауза; единицы P зависят от прошивки
    finish: list[str] = field(default_factory=list)  # перо уже поднято


@dataclass
class PenSettings:
    # TODO [PLOTTER_CONFIG]: сюда нужно подставить точные данные после проверки плоттера
    mode: str = "servo"  # "servo" или "z_axis" (пока информационное поле)
    up_value: float = 90
    down_value: float = 30
    delay_ms: int = 150  # пауза, пока перо поднимается / опускается


@dataclass
class MotionSettings:
    # TODO [PLOTTER_CONFIG]: сюда нужно подставить точные данные после проверки плоттера
    work_width_mm: float = 210.0
    work_height_mm: float = 297.0
    travel_feed: float = 3000.0  # мм/мин
    draw_feed: float = 1500.0  # мм/мин
    # Единиц прошивки в 1 мм. Для GRBL = 1 (шаги/мм настраиваются в самой
    # прошивке, $100/$101). Если станок принимает шаги — укажите шаги/мм.
    units_per_mm_x: float = 1.0
    units_per_mm_y: float = 1.0
    invert_x: bool = False
    invert_y: bool = False
    swap_xy: bool = False


@dataclass
class PlotterConfig:
    verified: bool = False  # True — только после проверки на реальном станке
    serial: SerialSettings = field(default_factory=SerialSettings)
    commands: CommandSet = field(default_factory=CommandSet)
    pen: PenSettings = field(default_factory=PenSettings)
    motion: MotionSettings = field(default_factory=MotionSettings)


def _merge(target, data: dict, prefix: str = "") -> None:
    """Переносит значения из JSON в dataclass с проверкой типов."""
    if not isinstance(data, dict):
        raise ValueError(f"'{prefix or 'config'}' должен быть объектом")
    known = {f.name for f in fields(target)}
    for key, value in data.items():
        name = f"{prefix}{key}"
        if key not in known:
            raise ValueError(f"неизвестный параметр '{name}'")
        current = getattr(target, key)
        if hasattr(current, "__dataclass_fields__"):
            _merge(current, value, f"{name}.")
            continue
        if isinstance(current, bool):
            valid = isinstance(value, bool)
        elif isinstance(current, (int, float)):
            valid = (isinstance(value, (int, float)) and not isinstance(value, bool)
                     and math.isfinite(value))
        elif isinstance(current, list):
            valid = isinstance(value, list) and all(isinstance(v, str) for v in value)
        else:
            valid = isinstance(value, str)
        if not valid:
            raise ValueError(f"неверный тип параметра '{name}'")
        setattr(target, key, value)


def validate(config: PlotterConfig) -> None:
    m = config.motion
    for name in ("work_width_mm", "work_height_mm", "travel_feed", "draw_feed",
                 "units_per_mm_x", "units_per_mm_y"):
        if getattr(m, name) <= 0:
            raise ValueError(f"motion.{name} должен быть больше нуля")
    if config.pen.delay_ms < 0:
        raise ValueError("pen.delay_ms не может быть отрицательным")
    # Проверяем, что все шаблоны команд форматируются
    sample = dict(x=0.0, y=0.0, feed=1.0, value=0, ms=0, seconds=0.0)
    c = config.commands
    for template in [c.set_origin, c.travel, c.draw, c.pen_up, c.pen_down, c.dwell]:
        try:
            template.format(**sample)
        except (KeyError, IndexError, ValueError) as exc:
            raise ValueError(f"ошибка в шаблоне команды '{template}': {exc}") from exc


def save_config(config: PlotterConfig, path: Path | None = None) -> None:
    path = path or config_path()
    path.write_text(json.dumps(asdict(config), ensure_ascii=False, indent=2), encoding="utf-8")


def load_config(path: Path | None = None) -> tuple[PlotterConfig, str | None]:
    """Возвращает (конфиг, предупреждение). Битый файл не перезаписывается."""
    path = path or config_path()
    config = PlotterConfig()
    try:
        if not path.exists():
            save_config(config, path)
            return config, None
        _merge(config, json.loads(path.read_text(encoding="utf-8-sig")))
        validate(config)
        return config, None
    except (OSError, ValueError) as exc:
        return PlotterConfig(), f"Не удалось загрузить {path.name}: {exc}. Использованы значения по умолчанию."
