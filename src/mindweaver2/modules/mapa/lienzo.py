"""Lienzo del mapa mental: nodos, conexiones curvas, escena y vista con zoom y paneo.

Rendimiento (pensado para mapas de miles de nodos):
- La escena lleva su propia lista de nodos (no recorre todos los ítems para contarlos).
- Los nodos se cachean como imagen y, muy alejados, se dibujan simplificados (sin texto).
- El área de la escena crece sola para que entre todo el mapa.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QEvent, QLineF, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QStyleOptionGraphicsItem,
)

from mindweaver2.modules.mapa.botones_nodo import (
    BotonesNodo,
    PestaniaDiente,
    ancho_deseado,
    anchos_pestanias,
    crear_pestanias,
    distribuir_pestanias,
)
from mindweaver2.modules.mapa.decoraciones import crear_decoraciones

FORMATO_MAPA = 2
SEPARACION_HORIZONTAL = 70
SEPARACION_VERTICAL = 16
ANCHO_MAXIMO_TEXTO = 280
ZOOM_MINIMO = 0.01
ZOOM_MAXIMO = 4.0
DETALLE_MINIMO_TEXTO = 0.3  # más alejado que esto, los nodos se dibujan sin texto
MARGEN_ESCENA = 3000
# Atajos con Ctrl que, mientras se edita un nodo, son del texto (copiar, pegar, deshacer…).
TECLAS_CTRL_DE_TEXTO = {
    int(tecla.value) for tecla in (
        Qt.Key_A, Qt.Key_C, Qt.Key_V, Qt.Key_X, Qt.Key_Z, Qt.Key_Y, Qt.Key_Left, Qt.Key_Right,
        Qt.Key_Home, Qt.Key_End, Qt.Key_Backspace, Qt.Key_Delete, Qt.Key_Return, Qt.Key_Enter,
    )
}

TOKENS_POR_DEFECTO = {
    "lienzo": "#14161a",
    "grilla": "#1c2029",
    "nodo": "#1e2633",
    "nodo_texto": "#e8ecf4",
    "acento": "#00bcd4",
    "conexion": "#3a7f8c",
    "raiz_texto": "#0b1216",
    "texto_suave": "#8892a0",
    "exito": "#2ecc71",
    "diente": "#0ea5e9",
    "peligro": "#ef4444",
    "boton_nodo_texto": "#ffffff",
}
ALTO_INDICADORES = 18  # fila de íconos (completado, fijado, descripción…) bajo el texto
ANCHO_CLIC_CONEXION = 12  # una conexión se puede clickear a esta distancia de la línea
ANCHO_MINIMO_NODO = 80  # tamaño mínimo al redimensionar a mano
ALTO_MINIMO_NODO = 40
LADO_MANIJA = 12  # esquina de redimensionar (abajo a la derecha del nodo)

# Colores de nodo "por defecto" de MindWeaver 1: esos no se pintan (se usa el tema).
COLORES_NODO_NEUTROS_V1 = {"#475569", "#52525b"}


def es_id(valor: Any) -> bool:
    """Los ids de MindWeaver 1 son enteros (y un bool no cuenta como id)."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def entero(valor: Any, por_defecto: int = 0) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_defecto


def nivel_de_detalle(painter: QPainter) -> float:
    return QStyleOptionGraphicsItem.levelOfDetailFromTransform(painter.worldTransform())


class EtiquetaNodo(QGraphicsTextItem):
    """Texto del nodo: se edita con doble clic o F2; Enter o Escape terminan la edición."""

    def __init__(self, texto: str, nodo: "NodoMapa") -> None:
        super().__init__(texto, nodo)
        self.nodo = nodo
        self.setTextInteractionFlags(Qt.NoTextInteraction)
        self.document().contentsChanged.connect(nodo.ajustar_tamanio)

    @property
    def editando(self) -> bool:
        return bool(self.textInteractionFlags() & Qt.TextEditorInteraction)

    def empezar_edicion(self) -> None:
        self.nodo.setCacheMode(QGraphicsItem.NoCache)  # el cursor de texto tiene que titilar
        self.setTextInteractionFlags(Qt.TextEditorInteraction)
        self.setCursor(Qt.IBeamCursor)
        self.setFocus(Qt.MouseFocusReason)
        cursor = self.textCursor()
        cursor.select(QTextCursor.Document)
        self.setTextCursor(cursor)

    def terminar_edicion(self) -> None:
        cursor = self.textCursor()
        cursor.clearSelection()
        self.setTextCursor(cursor)
        self.setTextInteractionFlags(Qt.NoTextInteraction)
        self.unsetCursor()
        self.clearFocus()
        self.nodo.setCacheMode(QGraphicsItem.DeviceCoordinateCache)

    def focusOutEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.terminar_edicion()
        super().focusOutEvent(evento)

    def sceneEvent(self, evento) -> bool:  # noqa: N802 (API de Qt)
        # Mientras se escribe, las teclas de edición son del texto y no disparan atajos
        # (Supr borra una letra, no el nodo). Los atajos con Ctrl (Ctrl+S, Ctrl+K…) siguen andando.
        if evento.type() == QEvent.ShortcutOverride and self.editando:
            con_ctrl = evento.modifiers() & Qt.ControlModifier
            if not con_ctrl or int(evento.key()) in TECLAS_CTRL_DE_TEXTO:
                evento.accept()
                return True
        # Qt le pasa el Tab (y Shift+Tab) directo al texto (insertaría un tabulador): se ataja acá.
        if evento.type() == QEvent.KeyPress and evento.key() in (Qt.Key_Tab, Qt.Key_Backtab) and self.editando:
            self.keyPressEvent(evento)
            return True
        return super().sceneEvent(evento)

    def keyPressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        tecla, con_ctrl = evento.key(), bool(evento.modifiers() & Qt.ControlModifier)
        enter = tecla in (Qt.Key_Return, Qt.Key_Enter) and not evento.modifiers() & Qt.ShiftModifier
        escena = self.scene()
        if tecla == Qt.Key_Tab and isinstance(escena, EscenaMapa):
            # Tab mientras se escribe: termina y crea un hijo (como en los editores de mapas mentales).
            self.terminar_edicion()
            escena.agregar_hijo(self.nodo)
            return
        if tecla == Qt.Key_Backtab and isinstance(escena, EscenaMapa):
            # Shift+Tab mientras se escribe: termina y le agrega un padre.
            self.terminar_edicion()
            escena.agregar_padre(self.nodo)
            return
        if enter and con_ctrl and isinstance(escena, EscenaMapa):
            self.terminar_edicion()
            escena._seleccionar_solo(self.nodo)
            escena.agregar_hermano()
            return
        if enter or tecla == Qt.Key_Escape:
            self.terminar_edicion()
            return
        super().keyPressEvent(evento)

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        if not self.editando and nivel_de_detalle(painter) < DETALLE_MINIMO_TEXTO:
            return
        super().paint(painter, opcion, widget)


class ManijaTamanio(QGraphicsItem):
    """Esquina de abajo a la derecha del nodo: arrastrarla cambia su tamaño.

    Se ve con el nodo elegido o con el mouse encima; doble clic vuelve al tamaño automático.
    En un nodo fijado no aparece (no se puede redimensionar).
    """

    def __init__(self, nodo: "NodoMapa") -> None:
        super().__init__(nodo)
        self.nodo = nodo
        self._desde: QPointF | None = None
        self._tamanio_inicial = (0.0, 0.0)
        self._mouse_encima = False
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.SizeFDiagCursor)
        self.setToolTip("Arrastrá para cambiar el tamaño · doble clic: tamaño automático")
        nodo.setAcceptHoverEvents(True)  # para mostrarse cuando el mouse pasa por el nodo

    @property
    def arrastrando(self) -> bool:
        return self._desde is not None

    def visible_ahora(self) -> bool:
        nodo = self.nodo
        if nodo.fijado:
            return False
        return nodo.isSelected() or nodo.isUnderMouse() or self._mouse_encima or self.arrastrando

    def reubicar(self) -> None:
        self.setVisible(not self.nodo.fijado)
        self.setPos(self.nodo.rect().bottomRight())

    def boundingRect(self) -> QRectF:  # noqa: N802 (API de Qt)
        # Dentro del margen del nodo (+5): así se repinta junto con él al elegirlo.
        return QRectF(-LADO_MANIJA, -LADO_MANIJA, LADO_MANIJA + 4, LADO_MANIJA + 4)

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        if not self.visible_ahora() or nivel_de_detalle(painter) < DETALLE_MINIMO_TEXTO:
            return
        tokens = self.nodo._tokens
        color = QColor(tokens["raiz_texto"] if self.nodo.es_raiz else tokens["acento"])
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(color, 1.6, Qt.SolidLine, Qt.RoundCap))
        for paso in (3, 6, 9):  # tres rayitas en diagonal, como la esquina de una ventana
            painter.drawLine(QPointF(-paso - 4, -4), QPointF(-4, -paso - 4))

    def itemChange(self, cambio, valor):  # noqa: N802 (API de Qt)
        if cambio == QGraphicsItem.ItemSceneHasChanged and self.scene() is not None:
            self.nodo.installSceneEventFilter(self)  # se entera de cuándo el mouse entra o sale del nodo
        return super().itemChange(cambio, valor)

    def sceneEventFilter(self, vigilado, evento) -> bool:  # noqa: N802 (API de Qt)
        if evento.type() in (QEvent.GraphicsSceneHoverEnter, QEvent.GraphicsSceneHoverLeave):
            self.update()
        return False

    def hoverEnterEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._mouse_encima = True
        self.update()
        super().hoverEnterEvent(evento)

    def hoverLeaveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._mouse_encima = False
        self.update()
        super().hoverLeaveEvent(evento)

    def mousePressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.button() != Qt.LeftButton or self.nodo.fijado:
            evento.ignore()
            return
        self._desde = evento.scenePos()
        self._tamanio_inicial = (self.nodo.rect().width(), self.nodo.rect().height())
        evento.accept()

    def mouseMoveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if self._desde is None:
            return
        delta = evento.scenePos() - self._desde
        ancho, alto = self._tamanio_inicial
        self.nodo.fijar_tamanio(ancho + delta.x(), alto + delta.y())

    def mouseReleaseEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._desde = None
        self.update()

    def mouseDoubleClickEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        # El doble clic en la manija no abre el editor: devuelve el tamaño automático.
        if evento.button() == Qt.LeftButton:
            self.nodo.volver_a_tamanio_automatico()
        evento.accept()


class NodoMapa(QGraphicsRectItem):
    """Un nodo del mapa: rectángulo redondeado con texto editable.

    `extra` guarda los datos del nodo en el formato de MindWeaver 1 (descripción, color, dificultad,
    tiempo, completado, fijado, puertos…): el editor de nodo los cambia y se guardan tal cual.
    `dientes` es cuántos «dientes» (archivos adjuntos) tiene; los lleva la escena.
    `tamanio_manual`: el tamaño lo eligió el usuario (está en `extra["size"]`, como en el 1);
    si no, el nodo se ajusta solo a su texto.
    """

    RELLENO = 12
    RADIO = 8

    def __init__(
        self,
        texto: str,
        posicion: QPointF,
        es_raiz: bool = False,
        extra: dict[str, Any] | None = None,
        tamanio_manual: bool = False,
    ) -> None:
        super().__init__()
        self.conexiones: list[ConexionMapa] = []
        self.es_raiz = es_raiz
        self.extra: dict[str, Any] = dict(extra or {})
        self.color_propio: QColor | None = None
        self.dientes = 0
        self.dientes_info: list[dict[str, Any]] = []  # título e ícono de cada diente (para las minipestañas)
        self.pestanias: list[PestaniaDiente] = []
        self.alto_pestanias = 0.0
        self.botones: BotonesNodo | None = None  # se crean la primera vez que pasa el mouse
        self._indicadores: list[tuple[str, str]] = []
        self._tokens = dict(TOKENS_POR_DEFECTO)
        self.tamanio_manual = bool(tamanio_manual)
        self.setFlags(
            QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setCacheMode(QGraphicsItem.DeviceCoordinateCache)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.OpenHandCursor)
        self.manija = ManijaTamanio(self)
        self.manija.setZValue(1)  # por encima de los botones del nodo: la esquina es para redimensionar
        self.etiqueta = EtiquetaNodo(texto, self)
        if es_raiz:
            fuente = QFont(self.etiqueta.font())
            fuente.setBold(True)
            fuente.setPointSizeF(fuente.pointSizeF() * 1.15)
            self.etiqueta.setFont(fuente)
        self.setPos(posicion)
        self.refrescar()

    @property
    def texto(self) -> str:
        return self.etiqueta.toPlainText()

    # --- datos del nodo (guardados en `extra`, formato del 1) ---
    @property
    def descripcion(self) -> str:
        return str(self.extra.get("description") or "")

    @property
    def completado(self) -> bool:
        return bool(self.extra.get("isComplete"))

    @property
    def fijado(self) -> bool:
        return bool(self.extra.get("isPinned"))

    @property
    def tiempo(self) -> int:
        return max(0, entero(self.extra.get("time")))

    @property
    def dificultad(self) -> int:
        return min(10, max(1, entero(self.extra.get("difficulty"), 1)))

    def refrescar(self) -> None:
        """Vuelve a leer `extra` (y los dientes) y actualiza tooltip, color, si se mueve y los íconos."""
        descripcion = self.descripcion.strip()
        self.setToolTip(descripcion if len(descripcion) <= 600 else descripcion[:600] + "…")
        color = self.extra.get("color")
        if isinstance(color, str) and color.lower() not in COLORES_NODO_NEUTROS_V1 and QColor(color).isValid():
            self.color_propio = QColor(color)
        else:
            self.color_propio = None
        self.setFlag(QGraphicsItem.ItemIsMovable, not self.fijado)
        self.setCursor(self._cursor_normal())
        indicadores: list[tuple[str, str]] = []
        if self.completado:
            indicadores.append(("✓", "exito"))
        if self.fijado:
            indicadores.append(("📌", "texto_suave"))
        if descripcion:
            indicadores.append(("📝", "texto_suave"))
        if self.tiempo:
            indicadores.append((f"⏱{self.tiempo} min", "texto_suave"))
        self._indicadores = indicadores
        self.ajustar_tamanio()
        self.update()

    def _cursor_normal(self) -> Qt.CursorShape:
        return Qt.ArrowCursor if self.fijado else Qt.OpenHandCursor

    # --- tamaño (automático según el texto, o el que eligió el usuario) ---
    def tamanio_pedido(self) -> tuple[float, float] | None:
        """El tamaño elegido a mano (`extra["size"]` del 1), ya con el mínimo; None si es automático."""
        if not self.tamanio_manual:
            return None
        tamanio = self.extra.get("size")
        try:
            ancho, alto = float(tamanio["width"]), float(tamanio["height"])
        except (TypeError, KeyError, ValueError):
            return None
        return max(ANCHO_MINIMO_NODO, ancho), max(ALTO_MINIMO_NODO, alto)

    def fijar_tamanio(self, ancho: float, alto: float) -> bool:
        """Le pone un tamaño elegido a mano (con un mínimo). Un nodo fijado no cambia."""
        if self.fijado:
            return False
        self.extra["size"] = {"width": round(max(ANCHO_MINIMO_NODO, ancho)), "height": round(max(ALTO_MINIMO_NODO, alto))}
        self.tamanio_manual = True
        self.ajustar_tamanio()
        self.update()
        return True

    def volver_a_tamanio_automatico(self) -> bool:
        """Olvida el tamaño elegido a mano: el nodo vuelve a ajustarse a su texto."""
        if self.fijado or not self.tamanio_manual:
            return False
        self.tamanio_manual = False
        self.extra.pop("size", None)
        self.ajustar_tamanio()
        self.update()
        return True

    def ajustar_tamanio(self) -> None:
        etiqueta = self.etiqueta
        relleno = self.RELLENO
        alto_extra = ALTO_INDICADORES if self._indicadores else 0
        pedido = self.tamanio_pedido()
        if pedido is not None:
            # El texto se reacomoda al ancho elegido; si no entra a lo alto, el nodo crece.
            ancho_pedido, alto_pedido = pedido
            etiqueta.setTextWidth(ancho_pedido - 2 * relleno)
            alto_texto = etiqueta.boundingRect().height() + 2 * relleno + alto_extra
            ancho, alto = ancho_pedido, max(alto_pedido, alto_texto)
        else:
            etiqueta.setTextWidth(-1)
            if etiqueta.document().idealWidth() > ANCHO_MAXIMO_TEXTO:
                etiqueta.setTextWidth(ANCHO_MAXIMO_TEXTO)
            area = etiqueta.boundingRect()
            ancho, alto = max(area.width(), 40) + 2 * relleno, area.height() + 2 * relleno + alto_extra
        self.prepareGeometryChange()
        if self.pestanias:  # minipestañas de los dientes, al pie (el nodo se estira para que entren)
            anchos = anchos_pestanias(self, self.pestanias)
            if pedido is None:
                ancho = max(ancho, ancho_deseado(anchos, ANCHO_MAXIMO_TEXTO + 2 * relleno))
            self.alto_pestanias = distribuir_pestanias(self.pestanias, anchos, ancho, alto - relleno / 2)
            alto += self.alto_pestanias - relleno / 2
        else:
            self.alto_pestanias = 0.0
        self.setRect(0, 0, ancho, alto)
        etiqueta.setPos(relleno, relleno)
        self.manija.reubicar()
        if self.botones is not None and self.botones.isVisible():
            self.botones.ubicar()
        for conexion in self.conexiones:
            conexion.actualizar()

    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        self._tokens = tokens
        color_texto = tokens["raiz_texto"] if self.es_raiz else tokens["nodo_texto"]
        self.etiqueta.setDefaultTextColor(QColor(color_texto))
        self.update()

    def boundingRect(self) -> QRectF:  # noqa: N802 (API de Qt)
        # Incluye el halo de selección: si no, al moverse deja rastros y la caché lo recorta.
        return self.rect().adjusted(-5, -5, 5, 5)

    def centro(self) -> QPointF:
        return self.mapToScene(self.rect().center())

    def punto_lateral(self, derecho: bool) -> QPointF:
        rect = self.rect()
        x = rect.right() if derecho else rect.left()
        return self.mapToScene(QPointF(x, rect.center().y()))

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        acento = QColor(self._tokens["acento"])
        color_borde = self.color_propio or acento
        relleno = acento if self.es_raiz else QColor(self._tokens["nodo"])
        if nivel_de_detalle(painter) < DETALLE_MINIMO_TEXTO:
            # Muy alejado: un bloque de color, sin bordes redondeados ni texto (mucho más rápido).
            painter.fillRect(self.rect(), color_borde if self.isSelected() or self.es_raiz else relleno.lighter(160))
            return
        painter.setRenderHint(QPainter.Antialiasing)
        seleccionado = self.isSelected()
        if seleccionado:
            halo = QColor(color_borde)
            halo.setAlpha(60)
            painter.setPen(QPen(halo, 7))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(self.rect(), self.RADIO, self.RADIO)
        painter.setPen(QPen(color_borde.lighter(130) if seleccionado else color_borde, 2.6 if seleccionado else 1.6))
        painter.setBrush(QBrush(relleno))
        painter.drawRoundedRect(self.rect(), self.RADIO, self.RADIO)
        if self.color_propio is not None and not self.es_raiz:
            franja = QRectF(self.rect().left() + 3, self.rect().top() + 6, 4, self.rect().height() - 12)
            painter.setPen(Qt.NoPen)
            painter.setBrush(self.color_propio)
            painter.drawRoundedRect(franja, 2, 2)
        if self._indicadores:
            self._pintar_indicadores(painter)

    def _pintar_indicadores(self, painter: QPainter) -> None:
        fuente = QFont(self.etiqueta.font())
        fuente.setBold(False)
        fuente.setPointSizeF(max(6.5, fuente.pointSizeF() * 0.8))
        painter.setFont(fuente)
        x = self.rect().left() + self.RELLENO
        y = self.rect().bottom() - self.RELLENO / 2 - ALTO_INDICADORES + 2
        if self.alto_pestanias:
            y = self.rect().bottom() - self.alto_pestanias - ALTO_INDICADORES + 2
        medidas = painter.fontMetrics()
        for texto, token in self._indicadores:
            color = self._tokens["raiz_texto"] if self.es_raiz else self._tokens.get(token, self._tokens["nodo_texto"])
            painter.setPen(QColor(color))
            ancho = medidas.horizontalAdvance(texto)
            painter.drawText(QRectF(x, y, ancho + 2, ALTO_INDICADORES), Qt.AlignLeft | Qt.AlignVCenter, texto)
            x += ancho + 8

    # --- dientes como minipestañas ---
    def poner_dientes(self, dientes: list[dict[str, Any]]) -> None:
        """Muestra estos dientes (los del mapa con `parentId` de este nodo) como pestañitas al pie."""
        self.dientes = len(dientes)
        self.dientes_info = [{"title": d.get("title"), "icon": d.get("icon")} for d in dientes]
        escena = self.scene()
        for pestania in self.pestanias:
            if escena is not None:
                escena.removeItem(pestania)
            else:
                pestania.setParentItem(None)
        self.pestanias = crear_pestanias(self, self.dientes_info)
        self.refrescar()

    # --- botones al pasar el mouse (como en MindWeaver 1) ---
    def mostrar_botones(self) -> None:
        if self.botones is None:
            self.botones = BotonesNodo(self)
        self.setZValue(2)  # por encima de los vecinos, para que los botones no queden tapados
        self.botones.mostrar()

    def ocultar_botones(self) -> None:
        self.setZValue(0)
        if self.botones is not None:
            self.botones.hide()

    def hoverEnterEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.mostrar_botones()
        super().hoverEnterEvent(evento)

    def hoverLeaveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.ocultar_botones()
        super().hoverLeaveEvent(evento)

    def mousePressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.button() == Qt.LeftButton and not self.etiqueta.editando and not self.fijado:
            self.setCursor(Qt.ClosedHandCursor)
        super().mousePressEvent(evento)

    def mouseReleaseEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.setCursor(self._cursor_normal())
        super().mouseReleaseEvent(evento)

    def mouseDoubleClickEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        # Doble clic abre el editor del nodo (el texto solo se edita con F2 o desde el menú).
        self.setCursor(self._cursor_normal())
        escena = self.scene()
        if evento.button() == Qt.LeftButton and isinstance(escena, EscenaMapa):
            escena.abrir_nodo_pedido.emit(self)

    def itemChange(self, cambio, valor):  # noqa: N802 (API de Qt)
        if cambio == QGraphicsItem.ItemPositionHasChanged:
            for conexion in self.conexiones:
                conexion.actualizar()
        return super().itemChange(cambio, valor)


class ConexionMapa(QGraphicsPathItem):
    """Curva entre un nodo padre (origen) y un hijo (destino).

    `puertos` guarda los puertos de MindWeaver 1 (fromPortId / toPortId / isWireless), si los hay.
    """

    def __init__(self, origen: NodoMapa, destino: NodoMapa, puertos: dict[str, Any] | None = None) -> None:
        super().__init__()
        self.origen, self.destino = origen, destino
        self.puertos = dict(puertos) if isinstance(puertos, dict) else None
        self._forma: QPainterPath | None = None
        self.setZValue(-1)
        origen.conexiones.append(self)
        destino.conexiones.append(self)
        self.actualizar()

    @property
    def inalambrica(self) -> bool:
        return bool(self.puertos and self.puertos.get("isWireless"))

    def aplicar_tema(self, tokens: dict[str, str]) -> None:
        estilo = Qt.DashLine if self.inalambrica else Qt.SolidLine
        self.setPen(QPen(QColor(tokens["conexion"]), 2, estilo, Qt.RoundCap))

    def actualizar(self) -> None:
        hacia_derecha = self.destino.centro().x() >= self.origen.centro().x()
        inicio = self.origen.punto_lateral(derecho=hacia_derecha)
        fin = self.destino.punto_lateral(derecho=not hacia_derecha)
        medio = (fin.x() - inicio.x()) / 2
        camino = QPainterPath(inicio)
        camino.cubicTo(QPointF(inicio.x() + medio, inicio.y()), QPointF(fin.x() - medio, fin.y()), fin)
        self._forma = None
        self.setPath(camino)

    def boundingRect(self) -> QRectF:  # noqa: N802 (API de Qt)
        margen = ANCHO_CLIC_CONEXION / 2
        return self.path().boundingRect().adjusted(-margen, -margen, margen, margen)

    def shape(self) -> QPainterPath:
        # Más ancha que la línea dibujada, para poder hacerle clic derecho sin puntería fina.
        if self._forma is None:
            trazo = QPainterPathStroker()
            trazo.setWidth(ANCHO_CLIC_CONEXION)
            self._forma = trazo.createStroke(self.path())
        return self._forma

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        if nivel_de_detalle(painter) < DETALLE_MINIMO_TEXTO:
            # Alejado: línea recta sin antialiasing.
            painter.setPen(self.pen())
            inicio = self.path().elementAt(0)
            painter.drawLine(QPointF(inicio.x, inicio.y), self.path().currentPosition())
            return
        painter.setRenderHint(QPainter.Antialiasing)
        super().paint(painter, opcion, widget)

    def desconectar(self) -> None:
        for nodo in (self.origen, self.destino):
            if self in nodo.conexiones:
                nodo.conexiones.remove(self)


class EscenaMapa(QGraphicsScene):
    # Un nodo pidió abrir su editor (doble clic). La vista lo atiende.
    abrir_nodo_pedido = Signal(object)
    # Un botón o minipestaña pidió el editor en la pestaña Dientes: (nodo, índice del diente; -1 = uno nuevo).
    abrir_dientes_pedido = Signal(object, int)

    def __init__(self, datos: dict[str, Any] | None = None) -> None:
        super().__init__(-MARGEN_ESCENA, -MARGEN_ESCENA, 2 * MARGEN_ESCENA, 2 * MARGEN_ESCENA)
        self._tokens = dict(TOKENS_POR_DEFECTO)
        self._nodos: list[NodoMapa] = []
        self.extra_mapa: dict[str, Any] = {}
        self.raiz: NodoMapa
        if not (datos and self.cargar(datos)):
            self.raiz = self.agregar_nodo("Idea central", QPointF(-70, -22), es_raiz=True)

    # --- consultas ---
    def nodos(self) -> list[NodoMapa]:
        return list(self._nodos)

    def cantidad_nodos(self) -> int:
        return len(self._nodos)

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
        self,
        texto: str,
        posicion: QPointF,
        padre: NodoMapa | None = None,
        es_raiz: bool = False,
        extra: dict[str, Any] | None = None,
    ) -> NodoMapa:
        nodo = NodoMapa(texto, posicion, es_raiz, extra)
        nodo.aplicar_tema(self._tokens)
        self.addItem(nodo)
        self._nodos.append(nodo)
        if padre is not None:
            self.conectar(padre, nodo)
        self._agrandar_para(nodo.sceneBoundingRect())
        return nodo

    def conectar(self, origen: NodoMapa, destino: NodoMapa, puertos: dict[str, Any] | None = None) -> ConexionMapa:
        conexion = ConexionMapa(origen, destino, puertos)
        conexion.aplicar_tema(self._tokens)
        self.addItem(conexion)
        return conexion

    def _agrandar_para(self, rect: QRectF) -> None:
        actual = self.sceneRect()
        if not actual.contains(rect):
            self.setSceneRect(actual.united(rect.adjusted(-MARGEN_ESCENA, -MARGEN_ESCENA, MARGEN_ESCENA, MARGEN_ESCENA)))

    def _seleccionar_solo(self, nodo: NodoMapa) -> None:
        self.clearSelection()
        nodo.setSelected(True)

    def agregar_hijo(self, padre: NodoMapa | None = None, editar: bool = True) -> NodoMapa:
        padre = padre or self.seleccionado() or self.raiz
        hijos = self.hijos_de(padre)
        hacia_izquierda = not padre.es_raiz and padre.centro().x() < self.raiz.centro().x()
        if hijos:
            y = max(h.pos().y() + h.rect().height() for h in hijos) + SEPARACION_VERTICAL
        else:
            y = padre.pos().y()
        hijo = self.agregar_nodo("Nuevo nodo", QPointF(0, y), padre)
        if hacia_izquierda:
            x = padre.pos().x() - SEPARACION_HORIZONTAL - hijo.rect().width()
        else:
            x = padre.pos().x() + padre.rect().width() + SEPARACION_HORIZONTAL
        hijo.setPos(x, y)
        self._agrandar_para(hijo.sceneBoundingRect())
        self._seleccionar_solo(hijo)
        if editar:
            hijo.etiqueta.empezar_edicion()
        return hijo

    def agregar_nodo_suelto(self, centro: QPointF, editar: bool = True) -> NodoMapa:
        """Un nodo sin padre, centrado en `centro` (después se puede conectar)."""
        nodo = self.agregar_nodo("Nuevo nodo", centro)
        nodo.setPos(centro - QPointF(nodo.rect().width() / 2, nodo.rect().height() / 2))
        self._agrandar_para(nodo.sceneBoundingRect())
        self._seleccionar_solo(nodo)
        if editar:
            nodo.etiqueta.empezar_edicion()
        return nodo

    def agregar_hermano(self, editar: bool = True) -> NodoMapa:
        actual = self.seleccionado()
        padre = self.padre_de(actual) if actual and not actual.es_raiz else None
        return self.agregar_hijo(padre or self.raiz, editar)

    def eliminar_seleccionados(self) -> int:
        """Borra los nodos elegidos con toda su rama. La idea central no se borra."""
        pendientes = [n for n in self.selectedItems() if isinstance(n, NodoMapa) and not n.es_raiz]
        a_borrar: list[NodoMapa] = []
        vistos: set[int] = set()
        while pendientes:  # sin recursión: aguanta ramas profundas y ciclos de mapas del 1
            nodo = pendientes.pop()
            if id(nodo) in vistos or nodo.es_raiz:
                continue
            vistos.add(id(nodo))
            a_borrar.append(nodo)
            pendientes.extend(self.hijos_de(nodo))
        for nodo in a_borrar:
            for conexion in list(nodo.conexiones):
                conexion.desconectar()
                if conexion.scene() is self:
                    self.removeItem(conexion)
            self.removeItem(nodo)
            self._nodos.remove(nodo)
        return len(a_borrar)

    def cambiar_dato(self, nodos: list[NodoMapa], clave: str, valor: Any) -> None:
        """Cambia un dato del nodo (formato del 1: `isComplete`, `isPinned`, `color`…) en varios a la vez."""
        for nodo in nodos:
            nodo.extra[clave] = valor
            nodo.refrescar()

    # --- conexiones ---
    @staticmethod
    def conexion_entre(a: NodoMapa, b: NodoMapa) -> ConexionMapa | None:
        return next((c for c in a.conexiones if {id(c.origen), id(c.destino)} == {id(a), id(b)}), None)

    def conectar_nodos(self, origen: NodoMapa, destino: NodoMapa) -> ConexionMapa | None:
        """Conecta dos nodos si no lo estaban ya. Devuelve la conexión nueva (o None)."""
        if origen is destino or self.conexion_entre(origen, destino) is not None:
            return None
        return self.conectar(origen, destino)

    def eliminar_conexion(self, conexion: ConexionMapa) -> None:
        conexion.desconectar()
        if conexion.scene() is self:
            self.removeItem(conexion)

    def alternar_inalambrica(self, conexion: ConexionMapa) -> None:
        puertos = dict(conexion.puertos or {})
        puertos["isWireless"] = not conexion.inalambrica
        conexion.puertos = puertos
        conexion.aplicar_tema(self._tokens)

    def insertar_nodo_en(self, conexion: ConexionMapa, editar: bool = True) -> NodoMapa:
        """Parte la conexión en dos con un nodo nuevo en el medio (respeta los puertos del 1)."""
        origen, destino, puertos = conexion.origen, conexion.destino, dict(conexion.puertos or {})
        medio = (origen.centro() + destino.centro()) / 2
        self.eliminar_conexion(conexion)
        nuevo = self.agregar_nodo("Nuevo nodo", medio)
        nuevo.setPos(medio - QPointF(nuevo.rect().width() / 2, nuevo.rect().height() / 2))
        inalambrica = {"isWireless": True} if puertos.get("isWireless") else {}
        salida = {"fromPortId": puertos["fromPortId"]} if puertos.get("fromPortId") else {}
        entrada = {"toPortId": puertos["toPortId"]} if puertos.get("toPortId") else {}
        self.conectar(origen, nuevo, {**salida, **inalambrica} or None)
        self.conectar(nuevo, destino, {**entrada, **inalambrica} or None)
        self._seleccionar_solo(nuevo)
        if editar:
            nuevo.etiqueta.empezar_edicion()
        return nuevo

    def agregar_padre(self, nodo: NodoMapa, editar: bool = True) -> NodoMapa | None:
        """Mete un nodo nuevo entre `nodo` y su padre; si `nodo` es suelto, el nuevo queda como su padre.

        La rama de `nodo` se corre hacia afuera para hacerle lugar. La idea central no lleva padre (None).
        """
        if nodo.es_raiz or nodo.scene() is not self:
            return None
        padre = self.padre_de(nodo)
        if padre is not None:
            hacia_derecha = nodo.centro().x() >= padre.centro().x()
            conexion = next(c for c in nodo.conexiones if c.origen is padre and c.destino is nodo)
            nuevo = self.insertar_nodo_en(conexion, editar=False)
        else:
            hacia_derecha = nodo.centro().x() >= self.raiz.centro().x()
            nuevo = self.agregar_nodo("Nuevo nodo", nodo.centro())
            self.conectar(nuevo, nodo)
        # El nuevo ocupa el lugar del nodo y la rama se corre un paso hacia afuera.
        paso = nuevo.rect().width() + SEPARACION_HORIZONTAL
        y = nodo.centro().y() - nuevo.rect().height() / 2
        if padre is not None:
            x = nodo.pos().x() if hacia_derecha else nodo.pos().x() + nodo.rect().width() - nuevo.rect().width()
            self._correr_rama(nodo, paso if hacia_derecha else -paso, {id(nuevo), id(padre)})
        else:
            x = nodo.pos().x() - paso if hacia_derecha else nodo.pos().x() + nodo.rect().width() + SEPARACION_HORIZONTAL
        nuevo.setPos(x, y)
        self._agrandar_para(nuevo.sceneBoundingRect())
        self._seleccionar_solo(nuevo)
        if editar:
            nuevo.etiqueta.empezar_edicion()
        return nuevo

    def _correr_rama(self, nodo: NodoMapa, dx: float, excluidos: set[int]) -> None:
        pendientes, vistos = [nodo], set(excluidos)
        while pendientes:  # sin recursión: los mapas del 1 pueden tener ciclos
            actual = pendientes.pop()
            if id(actual) in vistos:
                continue
            vistos.add(id(actual))
            actual.moveBy(dx, 0)
            self._agrandar_para(actual.sceneBoundingRect())
            pendientes.extend(self.hijos_de(actual))

    # --- dientes (archivos adjuntos a un nodo, `mininodes` del 1) ---
    def _todos_los_dientes(self) -> list[Any]:
        lista = self.extra_mapa.get("mininodes")
        return lista if isinstance(lista, list) else []

    def dientes_de(self, nodo: NodoMapa) -> list[dict[str, Any]]:
        id_nodo = nodo.extra.get("id")
        if not es_id(id_nodo):
            return []
        return [dict(m) for m in self._todos_los_dientes() if isinstance(m, dict) and m.get("parentId") == id_nodo]

    def id_de(self, nodo: NodoMapa) -> int:
        """El id del nodo en el archivo; si no tiene (nodo nuevo), le asigna uno libre."""
        otros = {n.extra.get("id") for n in self._nodos if n is not nodo}
        actual = nodo.extra.get("id")
        if es_id(actual) and actual not in otros:
            return actual
        nuevo = max((i for i in otros if es_id(i)), default=0) + 1
        nodo.extra["id"] = nuevo
        return nuevo

    def reemplazar_dientes(self, nodo: NodoMapa, dientes: list[dict[str, Any]]) -> None:
        """Deja al nodo con exactamente estos dientes (los nuevos reciben id)."""
        if not dientes and not es_id(nodo.extra.get("id")):
            nodo.poner_dientes([])
            return
        id_nodo = self.id_de(nodo)
        otros = [m for m in self._todos_los_dientes() if not (isinstance(m, dict) and m.get("parentId") == id_nodo)]
        ids_otros = {m.get("id") for m in otros if isinstance(m, dict) and es_id(m.get("id"))}
        siguiente = max(ids_otros | {d.get("id") for d in dientes if es_id(d.get("id"))}, default=0) + 1
        propios = []
        for diente in dientes:
            diente = dict(diente)
            diente["parentId"] = id_nodo
            if not es_id(diente.get("id")) or diente["id"] in ids_otros:
                diente["id"] = siguiente
                siguiente += 1
            diente.setdefault("pos", {"x": 0, "y": 0})
            propios.append(diente)
        self.extra_mapa["mininodes"] = otros + propios
        nodo.poner_dientes(propios)

    def _contar_dientes(self) -> None:
        por_nodo: dict[int, list[dict[str, Any]]] = {}
        for diente in self._todos_los_dientes():
            if isinstance(diente, dict) and es_id(diente.get("parentId")):
                por_nodo.setdefault(diente["parentId"], []).append(diente)
        if not por_nodo:
            return
        for nodo in self._nodos:
            propios = por_nodo.get(nodo.extra.get("id"), []) if es_id(nodo.extra.get("id")) else []
            if propios:
                nodo.poner_dientes(propios)

    # --- ordenar ---
    def ordenar(self) -> int:
        """Acomoda el árbol que sale de la idea central: mitad de las ramas a cada lado.

        Devuelve cuántos nodos acomodó. Los nodos sueltos (sin camino desde la raíz) no se tocan.
        """
        arbol: dict[int, list[NodoMapa]] = {}
        vistos = {id(self.raiz)}
        cola = [self.raiz]
        while cola:
            nodo = cola.pop(0)
            arbol[id(nodo)] = []
            for hijo in self.hijos_de(nodo):
                if id(hijo) not in vistos:
                    vistos.add(id(hijo))
                    arbol[id(nodo)].append(hijo)
                    cola.append(hijo)

        alturas: dict[int, float] = {}
        for nodo in reversed(self._orden_bfs(arbol)):
            hijos = arbol[id(nodo)]
            suma = sum(alturas[id(h)] for h in hijos) + SEPARACION_VERTICAL * max(len(hijos) - 1, 0)
            alturas[id(nodo)] = max(nodo.rect().height(), suma)

        raiz = self.raiz
        raiz.setPos(-raiz.rect().width() / 2, -raiz.rect().height() / 2)
        derecha: list[NodoMapa] = []
        izquierda: list[NodoMapa] = []
        alto_der = alto_izq = 0.0
        for hijo in arbol[id(raiz)]:
            if alto_der <= alto_izq:
                derecha.append(hijo)
                alto_der += alturas[id(hijo)]
            else:
                izquierda.append(hijo)
                alto_izq += alturas[id(hijo)]
        self._ubicar_hijos(raiz, derecha, arbol, alturas, hacia_derecha=True)
        self._ubicar_hijos(raiz, izquierda, arbol, alturas, hacia_derecha=False)
        for nodo in self._nodos:
            for conexion in nodo.conexiones:
                conexion.actualizar()
        self._agrandar_para(self.itemsBoundingRect())
        return len(arbol)

    def _orden_bfs(self, arbol: dict[int, list[NodoMapa]]) -> list[NodoMapa]:
        orden, cola = [], [self.raiz]
        while cola:
            nodo = cola.pop(0)
            orden.append(nodo)
            cola.extend(arbol[id(nodo)])
        return orden

    def _ubicar_hijos(
        self, padre: NodoMapa, hijos: list[NodoMapa], arbol, alturas, hacia_derecha: bool
    ) -> None:
        pila = [(padre, hijos)]
        while pila:
            padre, hijos = pila.pop()
            if not hijos:
                continue
            total = sum(alturas[id(h)] for h in hijos) + SEPARACION_VERTICAL * (len(hijos) - 1)
            y = padre.pos().y() + padre.rect().height() / 2 - total / 2
            for hijo in hijos:
                alto = alturas[id(hijo)]
                if hacia_derecha:
                    x = padre.pos().x() + padre.rect().width() + SEPARACION_HORIZONTAL
                else:
                    x = padre.pos().x() - SEPARACION_HORIZONTAL - hijo.rect().width()
                hijo.setPos(x, y + alto / 2 - hijo.rect().height() / 2)
                y += alto + SEPARACION_VERTICAL
                pila.append((hijo, arbol[id(hijo)]))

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
        nodos = self._nodos
        indices = {id(n): i for i, n in enumerate(nodos)}
        conexiones = []
        for n in nodos:
            for c in n.conexiones:
                if c.origen is n and id(c.destino) in indices:
                    fila: list[Any] = [indices[id(c.origen)], indices[id(c.destino)]]
                    if c.puertos:
                        fila.append(c.puertos)
                    conexiones.append(fila)
        datos_nodos = []
        for n in nodos:
            dato: dict[str, Any] = {
                "texto": n.texto,
                "x": n.pos().x(),
                "y": n.pos().y(),
                "raiz": n.es_raiz,
                "ancho": round(n.rect().width()),
                "alto": round(n.rect().height()),
            }
            if n.tamanio_manual:
                dato["tamanio_manual"] = True  # el tamaño está en extra["size"]
            if n.extra:
                dato["extra"] = n.extra
            datos_nodos.append(dato)
        datos: dict[str, Any] = {"formato": FORMATO_MAPA, "nodos": datos_nodos, "conexiones": conexiones}
        if self.extra_mapa:
            datos["extra_mapa"] = self.extra_mapa
        return datos

    def cargar(self, datos: dict[str, Any]) -> bool:
        """Arma el mapa desde un dict. Devuelve False si los datos no sirven (y no toca nada)."""
        try:
            nodos_datos = list(datos["nodos"])
            conexiones = [(int(fila[0]), int(fila[1]), fila[2] if len(fila) > 2 else None)
                          for fila in datos.get("conexiones", [])]
            if not any(n.get("raiz") for n in nodos_datos):
                return False
            nodos_listos = [
                (str(d.get("texto", "")), QPointF(float(d.get("x", 0)), float(d.get("y", 0))), bool(d.get("raiz")),
                 d.get("extra") if isinstance(d.get("extra"), dict) else None, bool(d.get("tamanio_manual")))
                for d in nodos_datos
            ]
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            return False
        extra_mapa = datos.get("extra_mapa")
        self.extra_mapa = dict(extra_mapa) if isinstance(extra_mapa, dict) else {}
        nodos: list[NodoMapa] = []
        raiz_elegida = False
        for texto, posicion, es_raiz, extra, tamanio_manual in nodos_listos:
            es_raiz = es_raiz and not raiz_elegida  # una sola idea central
            nodo = NodoMapa(texto, posicion, es_raiz, extra, tamanio_manual)
            nodo.aplicar_tema(self._tokens)
            self.addItem(nodo)
            nodos.append(nodo)
            if es_raiz:
                self.raiz = nodo
                raiz_elegida = True
        self._nodos = nodos
        for origen, destino, puertos in conexiones:
            if 0 <= origen < len(nodos) and 0 <= destino < len(nodos) and origen != destino:
                self.conectar(nodos[origen], nodos[destino], puertos)
        for decoracion in crear_decoraciones(self.extra_mapa.get("canvasObjects")):
            self.addItem(decoracion)
        self._contar_dientes()
        self._agrandar_para(self.itemsBoundingRect())
        if datos.get("ordenar"):
            self.ordenar()
        return True


class VistaMapa(QGraphicsView):
    """Vista del lienzo: rueda = zoom, botón del medio = mover el lienzo, clic derecho = menú.

    Doble clic o Enter sobre un nodo abren su editor. `ruta` es el archivo .json del que salió
    el mapa (None si nunca se guardó).
    """

    def __init__(self, escena: EscenaMapa, ruta: str | None = None) -> None:
        super().__init__(escena)
        self.escena = escena
        self.ruta = ruta
        self.setRenderHint(QPainter.TextAntialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setRubberBandSelectionMode(Qt.IntersectsItemShape)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setOptimizationFlags(QGraphicsView.DontAdjustForAntialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._paneo_desde: QPointF | None = None
        self._conectando_desde: NodoMapa | None = None
        self._linea_guia: QGraphicsLineItem | None = None
        escena.abrir_nodo_pedido.connect(self._abrir_despues)
        escena.abrir_dientes_pedido.connect(self._abrir_dientes_despues)
        self.centerOn(escena.raiz)

    # --- editor de nodo y menú contextual ---
    def _abrir_despues(self, nodo: NodoMapa) -> None:
        # Se abre al terminar el evento del mouse: si no, el soltar del doble clic queda en el aire.
        QTimer.singleShot(0, lambda: self.abrir_nodo(nodo))

    def _abrir_dientes_despues(self, nodo: NodoMapa, indice: int) -> None:
        if indice < 0:
            QTimer.singleShot(0, lambda: self.abrir_nodo(nodo, pestania="dientes", nuevo_diente=True))
        else:
            QTimer.singleShot(0, lambda: self.abrir_nodo(nodo, pestania="dientes", diente=indice))

    def abrir_nodo(
        self,
        nodo: NodoMapa | None = None,
        pestania: str | None = None,
        nuevo_diente: bool = False,
        diente: int | None = None,
    ) -> bool:
        """Abre el editor del nodo (o del elegido); `diente` elige ese diente en la pestaña Dientes.

        Devuelve False si no hay nodo.
        """
        nodo = nodo or self.escena.seleccionado()
        if nodo is None or nodo.scene() is not self.escena:
            return False
        self.crear_dialogo(nodo, pestania, nuevo_diente, diente).exec()
        return True

    def crear_dialogo(self, nodo: NodoMapa, pestania: str | None = None, nuevo_diente: bool = False,
                      diente: int | None = None):
        from mindweaver2.modules.mapa.editor_nodo import DialogoNodo  # evita la importación circular

        return DialogoNodo(self.escena, nodo, self.window(), pestania=pestania, nuevo_diente=nuevo_diente, diente=diente)

    def contextMenuEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        item = self.itemAt(evento.pos())
        if isinstance(item, EtiquetaNodo) and item.editando:
            super().contextMenuEvent(evento)  # mientras se escribe: el menú de texto (copiar, pegar…)
            return
        from mindweaver2.modules.mapa.menus import crear_menu  # evita la importación circular

        self.cancelar_conexion()
        menu = crear_menu(self, item, self.mapToScene(evento.pos()))
        menu.exec(evento.globalPos())
        evento.accept()

    # --- conectar dos nodos a mano ---
    @property
    def conectando(self) -> bool:
        return self._conectando_desde is not None

    def empezar_conexion(self, origen: NodoMapa) -> None:
        """El próximo clic en otro nodo lo conecta con `origen` (Escape o clic en el vacío cancelan)."""
        self.cancelar_conexion()
        self._conectando_desde = origen
        linea = QGraphicsLineItem(QLineF(origen.centro(), origen.centro()))
        color = QColor(self.escena._tokens["acento"])
        linea.setPen(QPen(color, 2, Qt.DashLine, Qt.RoundCap))
        linea.setZValue(10)
        self.escena.addItem(linea)
        self._linea_guia = linea
        self.viewport().setCursor(Qt.CrossCursor)

    def cancelar_conexion(self) -> None:
        if self._linea_guia is not None and self._linea_guia.scene() is self.escena:
            self.escena.removeItem(self._linea_guia)
        self._linea_guia = None
        self._conectando_desde = None
        self.viewport().unsetCursor()

    def _terminar_conexion(self, posicion_vista) -> None:
        origen = self._conectando_desde
        destino = self._nodo_en(posicion_vista)
        self.cancelar_conexion()
        if origen is not None and destino is not None and self.escena.conectar_nodos(origen, destino):
            self.escena._seleccionar_solo(destino)

    def _nodo_en(self, posicion_vista) -> NodoMapa | None:
        # No alcanza con itemAt: la línea guía termina justo bajo el cursor y queda encima del nodo.
        for item in self.items(posicion_vista):
            if item is self._linea_guia:
                continue
            while item is not None and not isinstance(item, NodoMapa):
                item = item.parentItem()
            if item is not None:
                return item
        return None

    def keyPressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if self.conectando and evento.key() == Qt.Key_Escape:
            self.cancelar_conexion()
            return
        sin_modificadores = not (evento.modifiers() & ~Qt.KeypadModifier)
        if evento.key() in (Qt.Key_Return, Qt.Key_Enter) and sin_modificadores and self.escena.focusItem() is None:
            if self.abrir_nodo():
                return
        super().keyPressEvent(evento)

    def zoom_actual(self) -> float:
        return self.transform().m11()

    def _escalar(self, factor: float) -> None:
        nuevo = self.zoom_actual() * factor
        if nuevo < ZOOM_MINIMO:
            factor = ZOOM_MINIMO / self.zoom_actual()
        elif nuevo > ZOOM_MAXIMO:
            factor = ZOOM_MAXIMO / self.zoom_actual()
        if abs(factor - 1) > 1e-6:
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
        elif self.zoom_actual() < ZOOM_MINIMO:
            self._escalar(1)  # lo lleva al mínimo permitido
            self.centerOn(area.center())

    def wheelEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._escalar(1.15 if evento.angleDelta().y() > 0 else 1 / 1.15)

    def mousePressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if self.conectando and evento.button() != Qt.MiddleButton:
            if evento.button() == Qt.LeftButton:
                self._terminar_conexion(evento.position().toPoint())
            else:
                self.cancelar_conexion()
            return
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
        if self._linea_guia is not None and self._conectando_desde is not None:
            punta = self.mapToScene(evento.position().toPoint())
            self._linea_guia.setLine(QLineF(self._conectando_desde.centro(), punta))
        super().mouseMoveEvent(evento)

    def mouseDoubleClickEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if self.conectando:
            return
        super().mouseDoubleClickEvent(evento)

    def mouseReleaseEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.button() == Qt.MiddleButton and self._paneo_desde is not None:
            self._paneo_desde = None
            self.viewport().unsetCursor()
            return
        super().mouseReleaseEvent(evento)
