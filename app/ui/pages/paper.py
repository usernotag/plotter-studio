from PySide6.QtWidgets import QHBoxLayout

from app.ui.pages.base import Page, info_card


class PaperPage(Page):
    def __init__(self):
        super().__init__("Бумага", "Форматы листа, поля и разметка.", "Часть 2")
        layout = QHBoxLayout()
        layout.addWidget(info_card("Формат", "A4, A5, тетрадный лист, свой размер."))
        layout.addWidget(info_card("Разметка", "Линейка, клетка, поля, положение листа на столе."))
        self.root.addLayout(layout, 1)
