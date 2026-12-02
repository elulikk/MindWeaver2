"""Ribbon de MindWeaver 2, con la concepción de la de Magneto.

- Todo botón sale de una acción registrada con un id (`RegistroAcciones`); la ribbon se arma
  desde datos (`DefinicionPestania`), así que un id que no existe se registra en el log y se salta,
  y un grupo o pestaña sin botones no se muestra.
- Cada pestaña tiene su color de acento: línea arriba de todas las pestañas (más fuerte en
  hover y en la activa) y fondo teñido en la activa.
- PRINCIPAL junta los favoritos: clic derecho en cualquier botón → agregar / quitar. Se guardan
  en la configuración, igual que la última pestaña elegida.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QKeySequence, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMenu,
    QStyle,
    QStyleOption,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from mindweaver2.core.almacen import AlmacenJson
from mindweaver2.core.logger import log_error
from mindweaver2.ui.iconos import icono_emoji
from mindweaver2.ui.temas import ACENTOS

TAMANIO_ICONO = QSize(26, 26)
TAMANIO_MINIMO_BOTON = QSize(66, 58)
ALTO_PESTANIAS = 34
ALTO_PAGINA = 96
PESTANIA_PRINCIPAL = "PRINCIPAL"
ACENTO_PRINCIPAL = "cyan"


@dataclass
class DefinicionPestania:
    nombre: str
    acento: str
    grupos: list[tuple[str, list[str]]] = field(default_factory=list)


class RegistroAcciones:
    """Todas las acciones de la app, por id. Los atajos funcionan en toda la ventana."""

    def __init__(self, ventana: QWidget) -> None:
        self._ventana = ventana
        self._acciones: dict[str, QAction] = {}

    def registrar(
        self,
        id_accion: str,
        texto: str,
        emoji: str,
        al_activar: Callable[[], object],
        atajos: str | list[str] | None = None,
        descripcion: str = "",
    ) -> QAction:
        if id_accion in self._acciones:
            raise ValueError(f"Acción repetida: {id_accion}")
        accion = QAction(icono_emoji(emoji), texto, self._ventana)
        accion.setObjectName(id_accion)
        lista_atajos = [atajos] if isinstance(atajos, str) else list(atajos or [])
        if lista_atajos:
            accion.setShortcuts([QKeySequence(a) for a in lista_atajos])
        ayuda = texto.replace("\n", " ")
        if lista_atajos:
            ayuda += f"  ({lista_atajos[0]})"
        if descripcion:
            ayuda += f"\n{descripcion}"
        accion.setToolTip(ayuda)
        accion.setStatusTip(descripcion)
        accion.triggered.connect(lambda _marcada=False: al_activar())
        self._ventana.addAction(accion)
        self._acciones[id_accion] = accion
        return accion

    def obtener(self, id_accion: str) -> QAction | None:
        return self._acciones.get(id_accion)

    def __contains__(self, id_accion: object) -> bool:
        return id_accion in self._acciones

    def items(self) -> list[tuple[str, QAction]]:
        return list(self._acciones.items())


class RibbonTabBar(QTabBar):
    """Barra de pestañas que dibuja la línea de color de cada categoría."""

    def __init__(self) -> None:
        super().__init__()
        self.setMouseTracking(True)
        self.setDrawBase(False)
        self.setExpanding(False)
        self._indice_hover = -1

    def mouseMoveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        indice = self.tabAt(evento.position().toPoint())
        if indice != self._indice_hover:
            self._indice_hover = indice
            self.update()
        super().mouseMoveEvent(evento)

    def leaveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._indice_hover = -1
        self.update()
        super().leaveEvent(evento)

    def paintEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        super().paintEvent(evento)
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        actual = self.currentIndex()
        for i in range(self.count()):
            rect = self.tabRect(i)
            if rect.isEmpty():
                continue
            color = QColor(ACENTOS.get(self.tabData(i) or ACENTO_PRINCIPAL, ACENTOS[ACENTO_PRINCIPAL]))
            activa = i == actual
            hover = i == self._indice_hover and not activa
            color.setAlpha(255 if activa else 220 if hover else 120)
            camino = QPainterPath()
            camino.addRoundedRect(rect.x() + 2, rect.y() + 1, rect.width() - 4, 3 if activa or hover else 2, 1.5, 1.5)
            pintor.fillPath(camino, color)
        pintor.end()


class RibbonBoton(QToolButton):
    def __init__(self, accion: QAction, ribbon: "Ribbon") -> None:
        super().__init__()
        self.id_accion = accion.objectName()
        self.setObjectName(f"btn_{self.id_accion}")
        self.setProperty("variant", "ribbon")
        self.setDefaultAction(accion)
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setIconSize(TAMANIO_ICONO)
        self.setMinimumSize(TAMANIO_MINIMO_BOTON)
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(lambda posicion: ribbon.abrir_menu_favoritos(self, posicion))


class RibbonGrupo(QWidget):
    """Grupo de botones con su título abajo y un divisor a la derecha."""

    def __init__(self, titulo: str) -> None:
        super().__init__()
        self.setProperty("variant", "ribbon-group")
        self.titulo = titulo
        columna = QVBoxLayout(self)
        columna.setContentsMargins(2, 2, 6, 1)
        columna.setSpacing(1)
        contenedor = QWidget(self)
        self._fila = QHBoxLayout(contenedor)
        self._fila.setContentsMargins(0, 0, 0, 0)
        self._fila.setSpacing(2)
        etiqueta = QLabel(titulo.upper(), self)
        etiqueta.setObjectName("ribbonGroupLabel")
        etiqueta.setAlignment(Qt.AlignCenter)
        columna.addWidget(contenedor, 1)
        columna.addWidget(etiqueta)

    def agregar(self, boton: RibbonBoton) -> None:
        self._fila.addWidget(boton)

    def cantidad(self) -> int:
        return self._fila.count()

    def paintEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        """Necesario para que el QSS (divisor) se aplique a esta subclase de QWidget."""
        opcion = QStyleOption()
        opcion.initFrom(self)
        pintor = QPainter(self)
        self.style().drawPrimitive(QStyle.PE_Widget, opcion, pintor, self)


class Ribbon(QTabWidget):
    favoritos_cambiados = Signal(list)

    def __init__(self, registro: RegistroAcciones, config: AlmacenJson, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setTabBar(RibbonTabBar())
        self.setObjectName("ribbon")
        self.setDocumentMode(True)
        self.tabBar().setDrawBase(False)  # setDocumentMode la vuelve a prender y deja una raya
        self.setUsesScrollButtons(True)
        self.registro = registro
        self.config = config
        self._ubicaciones: dict[str, tuple[str, str]] = {}
        self.currentChanged.connect(self._al_cambiar_pestania)

    # --- armado ---
    def construir(self, pestanias: list[DefinicionPestania]) -> None:
        self.blockSignals(True)
        self.clear()
        self._ubicaciones.clear()
        self._agregar_pagina(PESTANIA_PRINCIPAL, ACENTO_PRINCIPAL, self._pagina_principal())
        for definicion in pestanias:
            pagina, total = self._crear_pagina(definicion.grupos, definicion.nombre.upper())
            if total == 0:
                log_error(f"Ribbon: la pestaña {definicion.nombre} quedó sin botones y no se muestra")
                pagina.deleteLater()
                continue
            self._agregar_pagina(definicion.nombre, definicion.acento, pagina)
        self.blockSignals(False)
        self.ir_a_pestania(self.config.obtener("pestania_ribbon") or PESTANIA_PRINCIPAL)
        self._al_cambiar_pestania(self.currentIndex())
        # Altura fija (no sale del sizeHint: el QSS todavía puede no estar aplicado).
        self.setFixedHeight(ALTO_PESTANIAS + ALTO_PAGINA)

    def _agregar_pagina(self, nombre: str, acento: str, pagina: QWidget, indice: int | None = None) -> int:
        nombre = nombre.upper()
        indice = self.addTab(pagina, nombre) if indice is None else self.insertTab(indice, pagina, nombre)
        self.tabBar().setTabData(indice, acento)
        return indice

    def _crear_pagina(self, grupos: list[tuple[str, list[str]]], nombre_pestania: str | None = None) -> tuple[QWidget, int]:
        pagina = QWidget()
        pagina.setObjectName("ribbonPagina")
        fila = QHBoxLayout(pagina)
        fila.setContentsMargins(4, 3, 4, 2)
        fila.setSpacing(4)
        total = 0
        for titulo, ids in grupos:
            grupo = RibbonGrupo(titulo)
            for id_accion in ids:
                accion = self.registro.obtener(id_accion)
                if accion is None:
                    log_error(f"Ribbon: la acción '{id_accion}' del grupo {titulo} no existe")
                    continue
                grupo.agregar(RibbonBoton(accion, self))
                if nombre_pestania:
                    self._ubicaciones.setdefault(id_accion, (nombre_pestania, titulo.upper()))
            if grupo.cantidad() == 0:
                grupo.deleteLater()
                continue
            fila.addWidget(grupo)
            total += grupo.cantidad()
        fila.addStretch(1)
        return pagina, total

    def _pagina_principal(self) -> QWidget:
        pagina, total = self._crear_pagina([("ACCESOS DIRECTOS", self.favoritos())])
        if total == 0:
            aviso = QLabel("Clic derecho en cualquier botón → «Agregar a PRINCIPAL» para tener tus accesos acá.")
            aviso.setObjectName("ribbonAviso")
            pagina.layout().insertWidget(0, aviso)
        return pagina

    # --- navegación ---
    def nombres_pestanias(self) -> list[str]:
        return [self.tabText(i) for i in range(self.count())]

    def ir_a_pestania(self, nombre: str) -> bool:
        nombre = (nombre or "").upper()
        for i in range(self.count()):
            if self.tabText(i) == nombre:
                self.setCurrentIndex(i)
                return True
        return False

    def ubicacion(self, id_accion: str) -> tuple[str, str] | None:
        """(PESTAÑA, GRUPO) donde está el botón de esa acción, sin contar PRINCIPAL."""
        return self._ubicaciones.get(id_accion)

    def _al_cambiar_pestania(self, indice: int) -> None:
        if indice < 0:
            return
        acento = self.tabBar().tabData(indice) or ACENTO_PRINCIPAL
        if self.property("tab_accent") != acento:
            self.setProperty("tab_accent", acento)
            for widget in (self, self.tabBar()):
                widget.style().unpolish(widget)
                widget.style().polish(widget)
        if not self.signalsBlocked():
            self.config.guardar_valor("pestania_ribbon", self.tabText(indice))

    # --- favoritos ---
    def favoritos(self) -> list[str]:
        valor = self.config.obtener("favoritos")
        if not isinstance(valor, list):
            return []
        return [v for v in valor if isinstance(v, str) and v in self.registro]

    def es_favorito(self, id_accion: str) -> bool:
        return id_accion in self.favoritos()

    def agregar_favorito(self, id_accion: str) -> None:
        favoritos = self.favoritos()
        if id_accion in favoritos or id_accion not in self.registro:
            return
        self._guardar_favoritos(favoritos + [id_accion])

    def quitar_favorito(self, id_accion: str) -> None:
        favoritos = self.favoritos()
        if id_accion in favoritos:
            favoritos.remove(id_accion)
            self._guardar_favoritos(favoritos)

    def _guardar_favoritos(self, favoritos: list[str]) -> None:
        self.config.guardar_valor("favoritos", favoritos)
        self.favoritos_cambiados.emit(favoritos)
        # Se rearma después de que cierre el menú contextual, que puede ser de un botón de PRINCIPAL.
        QTimer.singleShot(0, self.reconstruir_principal)

    def reconstruir_principal(self) -> None:
        actual = self.currentIndex()
        vieja = self.widget(0)
        self.blockSignals(True)
        self._agregar_pagina(PESTANIA_PRINCIPAL, ACENTO_PRINCIPAL, self._pagina_principal(), indice=0)
        self.removeTab(1)
        self.setCurrentIndex(max(actual, 0))
        self.blockSignals(False)
        if vieja is not None:
            vieja.deleteLater()

    def abrir_menu_favoritos(self, boton: RibbonBoton, posicion) -> None:
        menu = QMenu(boton)
        id_accion = boton.id_accion
        if self.es_favorito(id_accion):
            menu.addAction("Quitar de PRINCIPAL", lambda: self.quitar_favorito(id_accion))
        else:
            menu.addAction("Agregar a PRINCIPAL", lambda: self.agregar_favorito(id_accion))
        menu.exec(boton.mapToGlobal(posicion))
