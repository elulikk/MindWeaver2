"""Ventana sin marco: la barra de título va integrada en la línea de pestañas de la ribbon.

- Logo y nombre a la izquierda; buscador y botones minimizar / maximizar / cerrar a la derecha.
- Arrastrar desde la zona vacía de las pestañas o el logo mueve la ventana (con Aero Snap,
  porque usa el movimiento nativo del sistema). Doble clic maximiza / restaura.
- Los bordes (5 px) redimensionan cuando la ventana no está maximizada.
- Cursor: las flechas de redimensionar se ponen en la raíz y los widgets de adentro las heredan,
  así que al entrar a cualquier hijo directo se sacan (si no, con un movimiento rápido del mouse
  quedaban «pegadas» en toda la ventana).
"""

from __future__ import annotations

import ctypes
import os

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QPushButton, QWidget

from mindweaver2 import __version__
from mindweaver2.core.logger import log_error
from mindweaver2.ui.iconos import icono_titulo, pixmap_logo
from mindweaver2.ui.ribbon import Ribbon

MARGEN_REDIMENSION = 5


class MarcoVentana(QObject):
    def __init__(self, ventana: QMainWindow, raiz: QWidget, ribbon: Ribbon, extra_derecha: QWidget | None = None) -> None:
        super().__init__(ventana)
        self.ventana = ventana
        self.raiz = raiz
        self.ribbon = ribbon
        self._tokens: dict[str, str] = {"icono_titulo": "#dcdcdc", "fondo": "#14161a", "acento": "#00bcd4"}
        ventana.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowSystemMenuHint | Qt.WindowMinMaxButtonsHint)
        self._crear_esquina_izquierda()
        self._crear_esquina_derecha(extra_derecha)
        for widget in (ribbon, ribbon.tabBar(), self.esquina_logo):
            widget.installEventFilter(self)
        raiz.setMouseTracking(True)
        raiz.installEventFilter(self)
        self._hijos_raiz: set[QWidget] = set()
        self._cursor_de_borde = False
        self.vigilar_hijos()
        self.actualizar_estado()

    def vigilar_hijos(self) -> None:
        """Escucha el Enter de los hijos directos de la raíz para limpiar el cursor de borde."""
        for hijo in self.raiz.findChildren(QWidget, options=Qt.FindDirectChildrenOnly):
            if hijo not in self._hijos_raiz:
                hijo.installEventFilter(self)
                self._hijos_raiz.add(hijo)

    def _poner_cursor_de_borde(self, forma: Qt.CursorShape | None) -> None:
        if forma is None:
            if self._cursor_de_borde:
                self.raiz.unsetCursor()
                self._cursor_de_borde = False
        else:
            self.raiz.setCursor(forma)
            self._cursor_de_borde = True

    # --- armado ---
    def _crear_esquina_izquierda(self) -> None:
        self.esquina_logo = QWidget(self.ribbon)
        self.esquina_logo.setObjectName("esquinaLogo")
        self.esquina_logo.setToolTip("MindWeaver 2 · doble clic para maximizar / restaurar")
        fila = QHBoxLayout(self.esquina_logo)
        fila.setContentsMargins(10, 0, 14, 0)
        fila.setSpacing(6)
        self.logo = QLabel(self.esquina_logo)
        fila.addWidget(self.logo)
        titulo = QLabel("MindWeaver 2", self.esquina_logo)
        titulo.setObjectName("tituloApp")
        fila.addWidget(titulo)
        version = QLabel(f"v{__version__}", self.esquina_logo)
        version.setObjectName("tituloAppVersion")
        fila.addWidget(version)
        self.ribbon.setCornerWidget(self.esquina_logo, Qt.TopLeftCorner)

    def _crear_esquina_derecha(self, extra: QWidget | None) -> None:
        esquina = QWidget(self.ribbon)
        esquina.setObjectName("esquinaTitulo")
        fila = QHBoxLayout(esquina)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(0)
        if extra is not None:
            fila.addWidget(extra)
            fila.addSpacing(10)
        self.btn_min = self._boton("btnTituloMin", "Minimizar", self.ventana.showMinimized)
        self.btn_max = self._boton("btnTituloMax", "Maximizar", self.alternar_maximizado)
        self.btn_cerrar = self._boton("btnTituloCerrar", "Cerrar", self.ventana.close)
        for boton in (self.btn_min, self.btn_max, self.btn_cerrar):
            fila.addWidget(boton)
        self.ribbon.setCornerWidget(esquina, Qt.TopRightCorner)

    def _boton(self, nombre: str, ayuda: str, accion) -> QPushButton:
        boton = QPushButton()
        boton.setObjectName(nombre)
        boton.setToolTip(ayuda)
        boton.setFocusPolicy(Qt.NoFocus)
        boton.clicked.connect(accion)
        return boton

    # --- estado y tema ---
    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        self._tokens = tokens
        self.logo.setPixmap(pixmap_logo(18, tokens["acento"]))
        self.btn_min.setIcon(icono_titulo("min", tokens["icono_titulo"], tokens["fondo"]))
        self.btn_cerrar.setIcon(icono_titulo("cerrar", tokens["icono_titulo"], tokens["fondo"]))
        self.actualizar_estado()

    def actualizar_estado(self) -> None:
        maximizada = self.ventana.isMaximized()
        tipo = "restaurar" if maximizada else "max"
        self.btn_max.setIcon(icono_titulo(tipo, self._tokens["icono_titulo"], self._tokens["fondo"]))
        self.btn_max.setToolTip("Restaurar" if maximizada else "Maximizar")
        margen = 0 if maximizada else MARGEN_REDIMENSION
        self.raiz.layout().setContentsMargins(margen, margen, margen, margen)
        if maximizada:
            self._poner_cursor_de_borde(None)

    def alternar_maximizado(self) -> None:
        if self.ventana.isMaximized():
            self.ventana.showNormal()
        else:
            self.ventana.showMaximized()

    def aplicar_estilo_nativo(self) -> None:
        """En Windows: sombra de DWM y minimizar/restaurar desde la barra de tareas."""
        if os.name != "nt":
            return
        try:
            hwnd = int(self.ventana.winId())
            gwl_style, ws_minimizebox, ws_maximizebox = -16, 0x00020000, 0x00010000
            estilo = ctypes.windll.user32.GetWindowLongW(hwnd, gwl_style)
            ctypes.windll.user32.SetWindowLongW(hwnd, gwl_style, estilo | ws_minimizebox | ws_maximizebox)

            class Margenes(ctypes.Structure):
                _fields_ = [("izq", ctypes.c_int), ("der", ctypes.c_int), ("arr", ctypes.c_int), ("aba", ctypes.c_int)]

            ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(Margenes(1, 1, 1, 1)))
        except (OSError, AttributeError) as error:
            log_error(f"No se pudo aplicar el estilo nativo de Windows: {error}")

    # --- mover y redimensionar ---
    def _mover(self) -> None:
        manija = self.ventana.windowHandle()
        if manija is not None:
            manija.startSystemMove()

    def _bordes(self, posicion: QPoint) -> Qt.Edge | None:
        ancho, alto, m = self.raiz.width(), self.raiz.height(), MARGEN_REDIMENSION
        bordes = None
        for activo, borde in (
            (posicion.x() <= m, Qt.LeftEdge),
            (posicion.x() >= ancho - m, Qt.RightEdge),
            (posicion.y() <= m, Qt.TopEdge),
            (posicion.y() >= alto - m, Qt.BottomEdge),
        ):
            if activo:
                bordes = borde if bordes is None else bordes | borde
        return bordes

    @staticmethod
    def _cursor(bordes: Qt.Edge) -> Qt.CursorShape:
        izq_arr = (Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge)
        der_arr = (Qt.RightEdge | Qt.TopEdge, Qt.LeftEdge | Qt.BottomEdge)
        if bordes in izq_arr:
            return Qt.SizeFDiagCursor
        if bordes in der_arr:
            return Qt.SizeBDiagCursor
        if bordes in (Qt.LeftEdge, Qt.RightEdge):
            return Qt.SizeHorCursor
        return Qt.SizeVerCursor

    def eventFilter(self, objeto, evento) -> bool:  # noqa: N802 (API de Qt)
        try:
            return self._filtrar_evento(objeto, evento)
        except RuntimeError:
            # Al cerrar la app Qt puede borrar la ribbon antes que este filtro: no hay nada que hacer.
            return False

    def _filtrar_evento(self, objeto, evento) -> bool:
        tipo = evento.type()
        es_barra = objeto is self.ribbon.tabBar() or objeto is self.ribbon or objeto is self.esquina_logo
        if es_barra and tipo in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            if evento.button() != Qt.LeftButton:
                return False
            if objeto is self.ribbon.tabBar() and self.ribbon.tabBar().tabAt(evento.position().toPoint()) >= 0:
                return False
            if objeto is self.ribbon and evento.position().y() > self.ribbon.tabBar().height():
                return False
            if tipo == QEvent.MouseButtonDblClick:
                self.alternar_maximizado()
            else:
                self._mover()
            return True
        if objeto in self._hijos_raiz and tipo == QEvent.Enter:
            self._poner_cursor_de_borde(None)
            return False
        if objeto is self.raiz and not self.ventana.isMaximized():
            if tipo == QEvent.MouseMove:
                bordes = self._bordes(evento.position().toPoint())
                self._poner_cursor_de_borde(None if bordes is None else self._cursor(bordes))
            elif tipo == QEvent.MouseButtonPress and evento.button() == Qt.LeftButton:
                bordes = self._bordes(evento.position().toPoint())
                manija = self.ventana.windowHandle()
                if bordes is not None and manija is not None:
                    manija.startSystemResize(bordes)
                    return True
            elif tipo == QEvent.Leave:
                self._poner_cursor_de_borde(None)
        return False
