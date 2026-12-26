"""Dry-run: ничего не отправляет, только имитирует ответы и задержки."""
import time

from app.plotter.commands import Command
from app.plotter.transport import Transport


class SimulatorTransport(Transport):
    name = "Симуляция"

    def __init__(self, speed_factor: float = 10.0):
        self.speed_factor = speed_factor  # 0 — без задержек
        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect(self) -> None:
        self._connected = True

    def disconnect(self) -> None:
        self._connected = False

    def send(self, command: Command) -> str:
        if not self._connected:
            raise ConnectionError("Симулятор не подключён")
        if self.speed_factor > 0:
            time.sleep(command.duration_s / self.speed_factor)
        return "ok"
