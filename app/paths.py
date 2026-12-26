"""Пути приложения. Всё хранится локально, рядом с программой (portable)."""
import sys
from pathlib import Path


def base_dir() -> Path:
    if getattr(sys, "frozen", False):  # собранный .exe (PyInstaller)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def user_data_dir() -> Path:
    path = base_dir() / "user_data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    return user_data_dir() / "plotter.json"
