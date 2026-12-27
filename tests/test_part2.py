"""Тесты Части 2: бумага, почерки, рендер страницы, проект."""
import json
import math

from app.core.document import Document
from app.core.geometry import Rect, rotate_point
from app.core.glyphs import (UNKNOWN_GLYPH, builtin_glyphs, glyph_for,
                             parse_strokes_text, strokes_to_text)
from app.core.handwriting import (GlyphHandwritingEngine, HandwritingLibrary,
                                  HandwritingProfile, default_profiles)
from app.core.page_render import render_page
from app.core.paper import PaperLayout, PaperSettings
from app.core.project import ProjectData, ProjectModel


# --- глифы ---------------------------------------------------------------
def test_parse_strokes_text_comma_and_space():
    a = parse_strokes_text("0,0 10,0 10,10")
    b = parse_strokes_text("0 0 10 0 10 10")
    c = parse_strokes_text("0,0 10 0 10,10")  # смешанный разделитель
    assert a == b == c == [[(0.0, 0.0), (10.0, 0.0), (10.0, 10.0)]]


def test_parse_strokes_text_rejects_odd_count():
    import pytest
    with pytest.raises(ValueError):
        parse_strokes_text("0 0 10")


def test_glyph_fallback_for_unknown_char():
    glyphs = builtin_glyphs()
    assert glyph_for("∑", glyphs) is UNKNOWN_GLYPH
    assert glyph_for("A", glyphs) is not UNKNOWN_GLYPH
    assert "€" in glyphs  # знаки валют встроены
    text = strokes_to_text(glyphs["A"].variants[0].strokes)
    assert parse_strokes_text(text)


# --- бумага --------------------------------------------------------------
def test_paper_settings_roundtrip_and_validate():
    settings = PaperSettings(format_key="custom", custom_width_mm=120,
                             custom_height_mm=90, rotation_deg=270,
                             background="grid", grid_step_mm=7)
    restored = PaperSettings.from_dict(settings.to_dict())
    assert restored == settings
    errors = PaperSettings(margin_left_mm=200, custom_width_mm=100).validate()
    assert errors


def test_rotation_turns_portrait_to_landscape():
    settings = PaperSettings(format_key="a5", rotation_deg=90)
    assert settings.sheet_size() == (210.0, 148.0)
    layout = PaperLayout(settings, (5.0, 5.0))
    assert layout.sheet_rect() == Rect(5, 5, 210, 148)


def test_local_bed_roundtrip_all_rotations():
    for rotation in (0, 90, 180, 270):
        layout = PaperLayout(PaperSettings(format_key="a4", rotation_deg=rotation))
        for u, v in ((0, 0), (105, 0), (105, 148)):
            x, y = layout.local_to_bed(u, v)
            back_u, back_v = layout.bed_to_local(x, y)
            assert math.isclose(back_u, u, abs_tol=1e-6)
            assert math.isclose(back_v, v, abs_tol=1e-6)


def test_work_rect_clamped():
    settings = PaperSettings(format_key="custom", custom_width_mm=60,
                             custom_height_mm=40, margin_left_mm=50,
                             margin_right_mm=50, margin_top_mm=10,
                             margin_bottom_mm=10)
    work = settings.work_rect()
    assert work.width >= 0 and work.height >= 0


# --- рендер страницы -----------------------------------------------------
PROFILES = {profile.id: profile for profile in default_profiles()}


def test_render_page_keeps_strokes_on_sheet_all_rotations():
    for rotation in (0, 90, 180, 270):
        settings = PaperSettings(format_key="a5", rotation_deg=rotation,
                                 background="ruled")
        page = render_page("Тест 123 Test line", settings, PROFILES["default"],
                           origin=(10, 20), seed=5)
        sheet = page.layout.sheet_rect()
        assert page.strokes_bed, "страница не должна быть пустой"
        for stroke in page.strokes_bed:
            for x, y in stroke:
                assert sheet.left - 0.5 <= x <= sheet.right + 0.5
                assert sheet.top - 0.5 <= y <= sheet.bottom + 0.5
        assert page.fits_work_area(420, 297)


def test_engine_variability_and_determinism():
    profile = PROFILES["default"]
    engine = GlyphHandwritingEngine(profile)
    area = Rect(0, 0, 180, 260)
    first = engine.render("Вариативность письма 42", area, seed=11)
    second = engine.render("Вариативность письма 42", area, seed=11)
    other = engine.render("Вариативность письма 42", area, seed=12)
    assert len(first) > 0
    assert [(p[0], p[1]) for s in first for p in s] == \
           [(p[0], p[1]) for s in second for p in s]
    assert [(p[0], p[1]) for s in first for p in s] != \
           [(p[0], p[1]) for s in other for p in s]
    for stroke in first:
        for x, y in stroke:
            assert -3 <= x <= area.width + 3
            assert -3 <= y <= area.height + 3


def test_profile_roundtrip():
    profile = PROFILES["wild"]
    restored = HandwritingProfile.from_dict(json.loads(json.dumps(profile.to_dict())))
    assert restored.id == profile.id
    assert restored.glyphs.keys() == profile.glyphs.keys()
    assert restored.naturalness.intensity == profile.naturalness.intensity


# --- документ и проект ----------------------------------------------------
def test_document_stats():
    doc = Document("Заметка", "один два три\nчетыре")
    chars, words = doc.stats()
    assert chars == len("один два три\nчетыре")
    assert words == 4


def test_project_model_roundtrip(tmp_path):
    model = ProjectModel(path=tmp_path / "project.json")
    model.load()
    model.set_text("Текст проекта")
    model.set_paper(PaperSettings(format_key="a5", rotation_deg=180))
    model.set_seed(123)

    second = ProjectModel(path=tmp_path / "project.json")
    warning = second.load()
    assert warning is None
    assert second.data.text == "Текст проекта"
    assert second.data.paper.rotation_deg == 180
    assert second.data.seed == 123
    assert isinstance(second.data, ProjectData)


# --- разворот (2 страницы рядом) ------------------------------------------
def test_spread_settings_roundtrip_and_size():
    settings = PaperSettings(format_key="a4", spread=True, spread_gap_mm=12)
    restored = PaperSettings.from_dict(settings.to_dict())
    assert restored.spread is True and restored.spread_gap_mm == 12
    # разворот шире двух страниц на зазор; высота страницы не меняется
    assert settings.layout_size() == (2 * 210 + 12, 297)
    assert settings.sheet_size() == (432.0, 297.0)
    single = PaperSettings(format_key="a4")
    assert single.sheet_size() == (210.0, 297.0)


def test_flow_moves_to_next_area_when_full():
    profile = PROFILES["default"]
    engine = GlyphHandwritingEngine(profile)
    area_a = Rect(0, 0, 60, 40)   # узкая низкая колонка
    area_b = Rect(70, 0, 60, 40)
    placed = engine.flow(" ".join(["слово"] * 60), [area_a, area_b])
    assert placed, "раскладка не должна быть пустой"
    indices = [index for index, _line in placed]
    # поток монотонный: сначала первая область, затем вторая
    assert indices == sorted(indices)
    assert min(indices) == 0 and max(indices) == 1
    for index, line in placed:
        area = (area_a, area_b)[index]
        # непоследняя область: строки целиком внутри; последняя может
        # переполняться вниз (как и одиночная страница)
        if index < max(indices):
            assert area.y <= line.baseline_y <= area.y + area.height
        else:
            assert line.baseline_y >= area.y


def test_render_page_spread_left_then_right():
    settings = PaperSettings(format_key="a4", spread=True, spread_gap_mm=10)
    profile = PROFILES["default"]
    long_text = " ".join(["слово"] * 400)
    page = render_page(long_text, settings, profile, seed=3)
    sheet = page.layout.sheet_rect()
    assert math.isclose(sheet.width, 430.0)
    assert page.strokes_bed
    page_width = 210.0
    xs = [x for stroke in page.strokes_bed for x, _y in stroke]
    assert min(xs) < page_width, "есть текст на левой странице"
    assert max(xs) > page_width + settings.spread_gap(), "есть текст на правой странице"
    # все штрихи внутри разворота
    assert min(xs) >= sheet.left - 1 and max(xs) <= sheet.right + 1


def test_builtin_glyphs_have_sane_strokes():
    for char, glyph in builtin_glyphs().items():
        assert glyph.variants, f"глиф {char!r} без вариантов"
        for variant in glyph.variants:
            assert variant.strokes, f"глиф {char!r} с пустым вариантом"
            for stroke in variant.strokes:
                assert len(stroke) >= 2, f"глиф {char!r}: штрих короче 2 точек"
                for x, y in stroke:
                    assert -40 <= x <= glyph.advance + 40, f"глиф {char!r}: x={x}"
                    assert -45 <= y <= 110, f"глиф {char!r}: y={y}"


def test_fixed_glyphs_are_readable_shapes():
    glyphs = builtin_glyphs()
    # «e»: перекладина + дуга с разрывом внизу справа (не «тета»)
    assert len(glyphs["e"].variants[0].strokes) == 2
    # «6»: верхняя дуга + петля снизу
    assert len(glyphs["6"].variants[0].strokes) == 2
    # «9»: овал сверху + хвост с крючком до базовой линии
    nine = glyphs["9"].variants[0].strokes
    assert len(nine) == 2
    tail_bottom = min(y for _x, y in nine[1])
    assert tail_bottom <= 10, "хвост девятки должен доходить до базовой линии"
    # «r»: дуга-плечо вместо ломаной
    assert len(glyphs["r"].variants[0].strokes) == 2
    # «t»: хвостик вправо внизу штриха
    t_stroke = glyphs["t"].variants[0].strokes[0]
    assert max(x for x, _y in t_stroke) > 22, "у «t» должен быть нижний крючок вправо"
