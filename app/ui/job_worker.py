"""Qt-обёртка над JobRunner: задание выполняется вне потока интерфейса."""
from PySide6.QtCore import QThread, Signal

from app.plotter.runner import JobRunner


class JobWorker(QThread):
    step = Signal(int, int, object, str)
    paused = Signal(bool)
    completed = Signal(bool)
    failed = Signal(str)

    def __init__(self, runner: JobRunner, commands: list, parent=None):
        super().__init__(parent)
        self.runner = runner
        self.commands = commands

    def run(self) -> None:
        try:
            done = self.runner.run(self.commands, self.step.emit, self.paused.emit)
            self.completed.emit(done)
        except Exception as exc:  # ошибка связи не должна ронять приложение
            self.failed.emit(str(exc))
