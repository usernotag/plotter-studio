from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from app.ui.widgets.common import Card, label


class Page(QWidget):
    def __init__(self, title: str, subtitle: str, badge: str = ""):
        super().__init__()
        self.setObjectName("page")
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(24, 20, 24, 20)
        self.root.setSpacing(14)
        header = QHBoxLayout()
        header.addWidget(label(title, "title"))
        header.addStretch()
        if badge:
            header.addWidget(label(badge, "badge"))
        self.root.addLayout(header)
        self.root.addWidget(label(subtitle, "muted", wrap=True))


def info_card(title: str, text: str) -> Card:
    card = Card(title)
    card.add(label(text, "muted", wrap=True))
    card.body.addStretch()
    return card
