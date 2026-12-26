from PySide6.QtWidgets import QHBoxLayout

from app.ui.pages.base import Page
from app.ui.widgets.common import Card, button, label, row


class DocumentsPage(Page):
    def __init__(self):
        super().__init__("Документы", "Ваши тексты для письма. Хранятся только на этом компьютере.",
                         "Следующие части")
        card = Card("Список документов")
        card.add(label("Документов пока нет.", "muted"))
        actions = row(button("Новый документ", name="accent", enabled=False),
                      button("Открыть файл…", enabled=False))
        actions.addStretch()
        card.add(actions)
        card.body.addStretch()
        layout = QHBoxLayout()
        layout.addWidget(card)
        self.root.addLayout(layout, 1)
