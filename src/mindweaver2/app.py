"""Punto de entrada: arma la app, muestra la splash y abre la ventana principal."""

from __future__ import annotations

import ctypes
import os
import sys

from PySide6.QtWidgets import QApplication

from mindweaver2 import __version__
from mindweaver2.core.almacen import crear_configuracion, crear_sesion
from mindweaver2.core.logger import log_error, log_info
from mindweaver2.ui.iconos import icono_app
from mindweaver2.ui.splash import SplashMindWeaver
from mindweaver2.ui.temas import obtener_tema
from mindweaver2.ui.ventana_principal import VentanaPrincipal


def _identificar_en_windows() -> None:
    """Hace que la barra de tareas de Windows muestre el ícono de MindWeaver y no el de Python."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("elulikk.MindWeaver2")
    except (OSError, AttributeError) as error:
        log_error(f"No se pudo fijar el AppUserModelID: {error}")


def main(argv: list[str] | None = None) -> int:
    argumentos = list(sys.argv if argv is None else argv)
    _identificar_en_windows()
    app = QApplication(argumentos)
    app.setApplicationName("MindWeaver 2")
    app.setApplicationVersion(__version__)
    app.setWindowIcon(icono_app())
    log_info(f"Inicio de MindWeaver 2 v{__version__}")

    config = crear_configuracion()
    ventana = VentanaPrincipal(config, crear_sesion())
    if "--sin-splash" in argumentos:
        ventana.mostrar()
    else:
        splash = SplashMindWeaver(__version__, obtener_tema(config.obtener("tema")))
        splash.show()
        splash.terminar(ventana.mostrar)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
