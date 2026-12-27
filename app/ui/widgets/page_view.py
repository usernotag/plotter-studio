"""Отрисовка штрихов и страницы с анимацией хода пера."""
from __future__ import annotations

import math
import random

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, Signal, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.core.geometry import Rect
from app.core.glyphs import Glyph
from app.core.handwriting import X_HEIGHT_UNITS, _rand
from app.core.page_render import RenderedPage
from app.core.paper import PaperLayout, PaperSettings
from app.core.toolpath import Stroke
from app.ui import theme


class StrokeCanvas(QWidget):
    """Базовый канвас: штрихи в координатах мм, вписанные в размер виджета."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._strokes: list[Stroke] = []
        self._bounds = Rect(0.0, 0.0, 100.0, 100.0)
        self._padding = 16.0
        self.line_color = QColor(theme.ACCENT)
        self.line_width = 1.4

    def set_strokes(self, strokes: list[Stroke], bounds: Rect | None = None) -> None:
        self._strokes = [list(stroke) for stroke in strokes]
        if bounds is not None:
            self._bounds = bounds
        else:
            self._bounds = _stroke_bounds(self._strokes) or Rect(0, 0, 100, 100)
        self.update()

    def set_bounds(self, bounds: Rect) -> None:
        self._bounds = bounds
        self.update()

    # --- преобразование ---------------------------------------------------
    def _transform(self) -> tuple[float, float, float]:
        width, height = self.width(), self.height()
        bw = max(self._bounds.width, 1e-6)
        bh = max(self._bounds.height, 1e-6)
        scale = min((width - 2 * self._padding) / bw,
                    (height - 2 * self._padding) / bh)
        scale = max(scale, 1e-6)
        ox = (width - bw * scale) / 2 - self._bounds.x * scale
        oy = (height - bh * scale) / 2 - self._bounds.y * scale
        return scale, ox, oy

    def _map(self, point, transform=None) -> QPointF:
        scale, ox, oy = transform or self._transform()
        return QPointF(ox + point[0] * scale, oy + point[1] * scale)

    # --- рисование --------------------------------------------------------
    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        transform = self._transform()
        painter.setPen(QPen(self.line_color, self.line_width, Qt.SolidLine,
                            Qt.RoundCap, Qt.RoundJoin))
        for stroke in self._strokes:
            if len(stroke) < 2:
                continue
            points = [self._map(point, transform) for point in stroke]
            for a, b in zip(points, points[1:]):
                painter.drawLine(a, b)
        painter.end()


class GlyphCanvas(StrokeCanvas):
    """Предпросмотр одного глифа: базовая линия и габарит."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(120, 120)
        self.glyph: Glyph | None = None
        self.variant_index = 0
        self.char = ""
        self.line_color = QColor(theme.TEXT)

    def set_glyph(self, glyph: Glyph, variant_index: int = 0, char: str = "") -> None:
        self.glyph = glyph
        self.variant_index = variant_index
        self.char = char
        if glyph is None or not glyph.variants:
            self._strokes = []
            self._bounds = Rect(0, -25, 50, 80)
        else:
            variant = glyph.variants[variant_index % len(glyph.variants)]
            self._strokes = [list(stroke) for stroke in variant.strokes]
            self._bounds = _stroke_bounds(self._strokes) or Rect(0, -25, 50, 80)
        self.update()

    def set_glyph_live(self, naturalness, char: str = "") -> None:
        """«Живой» предпросмотр: глиф с текущими параметрами естественности.

        Дрожание детерминированное (сид зависит от символа), поэтому при
        движении ползунков картинка меняется согласованно.
        """
        rng = random.Random(f"preview:{char or self.char}")
        glyph = self.glyph
        if glyph is None or not glyph.variants:
            return
        variant = glyph.variants[self.variant_index % len(glyph.variants)]
        intensity = naturalness.intensity
        size_scale = 1.0 + intensity * naturalness.size_jitter * _rand(rng)
        prop_scale = 1.0 + intensity * naturalness.proportion_jitter * _rand(rng)
        slant = math.radians(naturalness.slant_deg
                             + intensity * naturalness.slant_jitter * _rand(rng))
        rotation = math.radians(intensity * naturalness.rotation_jitter * _rand(rng))
        dx = intensity * naturalness.x_jitter * X_HEIGHT_UNITS * _rand(rng)
        dy = intensity * naturalness.baseline_jitter * X_HEIGHT_UNITS * _rand(rng)

        cos_r, sin_r = math.cos(rotation), math.sin(rotation)
        tan_s = math.tan(slant)
        center_x = glyph.advance * size_scale * prop_scale / 2.0
        center_y = (X_HEIGHT_UNITS / 2.0) * size_scale

        strokes: list[Stroke] = []
        for stroke in variant.strokes:
            points: Stroke = []
            for gx, gy in stroke:
                px = gx * size_scale * prop_scale
                py = gy * size_scale
                px += py * tan_s
                px -= center_x
                py -= center_y
                rx = px * cos_r - py * sin_r + center_x
                ry = px * sin_r + py * cos_r + center_y
                points.append((rx + dx, ry + dy))  # ось Y вверх, базовая линия y=0
            if len(points) >= 2:
                strokes.append(points)
        self._strokes = strokes
        bounds = _stroke_bounds(strokes) or Rect(0, -25, 50, 80)
        left = min(bounds.x, 0.0)
        right = max(bounds.x + bounds.width, glyph.advance * size_scale * prop_scale)
        top = max(bounds.y + bounds.height, X_HEIGHT_UNITS)
        bottom = min(bounds.y, -22.0)
        self._bounds = Rect(left, bottom, right - left, top - bottom)
        self.update()

    def paintEvent(self, _event) -> None:
        super().paintEvent(_event)
        if self.glyph is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        transform = self._transform()
        # базовая линия
        painter.setPen(QPen(QColor(theme.DANGER), 1, Qt.DashLine))
        left = self._map((0, 0), transform)
        right = self._map((self.glyph.advance, 0), transform)
        painter.drawLine(left, right)
        # габарит высоты строчных
        painter.setPen(QPen(QColor(theme.MUTED), 1, Qt.DotLine))
        top = self._map((0, 55), transform)
        bottom = self._map((0, -22), transform)
        painter.drawLine(top, self._map((self.glyph.advance, 55), transform))
        painter.drawLine(bottom, self._map((self.glyph.advance, -22), transform))
        painter.end()


class PageView(StrokeCanvas):
    """Лист на столе: разметка, штрихи и анимация пера."""

    progress_changed = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self.layout: PaperLayout | None = None
        self.line_color = QColor("#23304f")
        self.line_width = 1.2
        self.show_plan = True
        self.speed_mm_s = 40.0
        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)
        self._elapsed = QElapsedTimer()
        self._segments: list[tuple[tuple, tuple, float, float]] = []
        self._stroke_ends: list[float] = []
        self._total = 0.0
        self._distance = 0.0
        self._pen_point: tuple | None = None
        self._playing = False

    # --- данные -----------------------------------------------------------
    def set_paper(self, paper: PaperSettings, origin=(0.0, 0.0)) -> None:
        self.layout = PaperLayout(paper, origin)
        self._strokes = []
        self._reset_path()
        self.set_bounds(self.layout.sheet_rect())
        self.update()

    def set_page(self, page: RenderedPage, autoplay: bool = False) -> None:
        self.layout = page.layout
        self.set_bounds(page.layout.sheet_rect())
        self.set_strokes_bed(page.strokes_bed)
        if autoplay:
            self.play()

    def set_strokes_bed(self, strokes: list[Stroke]) -> None:
        self._strokes = [list(stroke) for stroke in strokes]
        self._reset_path()
        self.update()

    def _reset_path(self) -> None:
        self._segments = []
        self._stroke_ends = []
        total = 0.0
        for stroke in self._strokes:
            start = total
            for a, b in zip(stroke, stroke[1:]):
                length = math.hypot(b[0] - a[0], b[1] - a[1])
                if length <= 1e-9:
                    continue
                self._segments.append((a, b, length, total))
                total += length
            if total - start > 1e-9:
                self._stroke_ends.append(total)
        self._total = total
        self._distance = 0.0
        self._pen_point = None
        self.progress_changed.emit(0.0)

    # --- анимация ---------------------------------------------------------
    @property
    def is_playing(self) -> bool:
        return self._playing

    @property
    def progress(self) -> float:
        return 0.0 if self._total <= 0 else min(1.0, self._distance / self._total)

    def play(self) -> None:
        if self._total <= 0:
            return
        if self._distance >= self._total - 1e-9:
            self._distance = 0.0
        self._elapsed.start()
        self._timer.start()
        self._playing = True
        self.update()

    def pause(self) -> None:
        self._timer.stop()
        self._playing = False
        self.update()

    def stop(self) -> None:
        self.pause()
        self._distance = 0.0
        self._pen_point = None
        self.progress_changed.emit(0.0)
        self.update()

    def toggle(self) -> None:
        self.pause() if self._playing else self.play()

    def step(self) -> None:
        self.pause()
        for end in self._stroke_ends:
            if end > self._distance + 1e-6:
                self.set_progress(end / self._total if self._total else 0.0)
                break
        else:
            self.set_progress(1.0)

    def set_progress(self, fraction: float) -> None:
        self._distance = max(0.0, min(1.0, fraction)) * self._total
        self.progress_changed.emit(self.progress)
        self.update()

    def set_speed(self, mm_per_s: float) -> None:
        self.speed_mm_s = max(1.0, float(mm_per_s))

    def _tick(self) -> None:
        dt = self._elapsed.restart() / 1000.0
        self._distance = min(self._total, self._distance + self.speed_mm_s * dt)
        self.progress_changed.emit(self.progress)
        self.update()
        if self._distance >= self._total - 1e-9:
            self.pause()

    # --- рисование --------------------------------------------------------
    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        transform = self._transform()
        if self.layout is not None:
            self._draw_sheet(painter, transform)
        self._draw_path(painter, transform)
        painter.end()

    def _draw_sheet(self, painter: QPainter, transform) -> None:
        rect = self.layout.sheet_rect()
        x = transform[1] + rect.x * transform[0]
        y = transform[2] + rect.y * transform[0]
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#f6f4ee"))
        painter.drawRect(QRectF(x, y, rect.width * transform[0], rect.height * transform[0]))
        painter.setPen(QPen(QColor("#c9c4b8"), 1))
        painter.drawRect(QRectF(x, y, rect.width * transform[0], rect.height * transform[0]))

        painter.setPen(QPen(QColor("#9aa8c0"), 1))  # контрастная сетка/линейка
        for a, b in self.layout.background_segments():
            painter.drawLine(self._map(a, transform), self._map(b, transform))

        painter.setPen(QPen(QColor("#d47070"), 1, Qt.DashLine))
        for margin_line in self.layout.margin_lines():
            painter.drawLine(self._map(margin_line[0], transform),
                             self._map(margin_line[1], transform))

        if self.layout.settings.show_margin_frame:
            painter.setPen(QPen(QColor("#8f9cb8"), 1, Qt.DashLine))
            for polygon in self.layout.work_polygons():
                points = [self._map(point, transform) for point in polygon]
                for a, b in zip(points, points[1:] + points[:1]):
                    painter.drawLine(a, b)

        # границы страниц (при развороте их две)
        if len(self.layout.page_rects()) > 1:
            painter.setBrush(Qt.NoBrush)  # не перекрывать сетку и рамки заливкой
            painter.setPen(QPen(QColor("#b0aa9c"), 1))
            for rect in self.layout.page_rects():
                x = transform[1] + rect.x * transform[0]
                y = transform[2] + rect.y * transform[0]
                painter.drawRect(QRectF(x, y, rect.width * transform[0],
                                        rect.height * transform[0]))

    def _draw_path(self, painter: QPainter, transform) -> None:
        if self.show_plan and self._total > 0:
            painter.setPen(QPen(QColor("#9aa6bd"), 1, Qt.DotLine))
            for stroke in self._strokes:
                points = [self._map(point, transform) for point in stroke]
                for a, b in zip(points, points[1:]):
                    painter.drawLine(a, b)

        painter.setPen(QPen(self.line_color, self.line_width, Qt.SolidLine,
                            Qt.RoundCap, Qt.RoundJoin))
        pen_point: tuple | None = None
        for a, b, length, start in self._segments:
            if self._distance <= start:
                break
            if self._distance >= start + length:
                painter.drawLine(self._map(a, transform), self._map(b, transform))
                pen_point = b
            else:
                t = (self._distance - start) / length
                point = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                painter.drawLine(self._map(a, transform), self._map(point, transform))
                pen_point = point
                break
        self._pen_point = pen_point

        if self._pen_point is not None:
            center = self._map(self._pen_point, transform)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(theme.DANGER))
            painter.drawEllipse(center, 3.5, 3.5)


def _stroke_bounds(strokes: list[Stroke]) -> Rect | None:
    xs: list[float] = []
    ys: list[float] = []
    for stroke in strokes:
        for x, y in stroke:
            xs.append(x)
            ys.append(y)
    if not xs:
        return None
    return Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
