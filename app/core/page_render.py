"""Сборка страницы: бумага + почерк + текст -> штрихи для просмотра и печати."""
from __future__ import annotations

from dataclasses import dataclass, field

from app.core.geometry import Point, Rect
from app.core.handwriting import GlyphHandwritingEngine, HandwritingProfile
from app.core.paper import PaperLayout, PaperSettings
from app.core.toolpath import Stroke, Toolpath


@dataclass
class RenderedPage:
    paper: PaperSettings
    layout: PaperLayout
    profile_id: str
    profile_name: str
    text: str
    seed: int
    strokes_local: list[Stroke] = field(default_factory=list)
    strokes_bed: list[Stroke] = field(default_factory=list)

    @property
    def toolpath(self) -> Toolpath:
        return Toolpath(f"Страница · {self.profile_name}", self.strokes_bed)

    def bounds_bed(self) -> Rect | None:
        if not self.strokes_bed:
            return None
        xs, ys = [], []
        for stroke in self.strokes_bed:
            for x, y in stroke:
                xs.append(x)
                ys.append(y)
        return Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def fits_work_area(self, work_width_mm: float, work_height_mm: float) -> bool:
        rect = self.layout.sheet_rect()
        return (rect.width <= work_width_mm + 1e-6
                and rect.height <= work_height_mm + 1e-6)


def render_page(text: str, paper: PaperSettings, profile: HandwritingProfile,
                origin: Point = (0.0, 0.0), seed: int = 1) -> RenderedPage:
    """Рендерит текст в рабочей области листа (или разворота).

    Поворот листа применяется к уже отрендеренным локальным штрихам,
    поэтому на столе страница выглядит повёрнутой вместе с листом.
    В режиме разворота текст идёт сплошным потоком: сначала левая
    страница, затем правая.
    """
    layout = PaperLayout(paper, origin)
    engine = GlyphHandwritingEngine(profile)
    if paper.spread:
        areas = layout.work_areas()
        strokes_local = engine.render_flow(text, areas, seed=seed)
    else:
        strokes_local = engine.render(text, paper.work_rect(), seed=seed)
    strokes_bed = [[layout.local_to_bed(x, y) for x, y in stroke]
                   for stroke in strokes_local]
    return RenderedPage(
        paper=paper,
        layout=layout,
        profile_id=profile.id,
        profile_name=profile.name,
        text=text,
        seed=seed,
        strokes_local=strokes_local,
        strokes_bed=strokes_bed,
    )
