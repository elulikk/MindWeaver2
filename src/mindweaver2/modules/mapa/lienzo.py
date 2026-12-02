"""Lienzo del mapa mental: nodos, conexiones curvas, escena y vista con zoom y paneo."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QTextCursor
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
)

FORMATO_MAPA = 1
SEPARACION_HORIZONTAL = 70
SEPARACION_VERTICAL = 16
ZOOM_MINIMO = 0.2
ZOOM_MAXIMO = 4.0

TOKENS_POR_DEFECTO = {
    "lienzo": "#14161a",
    "grilla": "#1c2029",
    "nodo": "#1e2633",
    "nodo_texto": "#e8ecf4",
    "acento": "#00bcd4",
    "conexion": "#3a7f8c",
    "raiz_texto": "#0b1216",
}


class EtiquetaNodo(QGraphicsTextItem):
    """Texto del nodo: se edita con doble clic; Enter o Escape terminan la edición."""

    def __init__(self, texto: str, nodo: "NodoMapa") -> None:
        super().__init__(texto, nodo)
        self.nodo = nodo
        self.setTextInteractionFlags(Qt.NoTextInteraction)
        self.document().contentsChanged.connect(nodo.ajustar_tamanio)

    def empezar_edicion(self) -> None:
        self.setTextInteractionFlags(Qt.TextEditorInteraction)
        self.setFocus(Qt.MouseFocusReason)
        cursor = self.textCursor()
        cursor.select(QTextCursor.Document)
        self.setTextCursor(cursor)

    def terminar_edicion(self) -> None:
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)
        self.setTextInteractionFlags(Qt.NoTextInteraction)
        self.clearFocus()

    def focusOutEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.terminar_edicion()
        super().focusOutEvent(evento)

    def keyPressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        enter = evento.key() in (Qt.Key_Return, Qt.Key_Enter) and not evento.modifiers() & Qt.ShiftModifier
        if enter or evento.key() == Qt.Key_Escape:
            self.terminar_edicion()
            return
        super().keyPressEvent(evento)


class NodoMapa(QGraphicsRectItem):
    """Un nodo del mapa: rectángulo redondeado con texto editable."""

    RELLENO = 12
    RADIO = 8

    def __init__(self, texto: str, posicion: QPointF, es_raiz: bool = False) -> None:
        super().__init__()
        self.conexiones: list[ConexionMapa] = []
        self.es_raiz = es_raiz
        self._tokens = dict(TOKENS_POR_DEFECTO)
        self.setFlags(
            QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.etiqueta = EtiquetaNodo(texto, self)
        if es_raiz:
            fuente = QFont(self.etiqueta.font())
            fuente.setBold(True)
            fuente.setPointSizeF(fuente.pointSizeF() * 1.15)
            self.etiqueta.setFont(fuente)
        self.ajustar_tamanio()
        self.setPos(posicion)

    @property
    def texto(self) -> str:
        return self.etiqueta.toPlainText()

    def ajustar_tamanio(self) -> None:
        area = self.etiqueta.boundingRect()
        relleno = self.RELLENO
        self.prepareGeometryChange()
        self.setRect(0, 0, max(area.width(), 40) + 2 * relleno, area.height() + 2 * relleno)
        self.etiqueta.setPos(relleno, relleno)
        for conexion in self.conexiones:
            conexion.actualizar()

    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        self._tokens = tokens
        color_texto = tokens["raiz_texto"] if self.es_raiz else tokens["nodo_texto"]
        self.etiqueta.setDefaultTextColor(QColor(color_texto))
        self.update()

    def centro(self) -> QPointF:
        return self.mapToScene(self.rect().center())

    def punto_lateral(self, derecho: bool) -> QPointF:
        rect = self.rect()
        x = rect.right() if derecho else rect.left()
        return self.mapToScene(QPointF(x, rect.center().y()))

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        painter.setRenderHint(QPainter.Antialiasing)
        acento = QColor(self._tokens["acento"])
        relleno = acento if self.es_raiz else QColor(self._tokens["nodo"])
        borde = QPen(acento.lighter(130) if self.isSelected() else acento, 2.6 if self.isSelected() else 1.6)
        if self.isSelected():
            halo = QColor(acento)
            halo.setAlpha(60)
            painter.setPen(QPen(halo, 7))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(self.rect(), self.RADIO, self.RADIO)
        painter.setPen(borde)
        painter.setBrush(QBrush(relleno))
        painter.drawRoundedRect(self.rect(), self.RADIO, self.RADIO)

    def mouseDoubleClickEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.etiqueta.empezar_edicion()

    def itemChange(self, cambio, valor):  # noqa: N802 (API de Qt)
        if cambio == QGraphicsItem.ItemPositionHasChanged:
            for conexion in self.conexiones:
                conexion.actualizar()
        return super().itemChange(cambio, valor)


class ConexionMapa(QGraphicsPathItem):
    """Curva entre un nodo padre (origen) y un hijo (destino)."""

    def __init__(self, origen: NodoMapa, destino: NodoMapa) -> None:
        super().__init__()
        self.origen, self.destino = origen, destino
        self.setZValue(-1)
        origen.conexiones.append(self)
        destino.conexiones.append(self)
        self.actualizar()

    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        self.setPen(QPen(QColor(tokens["conexion"]), 2, Qt.SolidLine, Qt.RoundCap))

    def actualizar(self) -> None:
        hacia_derecha = self.destino.centro().x() >= self.origen.centro().x()
        inicio = self.origen.punto_lateral(derecho=hacia_derecha)
        fin = self.destino.punto_lateral(derecho=not hacia_derecha)
        medio = (fin.x() - inicio.x()) / 2
        camino = QPainterPath(inicio)
        camino.cubicTo(QPointF(inicio.x() + medio, inicio.y()), QPointF(fin.x() - medio, fin.y()), fin)
        self.setPath(camino)

    def desconectar(self) -> None:
        for nodo in (self.origen, self.destino):
            if self in nodo.conexiones:
                nodo.conexiones.remove(self)


class EscenaMapa(QGraphicsScene):
    def __init__(self, datos: dict[str, Any] | None = None) -> None:
        super().__init__(-5000, -5000, 10000, 10000)
        self._tokens = dict(TOKENS_POR_DEFECTO)
        self.raiz: NodoMapa
        if not (datos and self.cargar(datos)):
            self.raiz = self.agregar_nodo("Idea central", QPointF(-70, -22), es_raiz=True)

    # --- consultas ---
    def nodos(self) -> list[NodoMapa]:
        return [i for i in self.items() if isinstance(i, NodoMapa)]

    def seleccionado(self) -> NodoMapa | None:
        nodos = [i for i in self.selectedItems() if isinstance(i, NodoMapa)]
        return nodos[0] if nodos else None

    @staticmethod
    def padre_de(nodo: NodoMapa) -> NodoMapa | None:
        return next((c.origen for c in nodo.conexiones if c.destino is nodo), None)

    @staticmethod
    def hijos_de(nodo: NodoMapa) -> list[NodoMapa]:
        return [c.destino for c in nodo.conexiones if c.origen is nodo]

    # --- edición ---
    def agregar_nodo(
        self, texto: str, posicion: QPointF, padre: NodoMapa | None = None, es_raiz: bool = False
    ) -> NodoMapa:
        nodo = NodoMapa(texto, posicion, es_raiz)
        nodo.aplicar_tema(self._tokens)
        self.addItem(nodo)
        if padre is not None:
            conexion = ConexionMapa(padre, nodo)
            conexion.aplicar_tema(self._tokens)
            self.addItem(conexion)
        return nodo

    def _seleccionar_solo(self, nodo: NodoMapa) -> None:
        self.clearSelection()
        nodo.setSelected(True)

    def agregar_hijo(self, padre: NodoMapa | None = None, editar: bool = True) -> NodoMapa:
        padre = padre or self.seleccionado() or self.raiz
        hijos = self.hijos_de(padre)
        x = padre.pos().x() + padre.rect().width() + SEPARACION_HORIZONTAL
        if hijos:
            y = max(h.pos().y() + h.rect().height() for h in hijos) + SEPARACION_VERTICAL
        else:
            y = padre.pos().y()
        hijo = self.agregar_nodo("Nuevo nodo", QPointF(x, y), padre)
        self._seleccionar_solo(hijo)
        if editar:
            hijo.etiqueta.empezar_edicion()
        return hijo

    def agregar_hermano(self, editar: bool = True) -> NodoMapa:
        actual = self.seleccionado()
        padre = self.padre_de(actual) if actual and not actual.es_raiz else None
        return self.agregar_hijo(padre or self.raiz, editar)

    def eliminar_seleccionados(self) -> int:
        """Borra los nodos elegidos con toda su rama. La idea central no se borra."""
        borrados = 0
        for nodo in [n for n in self.selectedItems() if isinstance(n, NodoMapa) and not n.es_raiz]:
            if nodo.scene() is self:
                borrados += self._eliminar_rama(nodo)
        return borrados

    def _eliminar_rama(self, nodo: NodoMapa) -> int:
        borrados = 1
        for hijo in self.hijos_de(nodo):
            borrados += self._eliminar_rama(hijo)
        for conexion in list(nodo.conexiones):
            conexion.desconectar()
            self.removeItem(conexion)
        self.removeItem(nodo)
        return borrados

    # --- tema ---
    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        self._tokens = tokens
        for item in self.items():
            if isinstance(item, (NodoMapa, ConexionMapa)):
                item.aplicar_tema(tokens)
        self.update()

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802 (API de Qt)
        painter.fillRect(rect, QColor(self._tokens["lienzo"]))
        paso = 28
        if (rect.width() / paso) * (rect.height() / paso) > 40000:
            return
        painter.setPen(QPen(QColor(self._tokens["grilla"]), 2))
        x0 = int(rect.left()) - int(rect.left()) % paso
        y0 = int(rect.top()) - int(rect.top()) % paso
        puntos = [
            QPointF(x, y) for x in range(x0, int(rect.right()) + 1, paso) for y in range(y0, int(rect.bottom()) + 1, paso)
        ]
        painter.drawPoints(puntos)

    # --- guardar / cargar ---
    def a_dict(self) -> dict[str, Any]:
        nodos = self.nodos()
        indices = {id(n): i for i, n in enumerate(nodos)}
        conexiones = [
            [indices[id(c.origen)], indices[id(c.destino)]]
            for n in nodos
            for c in n.conexiones
            if c.origen is n and id(c.destino) in indices
        ]
        return {
            "formato": FORMATO_MAPA,
            "nodos": [{"texto": n.texto, "x": n.pos().x(), "y": n.pos().y(), "raiz": n.es_raiz} for n in nodos],
            "conexiones": conexiones,
        }

    def cargar(self, datos: dict[str, Any]) -> bool:
        """Arma el mapa desde un dict. Devuelve False si los datos no sirven (y no toca nada)."""
        try:
            nodos_datos = datos["nodos"]
            conexiones = [(int(a), int(b)) for a, b in datos.get("conexiones", [])]
            if not any(n.get("raiz") for n in nodos_datos):
                return False
        except (KeyError, TypeError, ValueError, AttributeError):
            return False
        nodos: list[NodoMapa] = []
        for dato in nodos_datos:
            nodo = self.agregar_nodo(
                str(dato.get("texto", "")), QPointF(float(dato.get("x", 0)), float(dato.get("y", 0))),
                es_raiz=bool(dato.get("raiz")),
            )
            nodos.append(nodo)
            if nodo.es_raiz:
                self.raiz = nodo
        for origen, destino in conexiones:
            if 0 <= origen < len(nodos) and 0 <= destino < len(nodos):
                conexion = ConexionMapa(nodos[origen], nodos[destino])
                conexion.aplicar_tema(self._tokens)
                self.addItem(conexion)
        return True


class VistaMapa(QGraphicsView):
    """Vista del lienzo: rueda = zoom, botón del medio = mover el lienzo."""

    def __init__(self, escena: EscenaMapa) -> None:
        super().__init__(escena)
        self.escena = escena
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.TextAntialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._paneo_desde: QPointF | None = None
        self.centerOn(escena.raiz)

    def zoom_actual(self) -> float:
        return self.transform().m11()

    def _escalar(self, factor: float) -> None:
        nuevo = self.zoom_actual() * factor
        if ZOOM_MINIMO <= nuevo <= ZOOM_MAXIMO:
            self.scale(factor, factor)

    def acercar(self) -> None:
        self._escalar(1.2)

    def alejar(self) -> None:
        self._escalar(1 / 1.2)

    def encuadrar(self) -> None:
        """Muestra todo el mapa; si es chico, lo deja a tamaño real y centrado."""
        area = self.escena.itemsBoundingRect().adjusted(-80, -80, 80, 80)
        self.fitInView(area, Qt.KeepAspectRatio)
        if self.zoom_actual() > 1:
            self.resetTransform()
            self.centerOn(area.center())

    def wheelEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._escalar(1.15 if evento.angleDelta().y() > 0 else 1 / 1.15)

    def mousePressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.button() == Qt.MiddleButton:
            self._paneo_desde = evento.position()
            self.viewport().setCursor(Qt.ClosedHandCursor)
            return
        super().mousePressEvent(evento)

    def mouseMoveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if self._paneo_desde is not None:
            delta = evento.position() - self._paneo_desde
            self._paneo_desde = evento.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - int(delta.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - int(delta.y()))
            return
        super().mouseMoveEvent(evento)

    def mouseReleaseEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.button() == Qt.MiddleButton and self._paneo_desde is not None:
            self._paneo_desde = None
            self.viewport().unsetCursor()
            return
        super().mouseReleaseEvent(evento)
