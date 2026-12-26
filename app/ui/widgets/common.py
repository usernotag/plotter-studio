from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setWordWrap(wrap)
    return widget


def button(text: str, on_click=None, name: str = "", enabled: bool = True) -> QPushButton:
    widget = QPushButton(text)
    widget.setObjectName(name)
    widget.setEnabled(enabled)
    widget.setCursor(Qt.PointingHandCursor)
    if on_click:
        widget.clicked.connect(lambda _checked=False: on_click())
    return widget


class Card(QFrame):
    def __init__(self, title: str = "", badge: str = ""):
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(16, 14, 16, 16)
        self.body.setSpacing(10)
        if title:
            header = QHBoxLayout()
            header.addWidget(label(title, "cardTitle"))
            header.addStretch()
            if badge:
                header.addWidget(label(badge, "badge"))
            self.body.addLayout(header)

    def add(self, item, stretch: int = 0):
        if isinstance(item, QWidget):
            self.body.addWidget(item, stretch)
        else:
            self.body.addLayout(item, stretch)
        return item


def row(*widgets) -> QHBoxLayout:
    layout = QHBoxLayout()
    layout.setSpacing(8)
    for widget in widgets:
        layout.addWidget(widget)
    return layout
