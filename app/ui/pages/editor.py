from PySide6.QtWidgets import QPlainTextEdit

from app.ui.pages.base import Page
from app.ui.widgets.common import Card


class EditorPage(Page):
    def __init__(self):
        super().__init__("Редактор", "Набор и правка текста перед превращением в почерк.",
                         "Следующие части")
        card = Card("Текст")
        editor = QPlainTextEdit()
        editor.setReadOnly(True)
        editor.setPlaceholderText("Здесь появится редактор документа.")
        card.add(editor, 1)
        self.root.addWidget(card, 1)
