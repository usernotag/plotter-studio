import sys

from PySide6.QtWidgets import QApplication

from app.config.plotter_config import load_config
from app.ui.main_window import MainWindow
from app.ui.theme import apply_theme


def run() -> int:
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName("Plotter Studio")
    apply_theme(qt_app)

    config, warning = load_config()
    window = MainWindow(config, warning)
    window.show()
    return qt_app.exec()
