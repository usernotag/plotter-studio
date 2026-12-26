"""Интерфейс канала связи. Симулятор и COM-порт реализуют одно и то же."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.plotter.commands import Command


class Transport(ABC):
    name = "transport"

    @property
    @abstractmethod
    def is_connected(self) -> bool: ...

    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @abstractmethod
    def send(self, command: Command) -> str:
        """Отправляет команду, дожидается ответа и возвращает его."""
