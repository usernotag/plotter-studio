"""Раздел «Предпросмотр»: страница с почерком и воспроизведение хода пера."""
from __future__ import annotations

import math

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QProgressBar, QScrollArea,
                               QVBoxLayout, QWidget)

from app.core.handwriting import HandwritingLibrary
from app.core.page_render import RenderedPage, render_page
from app.core.project import ProjectModel
from app.ui.pages.base import Page
from app.ui.widgets.common import (LabeledSlider, button, combo, group, label,
                                   row, spin)
from app.ui.widgets.page_view import PageView


class PreviewPage(Page):
    def __init__(self, model: ProjectModel, library: HandwritingLibrary,
                 work_width_mm: float = 210.0, work_height_mm: float = 297.0):
        super().__init__("Предпросмотр", "Готовая страница: бумага, поворот, разметка "
                                         "и живой почерк.", "Часть 2")
        self.model = model
        self.library = library
        self.work_width_mm = work_width_mm
        self.work_height_mm = work_height_mm
        self.on_edit_text = None
        self.on_edit_paper = None
        self.on_edit_handwriting = None
        self.page: RenderedPage | None = None
        self.view: PageView | None = None

        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(self._build_controls())
        body.addWidget(self._build_view(), 1)
        self.root.addLayout(body, 1)

        self.model.subscribe(self.refresh)
        self.library.subscribe(self.refresh)
        self.refresh()

    # --- панель -----------------------------------------------------------
    def _build_controls(self) -> QScrollArea:
        panel = QWidget()
        panel.setObjectName("page")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 12, 0)
        layout.setSpacing(12)

        source = group("Источник текста")
        self.source_info = label("", "muted", wrap=True)
        source.layout().addLayout(row(self.source_info))
        source.layout().addLayout(row(button("Изменить текст", self._edit_text)))
        layout.addWidget(source)

        paper = group("Бумага")
        self.paper_info = label("", "muted", wrap=True)
        paper.layout().addLayout(row(self.paper_info))
        paper.layout().addLayout(row(button("Настроить бумагу", self._edit_paper)))
        layout.addWidget(paper)

        handwriting = group("Почерк")
        self.profile_combo = combo(
            [(item.name, item.id) for item in self.library.profiles],
            self._on_profile_changed)
        handwriting.layout().addLayout(row(self.profile_combo))
        self.handwriting_info = label("", "muted", wrap=True)
        handwriting.layout().addLayout(row(self.handwriting_info))
        handwriting.layout().addLayout(row(button("Настроить почерк", self._edit_handwriting)))
        layout.addWidget(handwriting)

        seed = group("Случайность")
        self.seed_spin = spin(self.model.data.seed, 1, 999_999, 1, 0, "",
                              self._on_seed_changed, width=110)
        seed.layout().addLayout(row(QLabel("Сид:"), self.seed_spin))
        seed.layout().addLayout(row(button("Перегенерировать", self._reseed, "accent")))
        layout.addWidget(seed)

        animation = group("Ход пера")
        self.play_button = button("Старт", self._play, "accent")
        self.pause_button = button("Пауза", self._pause)
        self.step_button = button("Шаг", self._step)
        self.stop_button = button("Стоп", self._stop, "danger")
        animation.layout().addLayout(row(self.play_button, self.pause_button))
        animation.layout().addLayout(row(self.step_button, self.stop_button))
        self.speed_combo = combo(
            [("Медленно · 10 мм/с", 10.0), ("Обычно · 40 мм/с", 40.0),
             ("Быстро · 100 мм/с", 100.0), ("Очень быстро · 250 мм/с", 250.0)],
            self._on_speed_preset)
        self.speed_combo.blockSignals(True)
        self.speed_combo.setCurrentIndex(1)  # «Обычно · 40 мм/с» — как слайдер
        self.speed_combo.blockSignals(False)
        animation.layout().addLayout(row(QLabel("Скорость:"), self.speed_combo))
        # интерактивный слайдер скорости, синхронизирован со списком пресетов
        self.speed_slider = LabeledSlider("Скорость, мм/с", 5.0, 300.0, 40.0, 5.0,
                                          self._on_speed_slider, "{:.0f}")
        animation.layout().addWidget(self.speed_slider)
        animation.layout().addLayout(row(label("Прогресс воспроизведения", "muted")))
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        animation.layout().addLayout(row(self.progress))
        layout.addWidget(animation)

        info = group("Траектория")
        self.path_info = label("", "muted", wrap=True)
        info.layout().addLayout(row(self.path_info))
        layout.addWidget(info)

        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedWidth(320)
        return scroll

    def _build_view(self) -> QWidget:
        card = group("Страница")
        self.view = PageView()
        self.view.progress_changed.connect(self._on_progress)
        card.layout().addLayout(row(self.view), 1)
        return card

    # --- обновление -------------------------------------------------------
    def refresh(self) -> None:
        if self.view is None:  # ещё идёт построение интерфейса
            return
        profile = self.library.get(self.model.data.profile_id) or self.library.first()
        try:
            page = render_page(self.model.data.text, self.model.data.paper, profile,
                               seed=self.model.data.seed)
        except Exception as exc:  # не роняем интерфейс из-за битого профиля
            self.path_info.setText(f"⚠ Не удалось построить страницу: {exc}")
            return
        self.page = page
        self.view.set_page(page)
        self.view.set_speed(self.speed_slider.value())
        self._refresh_info()
        self._refresh_profile_combo()

    def _refresh_profile_combo(self) -> None:
        self.profile_combo.blockSignals(True)
        self.profile_combo.clear()
        for item in self.library.profiles:
            self.profile_combo.addItem(item.name, item.id)
        for index in range(self.profile_combo.count()):
            if self.profile_combo.itemData(index) == self.model.data.profile_id:
                self.profile_combo.setCurrentIndex(index)
                break
        self.profile_combo.blockSignals(False)

    def _refresh_info(self) -> None:
        data = self.model.data
        chars = len(data.text)
        self.source_info.setText(f"«{data.title}»\nсимволов: {chars}")

        paper = data.paper
        sheet_width, sheet_height = paper.sheet_size()
        work = paper.work_rect()
        self.paper_info.setText(
            f"{paper.rotation_label}\n"
            f"На столе: {sheet_width:g}×{sheet_height:g} мм\n"
            f"Рабочая область: {work.width:g}×{work.height:g} мм"
        )

        profile = self.library.get(data.profile_id)
        if profile:
            errors = profile.validate()
            self.handwriting_info.setText(
                f"{profile.name}\nразмер: {profile.size_mm:g} мм · "
                f"интервал: {profile.line_spacing:g}"
                + ("\n⚠ " + "; ".join(errors) if errors else "")
            )

        if self.page:
            length = sum(math.hypot(b[0] - a[0], b[1] - a[1])
                         for stroke in self.page.strokes_bed
                         for a, b in zip(stroke, stroke[1:]))
            fits = self.page.fits_work_area(self.work_width_mm, self.work_height_mm)
            self.path_info.setText(
                f"Штрихов: {len(self.page.strokes_bed)}\n"
                f"Длина пути: {length:.0f} мм\n"
                + ("✓ Помещается в поле станка" if fits
                   else f"⚠ Лист больше поля {self.work_width_mm:g}×{self.work_height_mm:g} мм")
            )

    # --- анимация ---------------------------------------------------------
    def _play(self) -> None:
        self.view.play()

    def _pause(self) -> None:
        self.view.toggle()
        self.pause_button.setText("Пауза" if self.view.is_playing else "Продолжить")

    def _step(self) -> None:
        self.view.step()

    def _stop(self) -> None:
        self.view.stop()
        self.pause_button.setText("Пауза")

    def _on_speed_preset(self, _index: int) -> None:
        value = float(self.speed_combo.currentData())
        self.speed_slider.set_value(value)  # вызовет _on_speed_slider
        if self.view is not None:
            self.view.set_speed(value)

    def _on_speed_slider(self, value: float) -> None:
        if self.view is not None:
            self.view.set_speed(value)
        # подсвечиваем пресет, если значение на него попало
        for index in range(self.speed_combo.count()):
            if abs(float(self.speed_combo.itemData(index)) - value) < 1e-6:
                self.speed_combo.blockSignals(True)
                self.speed_combo.setCurrentIndex(index)
                self.speed_combo.blockSignals(False)
                break

    def _on_progress(self, fraction: float) -> None:
        self.progress.setValue(int(round(fraction * 100)))
        if not self.view.is_playing and self.view.progress >= 1.0:
            self.pause_button.setText("Пауза")

    # --- переключение разделов --------------------------------------------
    def _edit_text(self) -> None:
        if self.on_edit_text:
            self.on_edit_text()

    def _edit_paper(self) -> None:
        if self.on_edit_paper:
            self.on_edit_paper()

    def _edit_handwriting(self) -> None:
        if self.on_edit_handwriting:
            self.on_edit_handwriting()

    def _on_profile_changed(self, _index: int) -> None:
        self.model.set_profile_id(self.profile_combo.currentData())

    def _on_seed_changed(self, value: float) -> None:
        self.model.set_seed(int(value))

    def _reseed(self) -> None:
        self.seed_spin.setValue(self.model.reseed())
