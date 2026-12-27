"""Раздел «Бумага»: формат, ориентация/поворот, поля и разметка."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from app.core.paper import (BACKGROUNDS, BACKGROUND_LABELS, FORMATS, ROTATIONS,
                            PaperSettings)
from app.core.project import ProjectModel
from app.ui.pages.base import Page
from app.ui.widgets.common import (button, check, combo, group, labeled_spin, label,
                                   radio, row)
from app.ui.widgets.page_view import PageView


class PaperPage(Page):
    def __init__(self, model: ProjectModel,
                 work_width_mm: float = 210.0, work_height_mm: float = 297.0):
        super().__init__("Бумага", "Формат листа, поля, поворот и разметка.", "Часть 2")
        self.model = model
        self.work_width_mm = work_width_mm
        self.work_height_mm = work_height_mm
        self.settings: PaperSettings = model.data.paper.cloned()
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.timeout.connect(self._commit)

        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(self._build_controls())
        body.addWidget(self._build_preview(), 1)
        self.root.addLayout(body, 1)

        self._sync_controls()
        self._refresh_preview()
        self._refresh_info()

    # --- панель настроек --------------------------------------------------
    def _build_controls(self) -> QScrollArea:
        panel = QWidget()
        panel.setObjectName("page")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 12, 0)
        layout.setSpacing(12)

        # Формат
        format_group = group("Формат листа")
        self.format_combo = combo([(fmt.label, fmt.key) for fmt in FORMATS],
                                  self._on_format_changed)
        format_group.layout().addLayout(row(self.format_combo))
        self.custom_width = labeled_spin("Ширина", self.settings.custom_width_mm,
                                         20, 1000, 1, 1, " мм", self._on_change)
        self.custom_height = labeled_spin("Высота", self.settings.custom_height_mm,
                                          20, 1000, 1, 1, " мм", self._on_change)
        format_group.layout().addWidget(self.custom_width)
        format_group.layout().addWidget(self.custom_height)
        layout.addWidget(format_group)

        # Ориентация и поворот
        orientation_group = group("Ориентация и поворот")
        self.portrait_radio = radio("Книжная", self._on_portrait)
        self.landscape_radio = radio("Альбомная", self._on_landscape)
        orientation_group.layout().addLayout(row(self.portrait_radio, self.landscape_radio))
        self.rotation_combo = combo([(f"{angle}°", angle) for angle in ROTATIONS],
                                    self._on_rotation_changed)
        orientation_group.layout().addLayout(
            row(QLabel("Поворот листа:"), self.rotation_combo))
        self.orientation_info = label("", "muted", wrap=True)
        orientation_group.layout().addLayout(row(self.orientation_info))
        layout.addWidget(orientation_group)

        # Поля
        margins = group("Поля, мм")
        self.margin_left = labeled_spin("Слева", self.settings.margin_left_mm,
                                        0, 200, 1, 1, " мм", self._on_change)
        self.margin_right = labeled_spin("Справа", self.settings.margin_right_mm,
                                         0, 200, 1, 1, " мм", self._on_change)
        self.margin_top = labeled_spin("Сверху", self.settings.margin_top_mm,
                                       0, 200, 1, 1, " мм", self._on_change)
        self.margin_bottom = labeled_spin("Снизу", self.settings.margin_bottom_mm,
                                          0, 200, 1, 1, " мм", self._on_change)
        for item in (self.margin_left, self.margin_right, self.margin_top, self.margin_bottom):
            margins.layout().addWidget(item)
        layout.addWidget(margins)

        # Фон и разметка
        background = group("Фон и разметка")
        self.background_combo = combo(
            [(BACKGROUND_LABELS[key], key) for key in BACKGROUNDS],
            self._on_change)
        background.layout().addLayout(row(QLabel("Фон:"), self.background_combo))
        self.grid_step = labeled_spin("Клетка, шаг", self.settings.grid_step_mm,
                                      1, 50, 0.5, 2, " мм", self._on_change)
        self.ruled_step = labeled_spin("Линейка, шаг", self.settings.ruled_step_mm,
                                       1, 50, 0.5, 2, " мм", self._on_change)
        background.layout().addWidget(self.grid_step)
        background.layout().addWidget(self.ruled_step)
        self.margin_frame = check("Показывать рамку полей", self.settings.show_margin_frame,
                                   self._on_change)
        background.layout().addLayout(row(self.margin_frame))
        layout.addWidget(background)

        # Разворот
        spread = group("Разворот")
        self.spread_check = check("Разворот (2 страницы рядом)", self.settings.spread,
                                  self._on_change)
        spread.layout().addLayout(row(self.spread_check))
        self.spread_gap = labeled_spin("Зазор между страницами", self.settings.spread_gap_mm,
                                       0, 60, 1, 1, " мм", self._on_change)
        spread.layout().addWidget(self.spread_gap)
        self.spread_info = label("Текст идёт сплошным потоком: сначала левая "
                                 "страница, затем правая.", "muted", wrap=True)
        spread.layout().addLayout(row(self.spread_info))
        layout.addWidget(spread)

        # Рабочая область
        area = group("Рабочая область")
        self.area_info = label("", "muted", wrap=True)
        area.layout().addLayout(row(self.area_info))
        self.fit_info = label("", "muted", wrap=True)
        area.layout().addLayout(row(self.fit_info))
        layout.addWidget(area)

        layout.addStretch()
        layout.addWidget(button("Сбросить настройки", self._reset))

        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedWidth(340)
        return scroll

    def _build_preview(self) -> QWidget:
        card = group("Лист на столе")
        self.preview = PageView()
        self.preview.show_plan = False
        card.layout().addLayout(row(self.preview), 1)
        return card

    # --- синхронизация ----------------------------------------------------
    def _select_format(self) -> None:
        for index in range(self.format_combo.count()):
            if self.format_combo.itemData(index) == self.settings.format_key:
                self.format_combo.setCurrentIndex(index)
                break

    def _select_rotation(self) -> None:
        for index in range(self.rotation_combo.count()):
            if self.rotation_combo.itemData(index) == self.settings.rotation_deg:
                self.rotation_combo.setCurrentIndex(index)
                break

    def _select_background(self) -> None:
        for index in range(self.background_combo.count()):
            if self.background_combo.itemData(index) == self.settings.background:
                self.background_combo.setCurrentIndex(index)
                break

    def _read_controls(self) -> PaperSettings:
        settings = self.settings.cloned()
        settings.format_key = self.format_combo.currentData()
        settings.custom_width_mm = self.custom_width.value()
        settings.custom_height_mm = self.custom_height.value()
        settings.rotation_deg = int(self.rotation_combo.currentData())
        settings.margin_left_mm = self.margin_left.value()
        settings.margin_right_mm = self.margin_right.value()
        settings.margin_top_mm = self.margin_top.value()
        settings.margin_bottom_mm = self.margin_bottom.value()
        settings.background = self.background_combo.currentData()
        settings.grid_step_mm = self.grid_step.value()
        settings.ruled_step_mm = self.ruled_step.value()
        settings.show_margin_frame = self.margin_frame.isChecked()
        settings.spread = self.spread_check.isChecked()
        settings.spread_gap_mm = self.spread_gap.value()
        return settings

    # --- обработчики ------------------------------------------------------
    def _on_format_changed(self, _index: int) -> None:
        custom = self.format_combo.currentData() == "custom"
        self.custom_width.set_enabled(custom)
        self.custom_height.set_enabled(custom)
        self._on_change()

    def _on_portrait(self, checked: bool) -> None:
        if checked and self.settings.rotation_deg in (90, 270):
            self.rotation_combo.setCurrentIndex(0)
            self._on_change()

    def _on_landscape(self, checked: bool) -> None:
        if checked and self.settings.rotation_deg in (0, 180):
            self.rotation_combo.setCurrentIndex(1)
            self._on_change()

    def _on_rotation_changed(self, _index: int) -> None:
        angle = int(self.rotation_combo.currentData())
        self.portrait_radio.setChecked(angle in (0, 180))
        self.landscape_radio.setChecked(angle in (90, 270))
        self._on_change()

    def _on_change(self, _value=None) -> None:
        self.settings = self._read_controls()
        self.spread_gap.set_enabled(self.spread_check.isChecked())
        self._refresh_preview()
        self._refresh_info()
        self._save_timer.start(200)

    def _commit(self) -> None:
        self.model.set_paper(self.settings)

    def flush(self) -> None:
        if self._save_timer.isActive():
            self._save_timer.stop()
            self._commit()

    def _reset(self) -> None:
        self.settings = PaperSettings()
        self._sync_controls()
        self._on_change()

    # --- отображение ------------------------------------------------------
    def _sync_controls(self) -> None:
        self._select_format()
        self.custom_width.set_value(self.settings.custom_width_mm)
        self.custom_height.set_value(self.settings.custom_height_mm)
        self._select_rotation()
        self.portrait_radio.setChecked(self.settings.rotation_deg in (0, 180))
        self.landscape_radio.setChecked(self.settings.rotation_deg in (90, 270))
        self.margin_left.set_value(self.settings.margin_left_mm)
        self.margin_right.set_value(self.settings.margin_right_mm)
        self.margin_top.set_value(self.settings.margin_top_mm)
        self.margin_bottom.set_value(self.settings.margin_bottom_mm)
        self._select_background()
        self.grid_step.set_value(self.settings.grid_step_mm)
        self.ruled_step.set_value(self.settings.ruled_step_mm)
        self.margin_frame.setChecked(self.settings.show_margin_frame)
        self.spread_check.setChecked(self.settings.spread)
        self.spread_gap.set_value(self.settings.spread_gap_mm)
        self.spread_gap.set_enabled(self.settings.spread)
        custom = self.settings.format_key == "custom"
        self.custom_width.set_enabled(custom)
        self.custom_height.set_enabled(custom)

    def _refresh_preview(self) -> None:
        sheet_width, sheet_height = self.settings.sheet_size()
        origin_x = max(0.0, (self.work_width_mm - sheet_width) / 2.0)
        origin_y = max(0.0, (self.work_height_mm - sheet_height) / 2.0)
        self.preview.set_paper(self.settings, origin=(origin_x, origin_y))

    def _refresh_info(self) -> None:
        errors = self.settings.validate()
        width, height = self.settings.base_size()
        sheet_width, sheet_height = self.settings.sheet_size()
        work = self.settings.work_rect()
        source = (f"Разворот: 2 × {width:g}×{height:g} мм"
                  if self.settings.spread else f"Лист: {width:g}×{height:g} мм")
        self.orientation_info.setText(
            f"{self.settings.rotation_label}\n"
            f"{source} → на столе {sheet_width:g}×{sheet_height:g} мм"
        )
        self.area_info.setText(f"Рабочая область: {work.width:g}×{work.height:g} мм")
        fits = (sheet_width <= self.work_width_mm + 1e-6
                and sheet_height <= self.work_height_mm + 1e-6)
        if errors:
            self._set_info(self.fit_info, "⚠ " + "\n⚠ ".join(errors), "danger")
        elif fits:
            self._set_info(self.fit_info,
                           f"✓ Лист помещается в поле станка "
                           f"{self.work_width_mm:g}×{self.work_height_mm:g} мм", "muted")
        else:
            self._set_info(self.fit_info,
                           f"⚠ Лист {sheet_width:g}×{sheet_height:g} мм больше поля станка "
                           f"{self.work_width_mm:g}×{self.work_height_mm:g} мм", "danger")

    @staticmethod
    def _set_info(widget: QLabel, text: str, object_name: str) -> None:
        widget.setText(text)
        widget.setObjectName(object_name)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
