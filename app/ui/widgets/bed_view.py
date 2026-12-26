"""Рабочее поле станка: план траектории, нарисованные линии и положение пера."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from app.core.toolpath import Toolpath
from app.ui import theme


class BedView(QWidget):
    def __init__(self, width_mm: float, height_mm: float):
        super().__init__()
        self.setMinimumSize(220, 280)
        self.set_size(width_mm, height_mm)

    def set_size(self, width_mm: float, height_mm: float) -> None:
        self.width_mm, self.height_mm = width_mm, height_mm
        self.plan: list = []
        self.position = (0.0, 0.0)
        self.pen_down = False
        self.drawn: list = []
        self.update()

    def set_plan(self, path: Toolpath | None) -> None:
        self.plan = path.strokes if path else []
        self.drawn = []
        self.update()

    def apply(self, command) -> None:
        if command.pen_down is not None:
            self.pen_down = command.pen_down
        if command.position is not None:
            if self.pen_down:
                self.drawn.append((self.position, command.position))
            self.position = command.position
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        scale = min((self.width() - 16) / self.width_mm, (self.height() - 16) / self.height_mm)
        ox = (self.width() - self.width_mm * scale) / 2
        oy = (self.height() - self.height_mm * scale) / 2

        def pt(point):
            return QPointF(ox + point[0] * scale, oy + point[1] * scale)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e9e6df"))
        p.drawRoundedRect(QRectF(ox, oy, self.width_mm * scale, self.height_mm * scale), 3, 3)
        p.setPen(QPen(QColor("#bdb8ad"), 1, Qt.DashLine))
        for stroke in self.plan:
            for a, b in zip(stroke, stroke[1:]):
                p.drawLine(pt(a), pt(b))
        p.setPen(QPen(QColor("#1d2b50"), 1.8, Qt.SolidLine, Qt.RoundCap))
        for a, b in self.drawn:
            p.drawLine(pt(a), pt(b))
        p.setPen(QPen(QColor(theme.ACCENT), 2))
        p.setBrush(QColor(theme.ACCENT) if self.pen_down else Qt.NoBrush)
        p.drawEllipse(pt(self.position), 5, 5)
