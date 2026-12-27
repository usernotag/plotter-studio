"""Раздел «Документы»: сводка текущего документа и переход в редактор."""
from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout

from app.core.project import ProjectModel
from app.ui.pages.base import Page
from app.ui.widgets.common import Card, button, label, row


class DocumentsPage(Page):
    def __init__(self, model: ProjectModel):
        super().__init__("Документы", "Ваши тексты для письма. Хранятся только на этом компьютере.",
                         "Часть 2")
        self.model = model
        self.on_edit_text = None

        card = Card("Текущий документ")
        self.info = label("", "muted", wrap=True)
        card.add(self.info)
        actions = row(button("Открыть в редакторе", self._open_editor, "accent"))
        actions.addStretch()
        card.add(actions)
        card.body.addStretch()

        layout = QHBoxLayout()
        layout.addWidget(card)
        self.root.addLayout(layout, 1)

        self.model.subscribe(self._refresh)
        self._refresh()

    def _refresh(self) -> None:
        data = self.model.data
        chars = len(data.text)
        words = len(data.text.split())
        lines = data.text.count("\n") + 1 if data.text else 0
        self.info.setText(
            f"«{data.title}»\n"
            f"символов: {chars} · слов: {words} · строк: {lines}\n\n"
            "Файл: user_data/project.json\n"
            "Мультидокументная библиотека планируется в следующей части."
        )

    def _open_editor(self) -> None:
        if self.on_edit_text:
            self.on_edit_text()
