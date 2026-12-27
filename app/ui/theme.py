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
QLabel#danger {{ color: {DANGER}; }}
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
QLabel#value {{ color: {MUTED}; font-size: 12px; min-width: 42px; text-align: right; }}
QFrame#hline {{ color: {BORDER}; max-height: 1px; }}
QGroupBox {{ background: transparent; border: 1px solid {BORDER}; border-radius: 10px;
    margin-top: 12px; padding-top: 10px; }}
QGroupBox::title {{ color: {MUTED}; subcontrol-origin: margin; left: 10px; padding: 0 4px; }}
QDoubleSpinBox, QSpinBox, QLineEdit {{ background: {FIELD}; border: 1px solid {BORDER};
    border-radius: 8px; padding: 5px 8px; }}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QSpinBox::up-button, QSpinBox::down-button {{ width: 14px; border: none; background: #2c2c33; }}
QSlider::groove:horizontal {{ height: 6px; background: {FIELD}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {ACCENT}; width: 14px; height: 14px;
    margin: -4px 0; border-radius: 7px; }}
QSlider::sub-page:horizontal {{ background: #3a3a42; border-radius: 3px; }}
QCheckBox, QRadioButton {{ spacing: 8px; }}
QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px;
    border: 1px solid {BORDER}; border-radius: 4px; background: {FIELD}; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background: {ACCENT}; border: 1px solid {ACCENT}; }}
QListWidget::item {{ padding: 4px 6px; }}
QListWidget::item:selected {{ background: #3a3a42; color: {TEXT}; }}
QListWidget::item:hover {{ background: #2b2b31; }}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; }}
QTabBar::tab {{ background: {FIELD}; border: 1px solid {BORDER}; padding: 6px 12px;
    border-radius: 8px; margin-right: 4px; color: {MUTED}; }}
QTabBar::tab:selected {{ background: #3a3a42; color: {ACCENT}; }}
QToolTip {{ background: {FIELD}; color: {TEXT}; border: 1px solid {BORDER}; }}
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
