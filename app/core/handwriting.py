"""Почерк: профили, параметры естественности, раскладка и рендер штрихов.

Модель:
    - HandwritingProfile — набор глифов + параметры «живости» + размер;
    - GlyphHandwritingEngine — превращает текст в штрихи (мм, ось Y вниз);
    - HandwritingLibrary — локальные профили в user_data.

Штрихи возвращаются в локальных координатах листа (см. app.core.paper).
"""
from __future__ import annotations

import json
import math
import random
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from app.core.geometry import Point, Rect
from app.core.glyphs import Glyph, builtin_glyphs, glyph_for
from app.core.toolpath import Stroke
from app.paths import user_data_dir

# Условные единицы глифов (см. app.core.glyphs)
X_HEIGHT_UNITS = 55.0
CAP_UNITS = 78.0

VARIANT_MODES = ("random", "cycle")
ALIGNMENTS = ("left", "center", "right")
ALIGNMENT_LABELS = {"left": "По левому краю", "center": "По центру", "right": "По правому краю"}


def _rand(rng: random.Random) -> float:
    return rng.uniform(-1.0, 1.0)


@dataclass
class Naturalness:
    """Параметры естественности. Все дрожания умножаются на intensity."""

    intensity: float = 0.45            # общий множитель 0..1
    size_jitter: float = 0.12          # разброс размера (доля)
    proportion_jitter: float = 0.10    # разброс пропорций (доля)
    slant_deg: float = 7.0             # базовый наклон вправо, градусы
    slant_jitter: float = 2.5          # разброс наклона, градусы
    rotation_jitter: float = 3.0       # разброс поворота глифа, градусы
    baseline_jitter: float = 0.10      # сдвиг по базовой линии (доля от размера)
    x_jitter: float = 0.06             # сдвиг по X (доля от размера)
    line_liveliness: float = 0.45      # «живость» строки 0..1
    spacing_jitter: float = 0.12       # разброс межбуквенных интервалов (доля)
    word_spacing_jitter: float = 0.18  # разброс пробелов (доля)
    line_rotation_jitter: float = 0.6  # наклон целой строки, градусы
    variant_mode: str = "random"       # random | cycle

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not 0.0 <= self.intensity <= 1.0:
            errors.append("интенсивность должна быть от 0 до 1")
        if not 0.0 <= self.line_liveliness <= 1.0:
            errors.append("«живость» строки должна быть от 0 до 1")
        if self.variant_mode not in VARIANT_MODES:
            errors.append(f"режим вариантов должен быть одним из {VARIANT_MODES}")
        for name in ("size_jitter", "proportion_jitter", "spacing_jitter",
                     "word_spacing_jitter"):
            if getattr(self, name) < 0:
                errors.append(f"{name} не может быть отрицательным")
        return errors

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Naturalness":
        result = cls()
        if isinstance(data, dict):
            for key, value in data.items():
                if hasattr(result, key):
                    setattr(result, key, value)
        return result

    def cloned(self, **changes) -> "Naturalness":
        return replace(self, **changes)


@dataclass
class HandwritingProfile:
    id: str = "default"
    name: str = "По умолчанию"
    glyphs: dict[str, Glyph] = field(default_factory=builtin_glyphs)
    naturalness: Naturalness = field(default_factory=Naturalness)
    size_mm: float = 5.0        # высота строчных (x-height), мм
    line_spacing: float = 1.8   # межстрочный интервал (× размера)
    space_factor: float = 0.6   # ширина пробела (× размера)
    paragraph_spacing: float = 0.5  # дополнительный интервал между абзацами
    alignment: str = "left"

    def glyph_for(self, ch: str) -> Glyph:
        return glyph_for(ch, self.glyphs)

    def validate(self) -> list[str]:
        errors: list[str] = []
        if self.size_mm <= 0:
            errors.append("размер почерка должен быть больше нуля")
        if self.line_spacing <= 0:
            errors.append("межстрочный интервал должен быть больше нуля")
        if self.space_factor < 0:
            errors.append("ширина пробела не может быть отрицательной")
        if self.alignment not in ALIGNMENTS:
            errors.append(f"выравнивание должно быть одним из {ALIGNMENTS}")
        errors.extend(self.naturalness.validate())
        return errors

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "size_mm": self.size_mm,
            "line_spacing": self.line_spacing,
            "space_factor": self.space_factor,
            "paragraph_spacing": self.paragraph_spacing,
            "alignment": self.alignment,
            "naturalness": self.naturalness.to_dict(),
            "glyphs": {char: glyph.to_dict() for char, glyph in self.glyphs.items()},
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HandwritingProfile":
        glyphs = {}
        for char, raw in (data.get("glyphs") or {}).items():
            try:
                glyphs[char] = Glyph.from_dict(raw)
            except (TypeError, ValueError, KeyError):
                continue
        if not glyphs:
            glyphs = builtin_glyphs()
        return cls(
            id=str(data.get("id", "default")),
            name=str(data.get("name", "По умолчанию")),
            glyphs=glyphs,
            naturalness=Naturalness.from_dict(data.get("naturalness") or {}),
            size_mm=float(data.get("size_mm", 5.0)),
            line_spacing=float(data.get("line_spacing", 1.8)),
            space_factor=float(data.get("space_factor", 0.6)),
            paragraph_spacing=float(data.get("paragraph_spacing", 0.5)),
            alignment=str(data.get("alignment", "left")),
        )

    def cloned(self, **changes) -> "HandwritingProfile":
        return replace(self, **changes)


@dataclass
class Line:
    text: str
    baseline_y: float   # абсолютная координата Y базовой линии
    offset_x: float     # смещение от левого края рабочей области
    width: float


class HandwritingEngine(ABC):
    @abstractmethod
    def render_line(self, text: str, size_mm: float,
                    rng: random.Random | None = None) -> list[Stroke]:
        """Строка -> штрихи относительно начала базовой линии."""

    @abstractmethod
    def measure(self, text: str, size_mm: float) -> float:
        """Ширина строки в мм без учёта дрожаний."""


class GlyphHandwritingEngine(HandwritingEngine):
    def __init__(self, profile: HandwritingProfile):
        self.profile = profile

    # --- измерение --------------------------------------------------------
    def measure(self, text: str, size_mm: float) -> float:
        scale = size_mm / X_HEIGHT_UNITS
        total = 0.0
        for ch in text:
            if ch == " ":
                total += self.profile.space_factor * size_mm
            else:
                total += self.profile.glyph_for(ch).advance * scale
        return total

    # --- одна строка ------------------------------------------------------
    def render_line(self, text: str, size_mm: float,
                    rng: random.Random | None = None,
                    start_x: float = 0.0) -> list[Stroke]:
        rng = rng or random.Random()
        profile = self.profile
        naturalness = profile.naturalness
        scale = size_mm / X_HEIGHT_UNITS
        strokes: list[Stroke] = []
        x = start_x
        variant_index = 0

        for ch in text:
            if ch == " ":
                x += profile.space_factor * size_mm * (
                    1.0 + naturalness.intensity * naturalness.word_spacing_jitter * _rand(rng))
                continue

            glyph = profile.glyph_for(ch)
            if naturalness.variant_mode == "cycle":
                variant = glyph.variants[variant_index % len(glyph.variants)]
                variant_index += 1
            else:
                variant = glyph.variants[rng.randrange(len(glyph.variants))]

            size_scale = scale * (1.0 + naturalness.intensity * naturalness.size_jitter * _rand(rng))
            prop_scale = 1.0 + naturalness.intensity * naturalness.proportion_jitter * _rand(rng)
            slant = math.radians(naturalness.slant_deg
                                 + naturalness.intensity * naturalness.slant_jitter * _rand(rng))
            rotation = math.radians(naturalness.intensity * naturalness.rotation_jitter * _rand(rng))
            dx = naturalness.intensity * naturalness.x_jitter * size_mm * _rand(rng)
            dy = naturalness.intensity * naturalness.baseline_jitter * size_mm * _rand(rng)

            cos_r, sin_r = math.cos(rotation), math.sin(rotation)
            tan_s = math.tan(slant)
            center_x = glyph.advance * size_scale * prop_scale / 2.0
            center_y = (X_HEIGHT_UNITS / 2.0) * size_scale

            for stroke in variant.strokes:
                points: Stroke = []
                for gx, gy in stroke:
                    px = gx * size_scale * prop_scale
                    py = gy * size_scale
                    px += py * tan_s               # наклон (итальянский)
                    px -= center_x                  # поворот вокруг центра глифа
                    py -= center_y
                    rx = px * cos_r - py * sin_r + center_x
                    ry = px * sin_r + py * cos_r + center_y
                    points.append((x + rx + dx, -ry + dy))
                if len(points) >= 2:
                    strokes.append(points)

            x += glyph.advance * size_scale * prop_scale * (
                1.0 + naturalness.intensity * naturalness.spacing_jitter * _rand(rng))
        return strokes

    # --- раскладка --------------------------------------------------------
    def layout(self, text: str, area: Rect, size_mm: float | None = None,
               rng: random.Random | None = None) -> list[Line]:
        """Строки в одной области (без переноса на следующую страницу)."""
        return [line for _index, line in self.flow(text, [area], size_mm)]

    def flow(self, text: str, areas: list[Rect], size_mm: float | None = None,
             rng: random.Random | None = None) -> list[tuple[int, Line]]:
        """Раскладка по нескольким областям (колонкам/страницам разворота).

        Возвращает пары (индекс области, строка); текст идёт сплошным
        потоком: сначала все строки первой области, затем второй и т.д.
        """
        size = self.profile.size_mm if size_mm is None else size_mm
        line_height = size * self.profile.line_spacing
        placed: list[tuple[int, Line]] = []
        if not areas:
            return placed
        index = 0
        area = areas[0]
        y = area.y + size * 1.45

        for pindex, paragraph in enumerate(text.split("\n")):
            if pindex > 0:
                y += line_height * self.profile.paragraph_spacing
            if not paragraph.strip():
                y += line_height
                continue
            current = ""
            for word in paragraph.split(" "):
                candidate = word if not current else current + " " + word
                if current and self.measure(candidate, size) > area.width:
                    index, area, y = self._flow_emit(
                        placed, areas, index, area, y, current, size, line_height)
                    current = word
                    while len(current) > 1 and self.measure(current, size) > area.width:
                        cut = len(current) - 1
                        while cut > 1 and self.measure(current[:cut], size) > area.width:
                            cut -= 1
                        index, area, y = self._flow_emit(
                            placed, areas, index, area, y, current[:cut], size, line_height)
                        current = current[cut:]
                else:
                    current = candidate
            if current:
                index, area, y = self._flow_emit(
                    placed, areas, index, area, y, current, size, line_height)
        return placed

    def _flow_emit(self, placed: list[tuple[int, Line]], areas: list[Rect],
                   index: int, area: Rect, y: float, text: str,
                   size: float, line_height: float) -> tuple[int, Rect, float]:
        # строка не помещается по высоте — переходим к следующей области
        if y + size > area.y + area.height and index + 1 < len(areas):
            index += 1
            area = areas[index]
            y = area.y + size * 1.45
        width = self.measure(text, size)
        if self.profile.alignment == "center":
            offset = (area.width - width) / 2.0
        elif self.profile.alignment == "right":
            offset = area.width - width
        else:
            offset = 0.0
        placed.append((index, Line(text=text, baseline_y=y, offset_x=offset,
                                   width=width)))
        return index, area, y + line_height

    # --- вся страница -----------------------------------------------------
    def render(self, text: str, area: Rect, seed: int | None = None) -> list[Stroke]:
        """Рендер текста в одной рабочей области."""
        return self.render_flow(text, [area], seed=seed)

    def render_flow(self, text: str, areas: list[Rect],
                    seed: int | None = None) -> list[Stroke]:
        """Рендер текста в нескольких областях (разворот: левая, затем правая)."""
        rng = random.Random(seed)
        size = self.profile.size_mm
        naturalness = self.profile.naturalness
        strokes: list[Stroke] = []

        for area_index, line in self.flow(text, areas, size, rng):
            area = areas[area_index]
            line_strokes = self.render_line(line.text, size, rng, start_x=line.offset_x)
            angle = math.radians(naturalness.intensity
                                 * naturalness.line_rotation_jitter * _rand(rng))
            cos_a, sin_a = math.cos(angle), math.sin(angle)
            amplitude = naturalness.intensity * naturalness.line_liveliness * size
            phase = rng.uniform(0.0, 2.0 * math.pi)
            phase2 = rng.uniform(0.0, 2.0 * math.pi)

            for stroke in line_strokes:
                points: Stroke = []
                for x, y in stroke:
                    rx = x * cos_a - y * sin_a
                    ry = x * sin_a + y * cos_a
                    wave = amplitude * (0.55 * math.sin(rx * 0.11 + phase)
                                        + 0.35 * math.sin(rx * 0.031 + phase2))
                    points.append((area.x + rx, line.baseline_y + ry + wave))
                if len(points) >= 2:
                    strokes.append(points)
        return strokes


# --------------------------------------------------------------------------
# Библиотека профилей
# --------------------------------------------------------------------------
def default_profiles() -> list[HandwritingProfile]:
    base = builtin_glyphs()
    calm = Naturalness(intensity=0.2, slant_deg=5.0, line_liveliness=0.25,
                       rotation_jitter=1.5, size_jitter=0.07)
    wild = Naturalness(intensity=0.85, slant_deg=12.0, size_jitter=0.22,
                       proportion_jitter=0.18, slant_jitter=5.0, rotation_jitter=6.0,
                       baseline_jitter=0.18, x_jitter=0.12, line_liveliness=0.8,
                       spacing_jitter=0.25, word_spacing_jitter=0.3,
                       line_rotation_jitter=1.4)
    printed = Naturalness(intensity=0.25, slant_deg=0.0, slant_jitter=0.5,
                          rotation_jitter=1.0, size_jitter=0.05,
                          line_liveliness=0.15, spacing_jitter=0.05,
                          line_rotation_jitter=0.2)
    return [
        HandwritingProfile(id="default", name="По умолчанию", glyphs=base),
        HandwritingProfile(id="calm", name="Спокойный", glyphs=builtin_glyphs(),
                           naturalness=calm),
        HandwritingProfile(id="wild", name="Размашистый", glyphs=builtin_glyphs(),
                           naturalness=wild),
        HandwritingProfile(id="print", name="Печатный", glyphs=builtin_glyphs(),
                           naturalness=printed),
    ]


class HandwritingLibrary:
    """Локальные профили в user_data/handwriting_profiles.json."""

    def __init__(self, path: Path | None = None):
        self.path = path or (user_data_dir() / "handwriting_profiles.json")
        self.profiles: list[HandwritingProfile] = default_profiles()
        self._listeners: list = []

    # --- подписки ---------------------------------------------------------
    def subscribe(self, callback) -> None:
        self._listeners.append(callback)

    def _changed(self) -> None:
        for callback in list(self._listeners):
            callback()

    # --- загрузка/сохранение ---------------------------------------------
    def load(self) -> str | None:
        if not self.path.exists():
            self.profiles = default_profiles()
            self.save()
            return None
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
            raw_profiles = data.get("profiles", [])
            profiles = [HandwritingProfile.from_dict(item) for item in raw_profiles]
            if not profiles:
                raise ValueError("список профилей пуст")
            self.profiles = profiles
            return None
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.profiles = default_profiles()
            return f"Не удалось загрузить {self.path.name}: {exc}. Используются профили по умолчанию."

    def save(self) -> None:
        payload = {"profiles": [profile.to_dict() for profile in self.profiles]}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # без indent: вложенные штрихи с переносами сильно раздувают файл
        self.path.write_text(json.dumps(payload, ensure_ascii=False,
                                        separators=(",", ":")),
                             encoding="utf-8")

    # --- доступ -----------------------------------------------------------
    def get(self, profile_id: str) -> HandwritingProfile | None:
        for profile in self.profiles:
            if profile.id == profile_id:
                return profile
        return None

    def first(self) -> HandwritingProfile:
        return self.profiles[0]

    def add(self, profile: HandwritingProfile) -> None:
        self.profiles.append(profile)
        self.save()
        self._changed()

    def update(self, profile: HandwritingProfile) -> None:
        for index, item in enumerate(self.profiles):
            if item.id == profile.id:
                self.profiles[index] = profile
                break
        else:
            self.profiles.append(profile)
        self.save()
        self._changed()

    def remove(self, profile_id: str) -> None:
        if len(self.profiles) <= 1:
            raise ValueError("нельзя удалить единственный профиль")
        self.profiles = [item for item in self.profiles if item.id != profile_id]
        self.save()
        self._changed()

    def duplicate(self, profile_id: str, new_id: str, new_name: str) -> HandwritingProfile | None:
        source = self.get(profile_id)
        if source is None:
            return None
        import copy

        clone = copy.deepcopy(source)
        clone.id = new_id
        clone.name = new_name
        self.add(clone)
        return clone
