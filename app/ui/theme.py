"""Тёмная тема: цвета и стили всего приложения в одном месте."""
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

BG = "#121214"
SIDEBAR = "#0c0c0e"
CARD = "#1b1b1f"
FIELD = "#232328"
BORDER = "#2e2e35"
TEXT = "#ececee"
MUTED = "#8e8e99"
ACCENT = "#e8934a"
ACCENT_HOVER = "#f3a45e"
DANGER = "#e06459"
OK = "#6fbf8a"

STYLE = f"""
QWidget {{ color: {TEXT}; font-size: 13px; }}
QMainWindow, QWidget#page {{ background: {BG}; }}
QWidget#sidebar {{ background: {SIDEBAR}; border-right: 1px solid {BORDER}; }}
QLabel#brand {{ font-size: 17px; font-weight: 700; padding: 4px 8px; }}
QLabel#title {{ font-size: 23px; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#cardTitle {{ font-size: 14px; font-weight: 600; }}
QLabel#badge {{ color: {ACCENT}; border: 1px solid #5a4030; border-radius: 9px;
    padding: 2px 9px; font-size: 11px; }}
QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}
QPushButton {{ background: {FIELD}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 8px 14px; }}
QPushButton:hover {{ border-color: #4a4a55; background: #2b2b31; }}
QPushButton:disabled {{ color: #5d5d66; background: #1f1f23; }}
QPushButton#accent {{ background: {ACCENT}; border-color: {ACCENT}; color: #1a1008; font-weight: 700; }}
QPushButton#accent:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#accent:disabled {{ background: #4a3626; border-color: #4a3626; color: #8d7a69; }}
QPushButton#danger:enabled {{ color: {DANGER}; border-color: #5c332f; }}
QPushButton#nav {{ background: transparent; border: none; text-align: left;
    padding: 10px 14px; color: {MUTED}; }}
QPushButton#nav:hover {{ background: {CARD}; color: {TEXT}; }}
QPushButton#nav:checked {{ background: {FIELD}; color: {ACCENT}; font-weight: 600; }}
QComboBox, QPlainTextEdit, QListWidget {{ background: {FIELD}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 6px 10px; }}
QComboBox QAbstractItemView {{ background: {FIELD}; selection-background-color: #3a3a42; }}
QPlainTextEdit#log {{ background: {SIDEBAR}; font-family: Consolas, "DejaVu Sans Mono", monospace;
    font-size: 12px; }}
QProgressBar {{ background: {FIELD}; border: none; border-radius: 4px; max-height: 8px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0; }}
QScrollBar::handle {{ background: #3d3d46; border-radius: 4px; min-height: 30px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QStatusBar {{ background: {SIDEBAR}; color: {MUTED}; }}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    font = QFont()
    font.setFamilies(["Segoe UI", "Inter", "DejaVu Sans"])
    app.setFont(font)
    palette = QPalette()
    for role, color in (
        (QPalette.Window, BG), (QPalette.Base, FIELD), (QPalette.Button, FIELD),
        (QPalette.Text, TEXT), (QPalette.WindowText, TEXT), (QPalette.ButtonText, TEXT),
        (QPalette.Highlight, ACCENT), (QPalette.HighlightedText, "#1a1008"),
        (QPalette.PlaceholderText, MUTED),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
