"""Pestañas de mapas (área de trabajo), al estilo de las pestañas de módulos de Magneto.

Calidad de vida:
- Ctrl+N nuevo mapa, Ctrl+W o clic del medio para cerrar, Ctrl+Shift+T reabre la última cerrada.
- Clic derecho: renombrar, duplicar, cerrar, cerrar otras, cerrar las de la derecha.
- Doble clic en la pestaña para renombrar; se arrastran para reordenar.
- Siempre queda al menos un mapa abierto. La sesión se guarda y se restaura al abrir.
"""

from __future__ import annotations

import os
from typing import Any

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtWidgets import QInputDialog, QMenu, QTabBar, QTabWidget, QToolButton, QWidget

from mindweaver2.core.logger import log_error, log_info
from mindweaver2.modules.mapa.lienzo import EscenaMapa, VistaMapa
from mindweaver2.ui.iconos import icono_titulo

MAXIMO_HISTORIAL = 20


class AreaDeTrabajo(QTabWidget):
    pestanias_cambiadas = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("areaTrabajo")
        self.setDocumentMode(True)
        # Los botones de cerrar son propios (ver _crear_boton_cerrar) para que sigan el tema.
        self.setMovable(True)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.ElideRight)
        self._tokens: dict[str, str] | None = None
        self._historial: list[dict[str, Any]] = []
        self._contador = 0

        barra = self.tabBar()
        barra.setContextMenuPolicy(Qt.CustomContextMenu)
        barra.customContextMenuRequested.connect(self._abrir_menu)
        barra.installEventFilter(self)
        barra.tabMoved.connect(lambda *_: self.pestanias_cambiadas.emit())
        self.tabBarDoubleClicked.connect(self.renombrar)

    # --- acceso ---
    def vistas(self) -> list[VistaMapa]:
        return [w for w in (self.widget(i) for i in range(self.count())) if isinstance(w, VistaMapa)]

    def vista_actual(self) -> VistaMapa | None:
        vista = self.currentWidget()
        return vista if isinstance(vista, VistaMapa) else None

    def escena_actual(self) -> EscenaMapa | None:
        vista = self.vista_actual()
        return vista.escena if vista else None

    @property
    def cantidad_en_historial(self) -> int:
        return len(self._historial)

    # --- abrir / cerrar ---
    def nuevo_mapa(
        self,
        titulo: str | None = None,
        datos: dict[str, Any] | None = None,
        activar: bool = True,
        ruta: str | None = None,
    ) -> VistaMapa:
        self._contador += 1
        escena = EscenaMapa(datos)
        if self._tokens:
            escena.aplicar_tema(self._tokens)
        vista = VistaMapa(escena, ruta)
        indice = self.addTab(vista, titulo or f"Mapa {self._contador}")
        self.actualizar_ayuda(indice)
        self.tabBar().setTabButton(indice, QTabBar.RightSide, self._crear_boton_cerrar(vista))
        if activar:
            self.setCurrentIndex(indice)
            vista.setFocus()
        self.pestanias_cambiadas.emit()
        return vista

    def actualizar_ayuda(self, indice: int) -> None:
        vista = self.widget(indice)
        ruta = vista.ruta if isinstance(vista, VistaMapa) else None
        archivo = f"Archivo: {ruta}" if ruta else "Sin guardar en un archivo (Ctrl+S)"
        self.setTabToolTip(indice, f"{archivo}\nDoble clic para renombrar · clic del medio para cerrar")

    def indice_con_ruta(self, ruta: str) -> int:
        """Índice de la pestaña que ya tiene abierto ese archivo, o -1."""
        destino = os.path.normcase(os.path.abspath(ruta))
        for i in range(self.count()):
            vista = self.widget(i)
            if isinstance(vista, VistaMapa) and vista.ruta and os.path.normcase(os.path.abspath(vista.ruta)) == destino:
                return i
        return -1

    def _crear_boton_cerrar(self, vista: VistaMapa) -> QToolButton:
        boton = QToolButton()
        boton.setObjectName("btnCerrarPestania")
        boton.setAutoRaise(True)
        boton.setFocusPolicy(Qt.NoFocus)
        boton.setToolTip("Cerrar (Ctrl+W)")
        boton.setIconSize(QSize(10, 10))
        boton.setIcon(self._icono_cerrar())
        boton.clicked.connect(lambda: self.cerrar(self.indexOf(vista)))
        return boton

    def _icono_cerrar(self):
        tokens = self._tokens or {"texto_suave": "#8892a0", "fondo": "#14161a"}
        return icono_titulo("cerrar", tokens["texto_suave"], tokens["fondo"])

    def cerrar(self, indice: int) -> None:
        vista = self.widget(indice)
        if not isinstance(vista, VistaMapa):
            return
        self._historial.append({"titulo": self.tabText(indice), "datos": vista.escena.a_dict(), "ruta": vista.ruta})
        del self._historial[:-MAXIMO_HISTORIAL]
        self.removeTab(indice)
        vista.deleteLater()
        log_info(f"Pestaña cerrada (historial: {len(self._historial)})")
        if self.count() == 0:
            self.nuevo_mapa()
        self.pestanias_cambiadas.emit()

    def cerrar_actual(self) -> None:
        if self.currentIndex() >= 0:
            self.cerrar(self.currentIndex())

    def reabrir_ultima(self) -> bool:
        if not self._historial:
            return False
        ultima = self._historial.pop()
        self.nuevo_mapa(ultima["titulo"], ultima["datos"], ruta=ultima.get("ruta"))
        return True

    def duplicar(self, indice: int | None = None) -> None:
        indice = self.currentIndex() if indice is None else indice
        vista = self.widget(indice)
        if isinstance(vista, VistaMapa):
            self.nuevo_mapa(f"{self.tabText(indice)} (copia)", vista.escena.a_dict())

    def cerrar_otras(self, indice: int) -> None:
        conservar = self.widget(indice)
        for i in range(self.count() - 1, -1, -1):
            if self.widget(i) is not conservar:
                self.cerrar(i)

    def cerrar_a_la_derecha(self, indice: int) -> None:
        for i in range(self.count() - 1, indice, -1):
            self.cerrar(i)

    def renombrar(self, indice: int | None = None) -> None:
        indice = self.currentIndex() if indice is None else indice
        if indice < 0:
            return
        nombre, aceptado = QInputDialog.getText(self, "Renombrar mapa", "Nombre:", text=self.tabText(indice))
        if aceptado and nombre.strip():
            self.setTabText(indice, nombre.strip())
            self.pestanias_cambiadas.emit()

    def siguiente(self) -> None:
        if self.count() > 1:
            self.setCurrentIndex((self.currentIndex() + 1) % self.count())

    def anterior(self) -> None:
        if self.count() > 1:
            self.setCurrentIndex((self.currentIndex() - 1) % self.count())

    # --- menú y clic del medio ---
    def _abrir_menu(self, posicion) -> None:
        indice = self.tabBar().tabAt(posicion)
        if indice < 0:
            return
        menu = QMenu(self)
        menu.addAction("Renombrar…", lambda: self.renombrar(indice))
        menu.addAction("Duplicar", lambda: self.duplicar(indice))
        menu.addSeparator()
        menu.addAction("Cerrar", lambda: self.cerrar(indice))
        otras = menu.addAction("Cerrar las otras", lambda: self.cerrar_otras(indice))
        otras.setEnabled(self.count() > 1)
        derecha = menu.addAction("Cerrar las de la derecha", lambda: self.cerrar_a_la_derecha(indice))
        derecha.setEnabled(indice < self.count() - 1)
        menu.addSeparator()
        reabrir = menu.addAction("Reabrir la última cerrada", self.reabrir_ultima)
        reabrir.setEnabled(bool(self._historial))
        menu.exec(self.tabBar().mapToGlobal(posicion))

    def eventFilter(self, objeto, evento) -> bool:  # noqa: N802 (API de Qt)
        if objeto is self.tabBar() and evento.type() == QEvent.MouseButtonRelease and evento.button() == Qt.MiddleButton:
            indice = self.tabBar().tabAt(evento.position().toPoint())
            if indice >= 0:
                self.cerrar(indice)
                return True
        return super().eventFilter(objeto, evento)

    # --- tema y sesión ---
    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        self._tokens = tokens
        for vista in self.vistas():
            vista.escena.aplicar_tema(tokens)
        for i in range(self.count()):
            boton = self.tabBar().tabButton(i, QTabBar.RightSide)
            if isinstance(boton, QToolButton):
                boton.setIcon(self._icono_cerrar())

    def a_dict(self) -> dict[str, Any]:
        return {
            "pestanias": [
                {"titulo": self.tabText(i), "datos": vista.escena.a_dict(), "ruta": vista.ruta}
                for i in range(self.count())
                if isinstance(vista := self.widget(i), VistaMapa)
            ],
            "activa": max(self.currentIndex(), 0),
        }

    def restaurar(self, sesion: dict[str, Any]) -> int:
        """Reabre las pestañas guardadas. Devuelve cuántas abrió."""
        abiertas = 0
        for pestania in sesion.get("pestanias") or []:
            try:
                ruta = pestania.get("ruta")
                self.nuevo_mapa(str(pestania["titulo"]), pestania["datos"], activar=False,
                                ruta=ruta if isinstance(ruta, str) else None)
                abiertas += 1
            except (KeyError, TypeError, AttributeError) as error:
                log_error(f"Pestaña de la sesión ignorada: {error}")
        if abiertas:
            activa = sesion.get("activa", 0)
            self.setCurrentIndex(activa if isinstance(activa, int) and 0 <= activa < self.count() else 0)
        return abiertas
