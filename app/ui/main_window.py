from PySide6.QtWidgets import (QButtonGroup, QHBoxLayout, QMainWindow, QStackedWidget,
                               QVBoxLayout, QWidget)

from app.config.plotter_config import PlotterConfig
from app.core.handwriting import HandwritingLibrary
from app.core.project import ProjectModel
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
        self.resize(1320, 820)
        self.setMinimumSize(1040, 660)

        self.library = HandwritingLibrary()
        library_warning = self.library.load()
        self.model = ProjectModel()
        project_warning = self.model.load()

        work_width = config.motion.work_width_mm
        work_height = config.motion.work_height_mm

        self.print_page = PrintPage(config, config_warning)
        self.editor_page = EditorPage(self.model)
        self.paper_page = PaperPage(self.model, work_width, work_height)
        self.handwriting_page = HandwritingPage(self.library, self.model)
        self.preview_page = PreviewPage(self.model, self.library, work_width, work_height)

        pages = [
            ("Документы", DocumentsPage(self.model)),
            ("Редактор", self.editor_page),
            ("Почерки", self.handwriting_page),
            ("Бумага", self.paper_page),
            ("Предпросмотр", self.preview_page),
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

        # связи между разделами
        self.editor_page.on_show_preview = lambda: self.show_page(4)
        self.documents_page = self.stack.widget(0)
        self.documents_page.on_edit_text = lambda: self.show_page(1)
        self.preview_page.on_edit_text = lambda: self.show_page(1)
        self.preview_page.on_edit_paper = lambda: self.show_page(3)
        self.preview_page.on_edit_handwriting = lambda: self.show_page(2)

        for warning in (library_warning, project_warning):
            if warning:
                self.statusBar().showMessage(warning, 8000)

    def show_page(self, index: int) -> None:
        self.nav_group.button(index).setChecked(True)
        self.stack.setCurrentIndex(index)

    def closeEvent(self, event) -> None:
        self.editor_page.flush()
        self.paper_page.flush()
        self.handwriting_page.flush()
        self.library.save()
        self.model.save()
        self.print_page.shutdown()
        super().closeEvent(event)
