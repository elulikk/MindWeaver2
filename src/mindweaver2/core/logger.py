"""Log central de MindWeaver 2. Regla: nunca `except: pass`; siempre registrar acá."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from mindweaver2.core.rutas import carpeta_usuario

_logger: logging.Logger | None = None


def obtener_logger() -> logging.Logger:
    global _logger
    if _logger is None:
        _logger = logging.getLogger("mindweaver2")
        _logger.setLevel(logging.INFO)
        try:
            manejador: logging.Handler = RotatingFileHandler(
                carpeta_usuario() / "mindweaver2.log",
                maxBytes=1_000_000,
                backupCount=3,
                encoding="utf-8",
            )
        except OSError:
            manejador = logging.StreamHandler()
        manejador.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        _logger.addHandler(manejador)
    return _logger


def log_info(mensaje: str) -> None:
    obtener_logger().info(mensaje)


def log_error(mensaje: str, con_traza: bool = False) -> None:
    obtener_logger().error(mensaje, exc_info=con_traza)
