from PySide6.QtWidgets import QHBoxLayout

from app.ui.pages.base import Page, info_card


class HandwritingPage(Page):
    def __init__(self):
        super().__init__("Почерки", "Наборы символов и параметры «живости» письма.", "Часть 2")
        layout = QHBoxLayout()
        layout.addWidget(info_card("Библиотека почерков", "Здесь будут ваши наборы букв."))
        layout.addWidget(info_card("Параметры", "Размер, наклон, интервалы, случайные отклонения."))
        self.root.addLayout(layout, 1)
