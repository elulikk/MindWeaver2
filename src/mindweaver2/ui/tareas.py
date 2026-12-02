"""Tareas en segundo plano para no trabar la interfaz (red, git, pip)."""

from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QThread, Signal

from mindweaver2.core.logger import log_error


class TareaEnSegundoPlano(QThread):
    terminada = Signal(object)
    fallo = Signal(str)

    def __init__(self, funcion: Callable[[], Any], parent=None) -> None:
        super().__init__(parent)
        self._funcion = funcion

    def run(self) -> None:
        try:
            resultado = self._funcion()
        except Exception as error:  # noqa: BLE001 (se informa al usuario y queda en el log)
            log_error(f"Tarea en segundo plano falló: {error}", con_traza=True)
            self.fallo.emit(str(error))
        else:
            self.terminada.emit(resultado)
