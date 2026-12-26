from app.ui.pages.base import Page, info_card


class PreviewPage(Page):
    def __init__(self):
        super().__init__("Предпросмотр", "Как будет выглядеть страница до запуска печати.",
                         "Следующие части")
        self.root.addWidget(info_card(
            "Страница",
            "Здесь появится лист с текстом вашим почерком. Тестовую фигуру "
            "сейчас можно увидеть в разделе «Печать»."), 1)
