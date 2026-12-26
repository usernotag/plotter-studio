from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QGroupBox,
                               QHBoxLayout, QLabel, QPushButton, QRadioButton, QSlider,
                               QVBoxLayout, QWidget)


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


def combo(items, on_change=None, current: int = 0) -> QComboBox:
    """items: список строк или список пар (текст, данные)."""
    widget = QComboBox()
    widget.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    for item in items:
        if isinstance(item, tuple):
            widget.addItem(item[0], item[1])
        else:
            widget.addItem(item)
    widget.setCurrentIndex(max(0, min(current, widget.count() - 1)))
    if on_change:
        widget.currentIndexChanged.connect(lambda index: on_change(index))
    return widget


def spin(value: float = 0.0, minimum: float = 0.0, maximum: float = 100.0,
         step: float = 1.0, decimals: int = 1, suffix: str = "",
         on_change=None, width: int = 90) -> QDoubleSpinBox:
    widget = QDoubleSpinBox()
    widget.setRange(minimum, maximum)
    widget.setSingleStep(step)
    widget.setDecimals(decimals)
    if suffix:
        widget.setSuffix(suffix)
    widget.setValue(value)
    widget.setFixedWidth(width)
    if on_change:
        widget.valueChanged.connect(lambda v: on_change(float(v)))
    return widget


class LabeledSpin(QWidget):
    def __init__(self, text: str, value: float, minimum: float, maximum: float,
                 step: float = 1.0, decimals: int = 1, suffix: str = "",
                 on_change=None):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        caption = label(text)
        caption.setMinimumWidth(86)
        layout.addWidget(caption)
        self.spin = spin(value, minimum, maximum, step, decimals, suffix, on_change)
        layout.addWidget(self.spin, 1)

    def value(self) -> float:
        return self.spin.value()

    def set_value(self, value: float) -> None:
        self.spin.setValue(value)

    def set_enabled(self, enabled: bool) -> None:
        self.spin.setEnabled(enabled)


class LabeledSlider(QWidget):
    def __init__(self, text: str, minimum: float, maximum: float, value: float,
                 step: float = 1.0, on_change=None, fmt: str = "{:g}"):
        super().__init__()
        self.setMinimumWidth(180)
        self.step = step
        self.fmt = fmt
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        header = QHBoxLayout()
        header.addWidget(label(text))
        self.value_label = label(fmt.format(value), "value")
        header.addStretch()
        header.addWidget(self.value_label)
        layout.addLayout(header)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(int(round(minimum / step)), int(round(maximum / step)))
        self.slider.setValue(int(round(value / step)))
        self.slider.setSingleStep(1)

        def changed(raw: int) -> None:
            real = raw * step
            self.value_label.setText(fmt.format(real))
            if on_change:
                on_change(real)

        self.slider.valueChanged.connect(changed)
        layout.addWidget(self.slider)

    def value(self) -> float:
        return self.slider.value() * self.step

    def set_value(self, value: float) -> None:
        self.slider.setValue(int(round(value / self.step)))


def labeled_spin(text: str, value: float, minimum: float, maximum: float,
                 step: float = 1.0, decimals: int = 1, suffix: str = "",
                 on_change=None) -> LabeledSpin:
    return LabeledSpin(text, value, minimum, maximum, step, decimals, suffix, on_change)


def labeled_slider(text: str, minimum: float, maximum: float, value: float,
                   step: float = 1.0, on_change=None, fmt: str = "{:g}") -> LabeledSlider:
    return LabeledSlider(text, minimum, maximum, value, step, on_change, fmt)


def group(title: str) -> QGroupBox:
    widget = QGroupBox(title)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(12, 12, 12, 12)
    layout.setSpacing(8)
    return widget


def check(text: str, checked: bool = False, on_toggle=None) -> QCheckBox:
    widget = QCheckBox(text)
    widget.setChecked(checked)
    if on_toggle:
        widget.toggled.connect(lambda value: on_toggle(bool(value)))
    return widget


def radio(text: str, on_click=None) -> QRadioButton:
    widget = QRadioButton(text)
    if on_click:
        widget.toggled.connect(lambda checked: on_click(bool(checked)))
    return widget


def hline() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setObjectName("hline")
    return line
