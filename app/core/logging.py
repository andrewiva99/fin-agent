"""Настройка логирования приложения."""

from __future__ import annotations

import logging


def setup_logging(level: str = "INFO") -> None:
    """Базовая конфигурация корневого логгера."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
