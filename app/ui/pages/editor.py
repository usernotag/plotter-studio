"""Раздел «Редактор»: набор и правка текста перед превращением в почерк."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
                               QVBoxLayout, QWidget)

from app.core.project import ProjectModel
from app.ui.pages.base import Page
from app.ui.widgets.common import Card, button, label, row


class EditorPage(Page):
    def __init__(self, model: ProjectModel):
        super().__init__("Редактор", "Наберите текст — он появится в «Предпросмотре» "
                                      "выбранным почерком.", "Часть 2")
        self.model = model
        self.on_show_preview = None
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.timeout.connect(self._commit)

        toolbar = QHBoxLayout()
        toolbar.addWidget(label("Название:"))
        self.title_edit = QLineEdit()
        self.title_edit.setMaximumWidth(280)
        toolbar.addWidget(self.title_edit)
        toolbar.addStretch()
        self.stats = label("", "muted")
        toolbar.addWidget(self.stats)
        self.root.addLayout(toolbar)

        card = Card("Текст")
        self.text_edit = QPlainTextEdit()
        self.text_edit.setPlaceholderText("Введите текст для письма…")
        card.add(self.text_edit, 1)
        self.root.addWidget(card, 1)

        actions = row(
            button("Очистить", self.clear),
            button("Обновить предпросмотр", self._show_preview, "accent"),
        )
        actions.addStretch()
        self.root.addLayout(actions)

        self.title_edit.setText(self.model.data.title)
        self.text_edit.setPlainText(self.model.data.text)
        self._refresh_stats()

        self.title_edit.editingFinished.connect(self._on_title_changed)
        self.text_edit.textChanged.connect(self._on_text_changed)

    # --- состояние --------------------------------------------------------
    def _on_title_changed(self) -> None:
        self.model.set_title(self.title_edit.text().strip() or "Без названия")

    def _on_text_changed(self) -> None:
        self._refresh_stats()
        self._save_timer.start(300)

    def _commit(self) -> None:
        self.model.set_text(self.text_edit.toPlainText())

    def flush(self) -> None:
        if self._save_timer.isActive():
            self._save_timer.stop()
            self._commit()

    def clear(self) -> None:
        self.text_edit.clear()
        self._commit()

    def _refresh_stats(self) -> None:
        text = self.text_edit.toPlainText()
        chars, words = len(text), len(text.split())
        lines = text.count("\n") + 1 if text else 0
        self.stats.setText(f"символов: {chars} · слов: {words} · строк: {lines}")

    def _show_preview(self) -> None:
        self.flush()
        if self.on_show_preview:
            self.on_show_preview()
