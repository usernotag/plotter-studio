"""Раздел «Печать»: подключение, ручное управление, тестовый прогон и лог."""
from datetime import datetime

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QPlainTextEdit, QProgressBar,
                               QScrollArea, QVBoxLayout, QWidget)

from app.config.plotter_config import PlotterConfig, load_config
from app.core.test_figure import build_test_figure
from app.paths import config_path
from app.plotter.commands import CommandBuilder
from app.plotter.runner import JobRunner
from app.plotter.simulator import SimulatorTransport
from app.ui.job_worker import JobWorker
from app.ui.pages.base import Page
from app.ui.widgets.bed_view import BedView
from app.ui.widgets.common import Card, button, label, row


class PrintPage(Page):
    def __init__(self, config: PlotterConfig, config_warning: str | None = None):
        super().__init__("Печать", "Режим симуляции: команды пишутся в лог, в порт ничего не уходит.",
                         "Dry-run")
        self.config = config
        self.builder = CommandBuilder(config)
        self.transport = SimulatorTransport()
        self.worker: JobWorker | None = None
        self.config_ok = config_warning is None

        columns = QHBoxLayout()
        columns.setSpacing(14)
        columns.addWidget(self._build_controls())

        bed_card = Card("Рабочее поле")
        self.bed = BedView(config.motion.work_width_mm, config.motion.work_height_mm)
        bed_card.add(self.bed, 1)
        columns.addWidget(bed_card, 1)

        log_card = Card("Лог команд")
        self.log_view = QPlainTextEdit()
        self.log_view.setObjectName("log")
        self.log_view.setReadOnly(True)
        self.log_view.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.log_view.setMaximumBlockCount(5000)
        log_card.add(self.log_view, 1)
        log_card.add(row(button("Очистить", self.log_view.clear)))
        columns.addWidget(log_card, 1)
        self.root.addLayout(columns, 1)

        self.log("Приложение запущено. Реальный станок не используется.")
        if config_warning:
            self.log(f"ОШИБКА КОНФИГА: {config_warning}")
        if not config.verified:
            self.log("Параметры станка не проверены (verified = false).")
        self._show_config()
        self._refresh()

    def _build_controls(self) -> QScrollArea:
        panel = QWidget()
        panel.setObjectName("page")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 10, 0)
        layout.setSpacing(12)

        connection = Card("Подключение")
        self.mode = QComboBox()
        self.mode.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.mode.addItem("Симуляция (без плоттера)")
        self.mode.addItem("COM-порт — в следующих частях")
        self.mode.model().item(1).setEnabled(False)
        connection.add(self.mode)
        self.status = label("")
        connection.add(self.status)
        self.connect_button = connection.add(button("Подключить", self.toggle_connection, "accent"))
        layout.addWidget(connection)

        manual = Card("Ручное управление")
        self.home_button = button("Домой", self.go_home)
        self.zero_button = button("Задать ноль", self.set_origin)
        self.up_button = button("Перо вверх", lambda: self.start([self.builder.pen_up()]))
        self.down_button = button("Перо вниз", lambda: self.start([self.builder.pen_down()]))
        manual.add(row(self.home_button, self.zero_button))
        manual.add(row(self.up_button, self.down_button))
        layout.addWidget(manual)

        job = Card("Тестовый запуск")
        self.speed = QComboBox()
        for text, factor in (("Реальная скорость", 1.0), ("Ускорение ×10", 10.0), ("Мгновенно", 0.0)):
            self.speed.addItem(text, factor)
        self.speed.setCurrentIndex(1)
        job.add(self.speed)
        self.run_button = job.add(button("Запустить тест", self.run_test, "accent"))
        self.pause_button = button("Пауза", self.toggle_pause)
        self.stop_button = button("Стоп", self.stop_job, "danger")
        job.add(row(self.pause_button, self.stop_button))
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        job.add(self.progress)
        layout.addWidget(job)

        settings = Card("Настройки станка")
        self.config_info = settings.add(label("", "muted", wrap=True))
        settings.add(button("Открыть plotter.json", self.open_config))
        self.reload_button = settings.add(button("Перечитать настройки", self.reload_config))
        layout.addWidget(settings)
        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedWidth(300)
        return scroll

    # --- состояние ---------------------------------------------------------
    @property
    def busy(self) -> bool:
        return self.worker is not None

    def _refresh(self) -> None:
        connected = self.transport.is_connected
        idle = connected and not self.busy
        for widget in (self.home_button, self.zero_button, self.up_button,
                       self.down_button, self.run_button):
            widget.setEnabled(idle)
        self.pause_button.setEnabled(self.busy)
        self.stop_button.setEnabled(self.busy)
        if not self.busy:
            self.pause_button.setText("Пауза")
        self.connect_button.setEnabled(not self.busy and (connected or self.config_ok))
        self.connect_button.setText("Отключить" if connected else "Подключить")
        self.reload_button.setEnabled(not connected)
        self.speed.setEnabled(not self.busy)
        self.status.setText("● Симулятор подключён" if connected else "○ Не подключено")

    def _show_config(self) -> None:
        c = self.config
        state = "проверены" if c.verified else "НЕ ПРОВЕРЕНЫ"
        self.config_info.setText(
            f"Параметры: {state}\n"
            f"Поле: {c.motion.work_width_mm:g}×{c.motion.work_height_mm:g} мм\n"
            f"Порт: {c.serial.port}, {c.serial.baudrate} бод\n"
            f"Перо: {c.pen.mode}, {c.pen.up_value:g} / {c.pen.down_value:g}"
        )

    def log(self, text: str) -> None:
        self.log_view.appendPlainText(f"{datetime.now():%H:%M:%S}  {text}")

    # --- действия ----------------------------------------------------------
    def toggle_connection(self) -> None:
        if self.transport.is_connected:
            self.transport.disconnect()
            self.log("Отключено.")
        else:
            self.transport.connect()
            self.log("Симулятор подключён.")
        self._refresh()

    def go_home(self) -> None:
        self.bed.set_plan(None)
        self.start(self.builder.home())

    def set_origin(self) -> None:
        self.bed.set_plan(None)
        self.start([self.builder.set_origin()])

    def run_test(self) -> None:
        figure = build_test_figure()
        try:
            commands = self.builder.job(figure, start=self.bed.position)
        except ValueError as exc:
            self.log(f"ОШИБКА: {exc}")
            return
        self.bed.set_plan(figure)
        self.log(f"Старт: «{figure.name}», команд: {len(commands)}")
        self.start(commands)

    def start(self, commands: list) -> None:
        if self.busy or not self.transport.is_connected:
            return
        self.transport.speed_factor = self.speed.currentData()
        runner = JobRunner(self.transport, self.builder.pen_up())
        self.worker = JobWorker(runner, commands, self)
        self.worker.step.connect(self._on_step)
        self.worker.paused.connect(self._on_paused)
        self.worker.completed.connect(self._on_completed)
        self.worker.failed.connect(lambda error: self.log(f"ОШИБКА: {error}"))
        self.worker.finished.connect(self._on_thread_finished)
        self.progress.setValue(0)
        self._refresh()
        self.worker.start()

    def toggle_pause(self) -> None:
        if not self.worker:
            return
        if self.pause_button.text() == "Пауза":
            self.worker.runner.pause()
            self.pause_button.setText("Продолжить")
        else:
            self.worker.runner.resume()
            self.pause_button.setText("Пауза")

    def stop_job(self) -> None:
        if self.worker:
            self.log("Запрошена остановка…")
            self.worker.runner.stop()

    def shutdown(self) -> None:
        """Корректно завершает задание перед закрытием окна."""
        if self.worker:
            self.worker.runner.stop()
            self.worker.wait()
        self.transport.disconnect()

    def open_config(self) -> None:
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(config_path()))):
            self.log(f"Откройте файл вручную: {config_path()}")

    def reload_config(self) -> None:
        config, warning = load_config()
        self.config_ok = warning is None
        if warning:
            self.log(f"ОШИБКА КОНФИГА: {warning}")
        else:
            self.config = config
            self.builder = CommandBuilder(config)
            self.bed.set_size(config.motion.work_width_mm, config.motion.work_height_mm)
            self._show_config()
            self.log("Настройки перечитаны.")
        self._refresh()

    # --- сигналы потока ----------------------------------------------------
    def _on_step(self, done: int, total: int, command, response: str) -> None:
        self.bed.apply(command)
        self.progress.setMaximum(total)
        self.progress.setValue(done)
        self.log(f"→ {command.line:<22} {response}  ; {command.comment}")
        self.log_view.horizontalScrollBar().setValue(0)

    def _on_paused(self, paused: bool) -> None:
        self.log("Пауза." if paused else "Продолжаем.")

    def _on_completed(self, fully: bool) -> None:
        self.log("Готово." if fully else "Остановлено, перо поднято.")

    def _on_thread_finished(self) -> None:
        self.worker.deleteLater()
        self.worker = None
        self._refresh()
