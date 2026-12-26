"""Выполнение списка команд с паузой и остановкой. Не зависит от Qt."""
from __future__ import annotations

import threading
from typing import Callable

from app.plotter.commands import Command
from app.plotter.transport import Transport


class JobRunner:
    def __init__(self, transport: Transport, pen_up: Command):
        self.transport = transport
        self.pen_up = pen_up
        self._stop = threading.Event()
        self._resume = threading.Event()
        self._resume.set()

    def pause(self) -> None:
        self._resume.clear()

    def resume(self) -> None:
        self._resume.set()

    def stop(self) -> None:
        self._stop.set()
        self._resume.set()

    def run(
        self,
        commands: list[Command],
        on_step: Callable[[int, int, Command, str], None],
        on_pause: Callable[[bool], None] = lambda paused: None,
    ) -> bool:
        """True — выполнено полностью, False — остановлено пользователем.

        Пауза и стоп срабатывают между командами. При паузе перо поднимается,
        чтобы не оставить кляксу, и опускается обратно при продолжении.
        """
        total = len(commands)
        pen_is_down = False
        last_down: Command | None = None
        done = 0

        def send(command: Command) -> None:
            response = self.transport.send(command)
            on_step(done, total, command, response)

        try:
            for command in commands:
                if not self._resume.is_set():
                    if pen_is_down:
                        send(self.pen_up)
                    on_pause(True)
                    self._resume.wait()
                    on_pause(False)
                    if pen_is_down and not self._stop.is_set() and last_down:
                        send(last_down)
                if self._stop.is_set():
                    send(self.pen_up)
                    return False
                done += 1
                send(command)
                if command.pen_down is not None:
                    pen_is_down = command.pen_down
                    if command.pen_down:
                        last_down = command
            return True
        except Exception:
            # Аварийно пробуем поднять перо, исходную ошибку не теряем
            try:
                self.transport.send(self.pen_up)
            except Exception:
                pass
            raise
