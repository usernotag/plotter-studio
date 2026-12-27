"""Раздел «Почерки»: профили, параметры естественности и редактор глифов."""
from __future__ import annotations

import copy
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QListWidget, QPlainTextEdit, QScrollArea, QVBoxLayout,
                               QWidget)

from app.core.glyphs import (Glyph, GlyphVariant, builtin_glyphs, parse_strokes_text,
                             strokes_to_text)
from app.core.handwriting import (ALIGNMENT_LABELS, ALIGNMENTS, VARIANT_MODES,
                                  HandwritingLibrary, HandwritingProfile)
from app.core.geometry import Rect
from app.core.handwriting import GlyphHandwritingEngine
from app.core.project import ProjectModel
from app.ui.pages.base import Page
from app.ui.widgets.common import (LabeledSlider, button, combo, group, label,
                                   labeled_spin, row)
from app.ui.widgets.page_view import GlyphCanvas, StrokeCanvas

SAMPLE_TEXT = ("Съешь же ещё этих мягких французских булок да выпей чаю. "
               "1234567890 — АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ")


class HandwritingPage(Page):
    def __init__(self, library: HandwritingLibrary, model: ProjectModel):
        super().__init__("Почерки", "Наборы символов и параметры «живости» письма.",
                         "Часть 2")
        self.library = library
        self.model = model
        self.profile: HandwritingProfile = copy.deepcopy(self._initial_profile())
        self._updating = False
        self._commit_timer = QTimer(self)
        self._commit_timer.setSingleShot(True)
        self._commit_timer.timeout.connect(self._commit)

        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(self._build_profiles())
        body.addWidget(self._build_parameters())
        body.addWidget(self._build_glyph_editor(), 1)
        self.root.addLayout(body, 1)

        self._connect_library()
        self._load_profile(self.profile.id)
        self._refresh_sample()

    def _initial_profile(self) -> HandwritingProfile:
        profile = self.library.get(self.model.data.profile_id)
        return profile or self.library.first()

    def _connect_library(self) -> None:
        self.library.subscribe(self._on_library_changed)

    # --- профили ----------------------------------------------------------
    def _build_profiles(self) -> QWidget:
        card = group("Профили")
        self.profile_list = QListWidget()
        self.profile_list.setFixedWidth(280)
        card.layout().addLayout(row(self.profile_list))
        self.profile_name = QLineEdit()
        self.profile_name.setPlaceholderText("Название почерка")
        card.layout().addLayout(row(self.profile_name))
        card.layout().addLayout(row(button("Новый", self._new_profile),
                                    button("Копировать", self._duplicate_profile)))
        card.layout().addLayout(row(button("Удалить", self._delete_profile, "danger")))
        card.layout().addSpacing(6)
        card.layout().addLayout(row(label("Пример", "cardTitle")))
        self.sample = StrokeCanvas()
        self.sample.setMinimumSize(280, 220)
        card.layout().addLayout(row(self.sample), 1)
        self.profile_list.currentItemChanged.connect(self._on_profile_selected)
        self.profile_name.editingFinished.connect(self._on_name_edited)
        return card

    def _build_parameters(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        panel = QWidget()
        panel.setObjectName("page")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 12, 0)
        layout.setSpacing(12)

        natural = group("Естественность")
        self.sliders: dict[str, LabeledSlider] = {}
        specs = [
            ("intensity", "Интенсивность", 0.0, 1.0, 0.01, "{:.2f}"),
            ("size_jitter", "Разброс размера", 0.0, 0.5, 0.01, "{:.2f}"),
            ("proportion_jitter", "Разброс пропорций", 0.0, 0.5, 0.01, "{:.2f}"),
            ("slant_deg", "Наклон, °", -20.0, 30.0, 0.5, "{:.1f}"),
            ("slant_jitter", "Разброс наклона, °", 0.0, 10.0, 0.1, "{:.1f}"),
            ("rotation_jitter", "Поворот глифа, °", 0.0, 15.0, 0.1, "{:.1f}"),
            ("baseline_jitter", "Сдвиг базовой линии", 0.0, 0.5, 0.01, "{:.2f}"),
            ("x_jitter", "Сдвиг по X", 0.0, 0.3, 0.01, "{:.2f}"),
            ("line_liveliness", "Живость строки", 0.0, 1.0, 0.01, "{:.2f}"),
            ("spacing_jitter", "Разброс интервалов", 0.0, 0.5, 0.01, "{:.2f}"),
            ("word_spacing_jitter", "Разброс пробелов", 0.0, 0.5, 0.01, "{:.2f}"),
            ("line_rotation_jitter", "Наклон строки, °", 0.0, 3.0, 0.05, "{:.2f}"),
        ]
        for key, text, minimum, maximum, step, fmt in specs:
            slider = LabeledSlider(text, minimum, maximum,
                                   getattr(self.profile.naturalness, key), step,
                                   self._make_naturalness_handler(key), fmt)
            self.sliders[key] = slider
            natural.layout().addWidget(slider)
        self.variant_mode = combo(
            [(mode, mode) for mode in VARIANT_MODES], self._on_variant_mode)
        natural.layout().addLayout(row(QLabel("Варианты глифов:"), self.variant_mode))
        layout.addWidget(natural)

        metrics = group("Размер и строки")
        self.size_mm = labeled_spin("Размер (x-height)", self.profile.size_mm,
                                    1.0, 20.0, 0.1, 1, " мм", self._on_metric_changed)
        self.line_spacing = labeled_spin("Межстрочный интервал", self.profile.line_spacing,
                                         1.0, 4.0, 0.05, 2, "", self._on_metric_changed)
        self.space_factor = labeled_spin("Пробел (× размера)", self.profile.space_factor,
                                         0.2, 1.5, 0.05, 2, "", self._on_metric_changed)
        for item in (self.size_mm, self.line_spacing, self.space_factor):
            metrics.layout().addWidget(item)
        self.alignment = combo(
            [(ALIGNMENT_LABELS[key], key) for key in ALIGNMENTS], self._on_alignment)
        metrics.layout().addLayout(row(QLabel("Выравнивание:"), self.alignment))
        layout.addWidget(metrics)

        self.param_status = label("", "muted", wrap=True)
        layout.addWidget(self.param_status)
        layout.addStretch()
        scroll.setFixedWidth(360)
        scroll.setWidget(panel)
        return scroll

    # --- редактор глифов --------------------------------------------------
    def _build_glyph_editor(self) -> QWidget:
        card = group("Редактор глифов")
        top = QHBoxLayout()
        top.addWidget(label("Символ:"))
        self.char_edit = QLineEdit()
        self.char_edit.setMaxLength(4)
        self.char_edit.setFixedWidth(70)
        top.addWidget(self.char_edit)
        self.variant_combo = combo([("Вариант 1", 0)], self._on_variant_selected)
        top.addWidget(self.variant_combo)
        top.addStretch()
        card.layout().addLayout(top)

        self.glyph_list = QListWidget()
        self.glyph_list.setFixedWidth(120)
        self.glyph_list.setMaximumHeight(160)
        left = QVBoxLayout()
        left.addWidget(label("Символы"))
        left.addWidget(self.glyph_list)
        card.layout().addLayout(left)

        self.glyph_canvas = GlyphCanvas()
        self.glyph_canvas.setMinimumSize(180, 180)
        card.layout().addLayout(row(self.glyph_canvas))

        self.strokes_edit = QPlainTextEdit()
        self.strokes_edit.setPlaceholderText(
            "Штрихи построчно; точки «x,y» через пробел.\n"
            "Например:\n10,27 40,0 54,27 40,55 10,27\n54,0 54,55"
        )
        self.strokes_edit.setMinimumHeight(150)
        card.layout().addLayout(row(self.strokes_edit))

        self.advance_spin = labeled_spin("Ширина (advance)", 50.0, 5.0, 150.0,
                                         1.0, 1, "", self._on_advance_changed)
        card.layout().addWidget(self.advance_spin)

        card.layout().addLayout(row(
            button("Сохранить штрихи", self._save_strokes, "accent"),
            button("Добавить вариант", self._add_variant),
            button("Удалить вариант", self._remove_variant),
        ))
        card.layout().addLayout(row(
            button("Новый символ", self._add_char),
            button("Удалить символ", self._delete_char, "danger"),
            button("К встроенному", self._reset_char),
        ))
        self.glyph_status = label("", "muted", wrap=True)
        card.layout().addLayout(row(self.glyph_status))
        self.char_edit.editingFinished.connect(self._on_char_changed)
        self.glyph_list.currentItemChanged.connect(self._on_glyph_selected)
        return card

    # --- загрузка/сохранение ---------------------------------------------
    def _load_profile(self, profile_id: str) -> None:
        profile = self.library.get(profile_id) or self.library.first()
        self.profile = copy.deepcopy(profile)
        self._updating = True
        try:
            self.profile_name.setText(self.profile.name)
            for key, slider in self.sliders.items():
                slider.set_value(getattr(self.profile.naturalness, key))
            self.size_mm.set_value(self.profile.size_mm)
            self.line_spacing.set_value(self.profile.line_spacing)
            self.space_factor.set_value(self.profile.space_factor)
            for index in range(self.variant_mode.count()):
                if self.variant_mode.itemData(index) == self.profile.naturalness.variant_mode:
                    self.variant_mode.setCurrentIndex(index)
            for index in range(self.alignment.count()):
                if self.alignment.itemData(index) == self.profile.alignment:
                    self.alignment.setCurrentIndex(index)
        finally:
            self._updating = False
        self._refresh_profile_list()
        self._refresh_glyph_list()
        self.glyph_list.setCurrentRow(0 if self.glyph_list.count() else -1)
        self._refresh_sample()

    def _refresh_profile_list(self) -> None:
        self.profile_list.blockSignals(True)
        self.profile_list.clear()
        for profile in self.library.profiles:
            self.profile_list.addItem(profile.name)
            if profile.id == self.profile.id:
                self.profile_list.setCurrentRow(self.profile_list.count() - 1)
        self.profile_list.blockSignals(False)

    def _commit(self) -> None:
        self.library.update(self.profile)
        self.model.set_profile_id(self.profile.id)
        self._refresh_sample()

    def flush(self) -> None:
        if self._commit_timer.isActive():
            self._commit_timer.stop()
            self._commit()

    def _schedule_commit(self) -> None:
        self._commit_timer.start(250)

    def _on_library_changed(self) -> None:
        if self.profile.id not in {item.id for item in self.library.profiles}:
            self._load_profile(self.library.first().id)

    # --- обработчики профиля ---------------------------------------------
    def _on_profile_selected(self, current, _previous) -> None:
        if current is None or self._updating:
            return
        self.flush()
        profile_id = self.library.profiles[self.profile_list.row(current)].id
        self._load_profile(profile_id)

    def _on_name_edited(self) -> None:
        name = self.profile_name.text().strip()
        if not name or name == self.profile.name:
            return
        self.profile.name = name
        self._schedule_commit()
        self._refresh_profile_list()

    def _new_profile(self) -> None:
        self.flush()
        name, ok = QInputDialog.getText(self, "Новый почерк", "Название:",
                                       text="Мой почерк")
        if not ok or not name.strip():
            return
        profile = HandwritingProfile(id=self._unique_id("profile"),
                                     name=name.strip(), glyphs=builtin_glyphs())
        self.library.add(profile)
        self._load_profile(profile.id)

    def _duplicate_profile(self) -> None:
        self.flush()
        clone = self.library.duplicate(self.profile.id,
                                       self._unique_id("profile"),
                                       f"{self.profile.name} (копия)")
        if clone:
            self._load_profile(clone.id)

    def _delete_profile(self) -> None:
        self.flush()
        if len(self.library.profiles) <= 1:
            self.param_status.setText("Нельзя удалить единственный профиль.")
            return
        self.library.remove(self.profile.id)
        self._load_profile(self.library.first().id)

    @staticmethod
    def _unique_id(prefix: str) -> str:
        import time

        return f"{prefix}-{int(time.time() * 1000) % 10_000_000}"

    # --- обработчики параметров -----------------------------------------
    def _refresh_previews(self) -> None:
        """Мгновенно обновляет пример строки и «живой» глиф."""
        self._refresh_sample()
        self._refresh_glyph_preview()

    def _refresh_glyph_preview(self) -> None:
        char = self.char_edit.text()
        if len(char) == 1 and self.glyph_canvas.glyph is not None:
            self.glyph_canvas.set_glyph_live(self.profile.naturalness, char)

    def _make_naturalness_handler(self, key: str):
        def handler(value: float) -> None:
            if self._updating:
                return
            setattr(self.profile.naturalness, key, value)
            self._refresh_previews()
            self._schedule_commit()

        return handler

    def _on_variant_mode(self, _index: int) -> None:
        if self._updating:
            return
        self.profile.naturalness.variant_mode = self.variant_mode.currentData()
        self._refresh_previews()
        self._schedule_commit()

    def _on_metric_changed(self, _value: float) -> None:
        if self._updating:
            return
        self.profile.size_mm = self.size_mm.value()
        self.profile.line_spacing = self.line_spacing.value()
        self.profile.space_factor = self.space_factor.value()
        self._refresh_previews()
        self._schedule_commit()

    def _on_alignment(self, _index: int) -> None:
        if self._updating:
            return
        self.profile.alignment = self.alignment.currentData()
        self._refresh_previews()
        self._schedule_commit()

    # --- глифы ------------------------------------------------------------
    def _refresh_glyph_list(self) -> None:
        self.glyph_list.blockSignals(True)
        self.glyph_list.clear()
        for char in sorted(self.profile.glyphs):
            self.glyph_list.addItem(char)
        self.glyph_list.blockSignals(False)

    def _on_glyph_selected(self, current, _previous) -> None:
        if current is None or self._updating:
            return
        self._load_glyph(current.text())

    def _on_char_changed(self) -> None:
        text = self.char_edit.text()
        if len(text) == 1:
            for index in range(self.glyph_list.count()):
                if self.glyph_list.item(index).text() == text:
                    self.glyph_list.setCurrentRow(index)
                    return
        self._load_glyph(text[:1] if text else "")

    def _load_glyph(self, char: str) -> None:
        self._updating = True
        try:
            self.char_edit.setText(char)
            if char and char in self.profile.glyphs:
                glyph = self.profile.glyphs[char]
                self._refresh_variant_combo(char)
                variant_index = self.variant_combo.currentData() or 0
                self.glyph_canvas.set_glyph(glyph, variant_index, char)
                variant = glyph.variants[variant_index % len(glyph.variants)]
                self.strokes_edit.setPlainText(strokes_to_text(variant.strokes))
                self.advance_spin.set_value(glyph.advance)
                self.glyph_status.setText(
                    f"Символ «{char}» · вариантов: {len(glyph.variants)}"
                )
            else:
                self.glyph_canvas.set_glyph(Glyph(advance=50.0,
                                                  variants=[GlyphVariant(
                                                      parse_strokes_text("0,0 50,0 50,55 0,55 0,0"))]))
                self._refresh_variant_combo(None)
                self.strokes_edit.clear()
                self.advance_spin.set_value(50.0)
                self.glyph_status.setText("Новый символ: задайте штрихи и нажмите «Сохранить штрихи».")
        finally:
            self._updating = False
        # «живой» предпросмотр выбранного символа с текущими параметрами
        self._refresh_glyph_preview()

    def _refresh_variant_combo(self, char: str | None) -> None:
        self.variant_combo.blockSignals(True)
        self.variant_combo.clear()
        if char and char in self.profile.glyphs:
            count = len(self.profile.glyphs[char].variants)
            for index in range(count):
                self.variant_combo.addItem(f"Вариант {index + 1}", index)
            self.variant_combo.setCurrentIndex(0)
        else:
            self.variant_combo.addItem("Вариант 1", 0)
        self.variant_combo.blockSignals(False)

    def _on_variant_selected(self, _index: int) -> None:
        char = self.char_edit.text()
        if char in self.profile.glyphs:
            self._load_glyph(char)

    def _current_strokes(self) -> list | None:
        try:
            return parse_strokes_text(self.strokes_edit.toPlainText())
        except ValueError as exc:
            self.glyph_status.setText(f"⚠ {exc}")
            return None

    def _save_strokes(self) -> None:
        char = self.char_edit.text()
        if len(char) != 1:
            self.glyph_status.setText("⚠ В поле «Символ» должен быть ровно один символ.")
            return
        strokes = self._current_strokes()
        if strokes is None:
            return
        if char not in self.profile.glyphs:
            self.profile.glyphs[char] = Glyph(advance=self.advance_spin.value(),
                                              variants=[GlyphVariant(strokes)])
        else:
            glyph = self.profile.glyphs[char]
            index = self.variant_combo.currentData() or 0
            if index < len(glyph.variants):
                glyph.variants[index] = GlyphVariant(strokes)
            else:
                glyph.variants.append(GlyphVariant(strokes))
        self._schedule_commit()
        self._refresh_glyph_list()
        self._load_glyph(char)
        self.glyph_status.setText(f"✓ Штрихи «{char}» сохранены.")

    def _add_variant(self) -> None:
        char = self.char_edit.text()
        strokes = self._current_strokes()
        if len(char) != 1 or strokes is None:
            return
        if char not in self.profile.glyphs:
            self.profile.glyphs[char] = Glyph(advance=self.advance_spin.value(),
                                              variants=[GlyphVariant(strokes)])
        else:
            self.profile.glyphs[char].variants.append(GlyphVariant(strokes))
        self._schedule_commit()
        self._refresh_glyph_list()
        self._load_glyph(char)
        self.glyph_status.setText(f"✓ Вариант для «{char}» добавлен.")

    def _remove_variant(self) -> None:
        char = self.char_edit.text()
        if char not in self.profile.glyphs:
            return
        glyph = self.profile.glyphs[char]
        if len(glyph.variants) <= 1:
            self.glyph_status.setText("Нельзя удалить единственный вариант.")
            return
        index = self.variant_combo.currentData() or 0
        del glyph.variants[min(index, len(glyph.variants) - 1)]
        self._schedule_commit()
        self._load_glyph(char)
        self.glyph_status.setText(f"✓ Вариант «{char}» удалён.")

    def _add_char(self) -> None:
        char = self.char_edit.text()
        if len(char) != 1:
            self.glyph_status.setText("⚠ В поле «Символ» должен быть ровно один символ.")
            return
        if char in self.profile.glyphs:
            self.glyph_status.setText("Символ уже есть.")
            return
        strokes = self._current_strokes()
        if strokes is None:
            strokes = parse_strokes_text("0,0 50,0 50,55 0,55 0,0")
        self.profile.glyphs[char] = Glyph(advance=self.advance_spin.value(),
                                          variants=[GlyphVariant(strokes)])
        self._schedule_commit()
        self._refresh_glyph_list()
        self._load_glyph(char)
        self.glyph_status.setText(f"✓ Символ «{char}» добавлен.")

    def _delete_char(self) -> None:
        char = self.char_edit.text()
        if len(char) != 1 or char not in self.profile.glyphs:
            return
        del self.profile.glyphs[char]
        self._schedule_commit()
        self._refresh_glyph_list()
        self._load_glyph("")
        self.glyph_status.setText(f"✓ Символ «{char}» удалён.")

    def _reset_char(self) -> None:
        char = self.char_edit.text()
        if len(char) != 1:
            return
        builtin = builtin_glyphs().get(char)
        if builtin is None:
            self.glyph_status.setText("Встроенного символа нет.")
            return
        self.profile.glyphs[char] = copy.deepcopy(builtin)
        self._schedule_commit()
        self._load_glyph(char)
        self.glyph_status.setText(f"✓ Символ «{char}» возвращён к встроенному.")

    def _on_advance_changed(self, value: float) -> None:
        char = self.char_edit.text()
        if len(char) == 1 and char in self.profile.glyphs and not self._updating:
            self.profile.glyphs[char].advance = value
            self._schedule_commit()

    # --- пример -----------------------------------------------------------
    def _refresh_sample(self) -> None:
        engine = GlyphHandwritingEngine(self.profile)
        area = Rect(0.0, 0.0, 130.0, 100.0)
        strokes = engine.render("Съешь ещё этих булок 123", area, seed=7)
        self.sample.set_strokes(strokes, bounds=Rect(0, 0, 130, 100))
