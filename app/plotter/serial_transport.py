"""Реальный COM/USB-порт — НАМЕРЕННО не реализован в Части 1."""
from app.config.plotter_config import SerialSettings
from app.plotter.commands import Command
from app.plotter.transport import Transport


class SerialTransport(Transport):
    name = "COM-порт"

    def __init__(self, settings: SerialSettings):
        self.settings = settings

    @property
    def is_connected(self) -> bool:
        return False

    def connect(self) -> None:
        # TODO [PLOTTER_CONFIG]: сюда нужно подставить точные данные после проверки плоттера
        # (port, baudrate, протокол ответов). Реализация — через pyserial.
        raise NotImplementedError("Отправка по COM-порту появится в следующих частях")

    def disconnect(self) -> None:
        pass

    def send(self, command: Command) -> str:
        raise NotImplementedError("Отправка по COM-порту появится в следующих частях")
