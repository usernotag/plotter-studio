"""Бумага: формат, ориентация/поворот, поля, рабочая область и разметка.

Координаты:
    - «локальные» (u, v) — лист в книжной ориентации, начало в левом верхнем
      углу, v вниз, единицы мм;
    - «стол» (x, y) — координаты плоттера, мм.

Поворот листа — это физический поворот листа на столе по часовой стрелке
(на экране). 0° и 180° — книжная ориентация, 90° и 270° — альбомная
(горизонтальное положение).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

from app.core.geometry import Point, Rect


@dataclass(frozen=True)
class PaperFormat:
    key: str
    label: str
    width_mm: float
    height_mm: float


FORMATS: tuple[PaperFormat, ...] = (
    PaperFormat("a4", "A4 · 210×297", 210.0, 297.0),
    PaperFormat("a5", "A5 · 148×210", 148.0, 210.0),
    PaperFormat("notebook", "Тетрадный лист · 170×200", 170.0, 200.0),
    PaperFormat("custom", "Свой размер", 210.0, 297.0),
)

ROTATIONS: tuple[int, ...] = (0, 90, 180, 270)
BACKGROUNDS: tuple[str, ...] = ("white", "grid", "ruled")
BACKGROUND_LABELS = {"white": "Белый", "grid": "Клетка", "ruled": "Линейка"}


def format_by_key(key: str) -> PaperFormat:
    for item in FORMATS:
        if item.key == key:
            return item
    return FORMATS[0]


@dataclass
class PaperSettings:
    format_key: str = "a4"
    custom_width_mm: float = 210.0
    custom_height_mm: float = 297.0
    rotation_deg: int = 0
    margin_left_mm: float = 15.0
    margin_right_mm: float = 15.0
    margin_top_mm: float = 15.0
    margin_bottom_mm: float = 15.0
    background: str = "white"
    grid_step_mm: float = 5.0
    ruled_step_mm: float = 7.0
    show_margin_frame: bool = True
    spread: bool = False            # разворот: две страницы рядом на одном листе
    spread_gap_mm: float = 10.0     # зазор между страницами разворота

    # --- размеры ----------------------------------------------------------
    def base_size(self) -> tuple[float, float]:
        """Размер ОДНОЙ страницы в книжной ориентации (ширина, высота)."""
        if self.format_key == "custom":
            return (self.custom_width_mm, self.custom_height_mm)
        fmt = format_by_key(self.format_key)
        return (fmt.width_mm, fmt.height_mm)

    def layout_size(self) -> tuple[float, float]:
        """Габарит локальной системы: разворот (2 страницы + зазор) или лист."""
        width, height = self.base_size()
        if self.spread:
            width = width * 2 + max(0.0, self.spread_gap_mm)
        return (width, height)

    def spread_gap(self) -> float:
        return max(0.0, self.spread_gap_mm) if self.spread else 0.0

    def page_rects(self) -> list[Rect]:
        """Прямоугольники страниц в локальных координатах (1 или 2 шт.)."""
        width, height = self.base_size()
        if not self.spread:
            return [Rect(0.0, 0.0, width, height)]
        gap = self.spread_gap()
        return [Rect(0.0, 0.0, width, height),
                Rect(width + gap, 0.0, width, height)]

    @property
    def orientation(self) -> str:
        return "landscape" if self.rotation_deg in (90, 270) else "portrait"

    @property
    def rotation_label(self) -> str:
        if self.rotation_deg == 0:
            return "Книжная · 0°"
        if self.rotation_deg == 90:
            return "Альбомная · 90°"
        if self.rotation_deg == 180:
            return "Книжная перевёрнутая · 180°"
        return "Альбомная перевёрнутая · 270°"

    def sheet_size(self) -> tuple[float, float]:
        """Габарит на столе с учётом поворота (ширина, высота)."""
        width, height = self.layout_size()
        if self.rotation_deg in (90, 270):
            return (height, width)
        return (width, height)

    def work_rect(self) -> Rect:
        """Рабочая область в локальных координатах (внутри полей)."""
        width, height = self.base_size()
        inner_width = max(0.0, width - self.margin_left_mm - self.margin_right_mm)
        inner_height = max(0.0, height - self.margin_top_mm - self.margin_bottom_mm)
        return Rect(self.margin_left_mm, self.margin_top_mm,
                    inner_width, inner_height)

    # --- проверка ---------------------------------------------------------
    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.format_key not in {f.key for f in FORMATS}:
            errors.append(f"неизвестный формат «{self.format_key}»")
        if self.rotation_deg not in ROTATIONS:
            errors.append(f"поворот должен быть одним из {ROTATIONS}")
        if self.background not in BACKGROUNDS:
            errors.append(f"неизвестный фон «{self.background}»")
        width, height = self.base_size()
        if width <= 0 or height <= 0:
            errors.append("размеры листа должны быть больше нуля")
        for name in ("margin_left_mm", "margin_right_mm", "margin_top_mm",
                     "margin_bottom_mm"):
            if getattr(self, name) < 0:
                errors.append(f"{name} не может быть отрицательным")
        work = self.work_rect()
        if work.width <= 0:
            errors.append("поля по горизонтали перекрыли весь лист")
        if work.height <= 0:
            errors.append("поля по вертикали перекрыли весь лист")
        if self.grid_step_mm <= 0:
            errors.append("размер клетки должен быть больше нуля")
        if self.ruled_step_mm <= 0:
            errors.append("шаг линеек должен быть больше нуля")
        if self.spread_gap_mm < 0:
            errors.append("зазор разворота не может быть отрицательным")
        return errors

    # --- сохранение -------------------------------------------------------
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PaperSettings":
        settings = cls()
        if not isinstance(data, dict):
            return settings
        for key, value in data.items():
            if hasattr(settings, key):
                setattr(settings, key, value)
        return settings

    def cloned(self, **changes) -> "PaperSettings":
        return replace(self, **changes)


@dataclass
class PaperLayout:
    """Готовая геометрия листа на столе."""

    settings: PaperSettings = field(default_factory=PaperSettings)
    origin_mm: Point = (0.0, 0.0)  # левый верхний угол габарита на столе

    # --- размеры ----------------------------------------------------------
    @property
    def base_width(self) -> float:
        return self.settings.base_size()[0]

    @property
    def base_height(self) -> float:
        return self.settings.base_size()[1]

    @property
    def width(self) -> float:
        return self.settings.sheet_size()[0]

    @property
    def height(self) -> float:
        return self.settings.sheet_size()[1]

    def sheet_rect(self) -> Rect:
        return Rect(self.origin_mm[0], self.origin_mm[1], self.width, self.height)

    def base_size(self) -> tuple[float, float]:
        """Габарит локальной системы (без учёта поворота): лист или разворот."""
        return self.settings.layout_size()

    # --- преобразования ---------------------------------------------------
    def local_to_bed(self, u: float, v: float) -> Point:
        """Локальные координаты листа -> координаты стола."""
        width, height = self.base_size()
        angle = self.settings.rotation_deg
        if angle == 0:
            x, y = u, v
        elif angle == 90:
            x, y = height - v, u
        elif angle == 180:
            x, y = width - u, height - v
        else:  # 270
            x, y = v, width - u
        return (self.origin_mm[0] + x, self.origin_mm[1] + y)

    def bed_to_local(self, x: float, y: float) -> Point:
        """Координаты стола -> локальные координаты листа."""
        width, height = self.base_size()
        dx, dy = x - self.origin_mm[0], y - self.origin_mm[1]
        angle = self.settings.rotation_deg
        if angle == 0:
            u, v = dx, dy
        elif angle == 90:
            u, v = dy, height - dx
        elif angle == 180:
            u, v = width - dx, height - dy
        else:  # 270
            u, v = width - dy, dx
        return (u, v)

    # --- области ---------------------------------------------------------
    def page_rects(self) -> list[Rect]:
        """Страницы (1 или 2 при развороте) в координатах стола."""
        result: list[Rect] = []
        for rect in self.settings.page_rects():
            corners = [(rect.left, rect.top), (rect.right, rect.top),
                       (rect.right, rect.bottom), (rect.left, rect.bottom)]
            points = [self.local_to_bed(u, v) for u, v in corners]
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            result.append(Rect(min(xs), min(ys), max(xs) - min(xs),
                               max(ys) - min(ys)))
        return result

    def _page_work_rects(self) -> list[Rect]:
        """Рабочие области каждой страницы в локальных координатах."""
        work = self.settings.work_rect()
        return [Rect(rect.x + work.x, work.y, work.width, work.height)
                for rect in self.settings.page_rects()]

    def work_polygons(self) -> list[list[Point]]:
        """Рабочие области (по одной на страницу) в координатах стола."""
        polygons: list[list[Point]] = []
        for work in self._page_work_rects():
            corners = [(work.left, work.top), (work.right, work.top),
                       (work.right, work.bottom), (work.left, work.bottom)]
            polygons.append([self.local_to_bed(u, v) for u, v in corners])
        return polygons

    def work_polygon(self) -> list[Point]:
        """Рабочая область первой страницы в координатах стола."""
        return self.work_polygons()[0]

    def work_areas(self) -> list[Rect]:
        """Рабочие области страниц в локальных координатах (для раскладки текста)."""
        return self._page_work_rects()

    def margin_polygon(self) -> list[Point]:
        """Габарит листа/разворота в координатах стола."""
        width, height = self.base_size()
        corners = [(0, 0), (width, 0), (width, height), (0, height)]
        return [self.local_to_bed(u, v) for u, v in corners]

    def background_segments(self) -> list[tuple[Point, Point]]:
        """Линии разметки (клетка/линейка) в координатах стола."""
        width, height = self.base_size()
        settings = self.settings
        segments: list[tuple[Point, Point]] = []
        if settings.background == "grid":
            step = settings.grid_step_mm
            x = step
            while x < width - 1e-6:
                segments.append((self.local_to_bed(x, 0), self.local_to_bed(x, height)))
                x += step
            y = step
            while y < height - 1e-6:
                segments.append((self.local_to_bed(0, y), self.local_to_bed(width, y)))
                y += step
        elif settings.background == "ruled":
            step = settings.ruled_step_mm
            y = step
            while y < height - 1e-6:
                segments.append((self.local_to_bed(0, y), self.local_to_bed(width, y)))
                y += step
        return segments

    def margin_lines(self) -> list[tuple[Point, Point]]:
        """Вертикальные линии полей (для тетрадной линейки), по странице на строку."""
        if self.settings.background != "ruled":
            return []
        height = self.base_size()[1]
        return [(self.local_to_bed(work.left, 0), self.local_to_bed(work.left, height))
                for work in self._page_work_rects()]

    def margin_line(self) -> tuple[Point, Point] | None:
        """Вертикальная линия поля первой страницы (для совместимости)."""
        lines = self.margin_lines()
        return lines[0] if lines else None
