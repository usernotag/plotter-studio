from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QMainWindow, QStackedWidget,
                               QVBoxLayout, QWidget)

from app.config.plotter_config import PlotterConfig
from app.ui.pages.documents import DocumentsPage
from app.ui.pages.editor import EditorPage
from app.ui.pages.handwriting import HandwritingPage
from app.ui.pages.paper import PaperPage
from app.ui.pages.preview import PreviewPage
from app.ui.pages.print_page import PrintPage
from app.ui.widgets.common import button, label


class MainWindow(QMainWindow):
    def __init__(self, config: PlotterConfig, config_warning: str | None = None):
        super().__init__()
        self.setWindowTitle("Plotter Studio")
        self.resize(1200, 760)
        self.setMinimumSize(1000, 640)

        self.print_page = PrintPage(config, config_warning)
        pages = [
            ("Документы", DocumentsPage()),
            ("Редактор", EditorPage()),
            ("Почерки", HandwritingPage()),
            ("Бумага", PaperPage()),
            ("Предпросмотр", PreviewPage()),
            ("Печать", self.print_page),
        ]

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(12, 18, 12, 14)
        nav.setSpacing(4)
        nav.addWidget(label("✒ Plotter Studio", "brand"))
        nav.addSpacing(14)

        self.stack = QStackedWidget()
        self.nav_group = QButtonGroup(self)
        for index, (title, page) in enumerate(pages):
            self.stack.addWidget(page)
            item = button(title, name="nav")
            item.setCheckable(True)
            self.nav_group.addButton(item, index)
            nav.addWidget(item)
        nav.addStretch()
        nav.addWidget(label("Локально · без облаков", "muted"))
        self.nav_group.idClicked.connect(self.stack.setCurrentIndex)
        self.nav_group.button(0).setChecked(True)

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)

    def closeEvent(self, event) -> None:
        self.print_page.shutdown()
        super().closeEvent(event)
