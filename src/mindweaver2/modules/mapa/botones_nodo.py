"""Botoncitos alrededor del nodo al pasarle el mouse y minipestañas de sus dientes (como MindWeaver 1).

Botones (aparecen en hover, se esconden al salir):
- a los costados, a media altura: ➕ padre (el nodo «antes») y ➕ hijo (el nodo «después»); el hijo va
  del lado hacia el que crece la rama (a la izquierda de la idea central, se invierten);
- abajo, en la esquina del lado de los hijos: ➕ hermano;
- abajo al centro (celeste, como en el 1): ➕ diente;
- arriba a la derecha: 📌 fijar y 🗑 eliminar con su rama.

Minipestañas: los dientes se ven como pestañitas pegadas al pie del nodo; un clic abre el editor del
nodo en la pestaña Dientes con ese diente elegido.

No importa `lienzo` (evita la importación circular): trabaja con el nodo y su escena por sus métodos.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QGraphicsItem, QStyleOptionGraphicsItem

from mindweaver2.core.logger import log_error

if TYPE_CHECKING:
    from mindweaver2.modules.mapa.lienzo import NodoMapa

RADIO_BOTON = 9
DETALLE_MINIMO = 0.3  # más alejado que esto no se dibujan (igual que el texto de los nodos)

ALTO_PESTANIA = 20
SEPARACION_PESTANIAS = 4
MARGEN_PESTANIAS = 6
ANCHO_MAXIMO_PESTANIA = 120
MAXIMO_PESTANIAS = 6  # si hay más, la última es «+N» y abre el editor
ICONOS_DIENTE = {
    "txt": "📄", "py": "🐍", "js": "📜", "html": "🌐", "css": "🎨", "json": "🧾",
    "bat": "⚙️", "cmd": "⚙️", "ps1": "⚙️", "php": "🐘", "generic": "📄",
}

# id → (ícono, ayuda, token de color)
BOTONES: dict[str, tuple[str, str, str]] = {
    "padre": ("+", "Agregar padre (un nodo antes)", "exito"),
    "hijo": ("+", "Agregar hijo (un nodo después)  ·  Tab", "exito"),
    "hermano": ("+", "Agregar hermano  ·  Ctrl+Enter", "exito"),
    "diente": ("+", "Agregar diente", "diente"),
    "fijar": ("📌", "Fijar / soltar (un nodo fijado no se mueve)", "acento"),
    "eliminar": ("🗑", "Eliminar con su rama  ·  Supr", "peligro"),
}
SOLO_SI_NO_ES_RAIZ = {"padre", "hermano", "eliminar"}


def nivel_de_detalle(painter: QPainter) -> float:
    return QStyleOptionGraphicsItem.levelOfDetailFromTransform(painter.worldTransform())


def _color(nodo: NodoMapa, token: str) -> QColor:
    return QColor(nodo._tokens.get(token) or nodo._tokens["acento"])


def ejecutar(nodo: NodoMapa, id_boton: str) -> None:
    """Hace lo que dice el botón `id_boton` sobre `nodo`."""
    escena = nodo.scene()
    if escena is None:
        return
    if id_boton == "hijo":
        escena.agregar_hijo(nodo)
    elif id_boton == "padre":
        escena.agregar_padre(nodo)
    elif id_boton == "hermano":
        escena._seleccionar_solo(nodo)
        escena.agregar_hermano()
    elif id_boton == "diente":
        escena.abrir_dientes_pedido.emit(nodo, -1)
    elif id_boton == "fijar":
        escena.cambiar_dato([nodo], "isPinned", not nodo.fijado)
    elif id_boton == "eliminar":
        escena._seleccionar_solo(nodo)
        escena.eliminar_seleccionados()


class _ItemClicable(QGraphicsItem):
    """Base de botones y pestañas: se resalta con el mouse y hace su acción al soltar el clic encima.

    La acción corre al terminar el evento (puede borrar el nodo, y con él a este ítem).
    """

    def __init__(self, padre: QGraphicsItem, ayuda: str) -> None:
        super().__init__(padre)
        self.encima = False
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.LeftButton)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(ayuda)

    def pulsar(self) -> None:
        raise NotImplementedError

    def _pulsar_seguro(self) -> None:
        try:
            self.pulsar()
        except RuntimeError as error:  # el ítem ya no existe (lo borró otra acción)
            log_error(f"No se pudo usar el botón del nodo: {error}", con_traza=True)

    def hoverEnterEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.encima = True
        self.update()

    def hoverLeaveEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.encima = False
        self.update()

    def mousePressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        evento.accept()  # que el nodo no se arrastre ni cambie la selección

    def mouseReleaseEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if self.boundingRect().contains(evento.pos()):
            QTimer.singleShot(0, self._pulsar_seguro)

    def mouseDoubleClickEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        evento.accept()  # un doble clic rápido no abre el editor del nodo


class BotonNodo(_ItemClicable):
    """Botón redondo (como los del 1): fondo de color, un «+» o un ícono blanco."""

    def __init__(self, padre: QGraphicsItem, nodo: NodoMapa, id_boton: str) -> None:
        icono, ayuda, token = BOTONES[id_boton]
        super().__init__(padre, ayuda)
        self.nodo, self.id_boton, self.icono, self.token = nodo, id_boton, icono, token

    def pulsar(self) -> None:
        ejecutar(self.nodo, self.id_boton)

    def boundingRect(self) -> QRectF:  # noqa: N802 (API de Qt)
        lado = RADIO_BOTON + 2
        return QRectF(-lado, -lado, 2 * lado, 2 * lado)

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        if nivel_de_detalle(painter) < DETALLE_MINIMO:
            return
        painter.setRenderHint(QPainter.Antialiasing)
        fondo = _color(self.nodo, self.token)
        if self.id_boton == "fijar" and self.nodo.fijado:
            fondo = fondo.darker(130)
        radio = RADIO_BOTON + (1.5 if self.encima else 0)
        painter.setPen(QPen(fondo.darker(150), 1))
        painter.setBrush(fondo.lighter(120) if self.encima else fondo)
        painter.drawEllipse(QPointF(0, 0), radio, radio)
        color_icono = _color(self.nodo, "boton_nodo_texto")
        if self.icono == "+":
            brazo = radio * 0.5
            painter.setPen(QPen(color_icono, 2, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(QPointF(-brazo, 0), QPointF(brazo, 0))
            painter.drawLine(QPointF(0, -brazo), QPointF(0, brazo))
            return
        fuente = QFont(painter.font())
        fuente.setPixelSize(int(radio))
        painter.setFont(fuente)
        painter.setPen(color_icono)
        painter.drawText(QRectF(-radio, -radio, 2 * radio, 2 * radio), Qt.AlignCenter, self.icono)


class BotonesNodo(QGraphicsItem):
    """Contenedor invisible con los botones del nodo. Se crea la primera vez que el mouse pasa por el nodo."""

    def __init__(self, nodo: NodoMapa) -> None:
        super().__init__(nodo)
        self.nodo = nodo
        self.setFlag(QGraphicsItem.ItemHasNoContents, True)
        self.botones = {id_boton: BotonNodo(self, nodo, id_boton) for id_boton in BOTONES}
        self.hide()

    def boundingRect(self) -> QRectF:  # noqa: N802 (API de Qt)
        return QRectF()

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        return

    def mostrar(self) -> None:
        self.ubicar()
        self.show()

    def ubicar(self) -> None:
        nodo = self.nodo
        rect = nodo.rect()
        escena = nodo.scene()
        raiz = getattr(escena, "raiz", None)
        hijos_a_la_izquierda = (
            not nodo.es_raiz and raiz is not None and nodo.centro().x() < raiz.centro().x()
        )
        lado_hijo = rect.left() if hijos_a_la_izquierda else rect.right()
        lado_padre = rect.right() if hijos_a_la_izquierda else rect.left()
        posiciones = {
            "hijo": QPointF(lado_hijo, rect.center().y()),
            "padre": QPointF(lado_padre, rect.center().y()),
            # Hermano: abajo, entre el centro (diente) y la esquina, que es de la manija de tamaño.
            "hermano": QPointF(
                rect.center().x() + (-1 if hijos_a_la_izquierda else 1) * (2 * RADIO_BOTON + 6), rect.bottom()
            ),
            "diente": QPointF(rect.center().x(), rect.bottom()),
            "eliminar": QPointF(rect.right() - 14, rect.top()),
            "fijar": QPointF(rect.right() - 14 - 2 * RADIO_BOTON - 5, rect.top()),
        }
        for id_boton, boton in self.botones.items():
            boton.setPos(posiciones[id_boton])
            boton.setVisible(not (nodo.es_raiz and id_boton in SOLO_SI_NO_ES_RAIZ))
            boton.encima = False

    def visibles(self) -> list[str]:
        return [i for i, b in self.botones.items() if self.isVisible() and b.isVisible()]


class PestaniaDiente(_ItemClicable):
    """Minipestaña de un diente pegada al pie del nodo: ícono del tipo y nombre (recortado)."""

    def __init__(self, nodo: NodoMapa, indice: int, icono: str, texto: str, ayuda: str) -> None:
        super().__init__(nodo, ayuda)
        self.nodo, self.indice, self.icono, self.texto = nodo, indice, icono, texto
        self.rect = QRectF(0, 0, 40, ALTO_PESTANIA)

    def pulsar(self) -> None:
        escena = self.nodo.scene()
        if escena is not None:
            escena.abrir_dientes_pedido.emit(self.nodo, self.indice)

    def boundingRect(self) -> QRectF:  # noqa: N802 (API de Qt)
        return self.rect.adjusted(-1, -1, 1, 1)

    def paint(self, painter: QPainter, opcion, widget=None) -> None:
        if nivel_de_detalle(painter) < DETALLE_MINIMO:
            return
        painter.setRenderHint(QPainter.Antialiasing)
        fondo = QColor(self.nodo._tokens["nodo"])
        fondo = fondo.lighter(135) if fondo.lightness() < 128 else fondo.darker(108)
        borde = _color(self.nodo, "acento") if self.encima else fondo.darker(125)
        painter.setPen(QPen(borde, 1))
        painter.setBrush(fondo.lighter(115) if self.encima else fondo)
        painter.drawRoundedRect(self.rect, 5, 5)
        painter.setFont(fuente_pestanias(self.nodo))
        painter.setPen(_color(self.nodo, "nodo_texto"))
        texto = f"{self.icono} {self.texto}".strip()
        medidas = QFontMetricsF(painter.font())
        recortado = medidas.elidedText(texto, Qt.ElideRight, self.rect.width() - 10)
        painter.drawText(self.rect.adjusted(5, 0, -5, 0), Qt.AlignLeft | Qt.AlignVCenter, recortado)


def fuente_pestanias(nodo: NodoMapa) -> QFont:
    fuente = QFont(nodo.etiqueta.font())
    fuente.setBold(False)
    fuente.setPointSizeF(max(6.5, fuente.pointSizeF() * 0.78))
    return fuente


def crear_pestanias(nodo: NodoMapa, dientes: list[dict[str, Any]]) -> list[PestaniaDiente]:
    """Una pestaña por diente (hasta MAXIMO_PESTANIAS; si sobran, la última dice «+N»)."""
    pestanias = []
    mostrar = dientes if len(dientes) <= MAXIMO_PESTANIAS else dientes[: MAXIMO_PESTANIAS - 1]
    for indice, diente in enumerate(mostrar):
        titulo = str(diente.get("title") or "sin nombre")
        icono = ICONOS_DIENTE.get(str(diente.get("icon") or "generic"), ICONOS_DIENTE["generic"])
        pestanias.append(PestaniaDiente(nodo, indice, icono, titulo, f"🦷 {titulo} — clic para abrirlo"))
    if len(dientes) > len(mostrar):
        sobran = len(dientes) - len(mostrar)
        pestanias.append(PestaniaDiente(nodo, len(mostrar), "", f"+{sobran}", f"🦷 {sobran} dientes más — clic para verlos"))
    return pestanias


def anchos_pestanias(nodo: NodoMapa, pestanias: list[PestaniaDiente]) -> list[float]:
    medidas = QFontMetricsF(fuente_pestanias(nodo))
    return [min(ANCHO_MAXIMO_PESTANIA, medidas.horizontalAdvance(f"{p.icono} {p.texto}".strip()) + 14) for p in pestanias]


def distribuir_pestanias(
    pestanias: list[PestaniaDiente], anchos: list[float], ancho_nodo: float, arriba: float
) -> float:
    """Ubica las pestañas en filas dentro del ancho del nodo, desde `arriba`. Devuelve el alto que ocupan."""
    if not pestanias:
        return 0.0
    disponible = ancho_nodo - 2 * MARGEN_PESTANIAS
    x, y = MARGEN_PESTANIAS, arriba
    for pestania, ancho in zip(pestanias, anchos):
        ancho = min(ancho, disponible)
        if x > MARGEN_PESTANIAS and x + ancho > MARGEN_PESTANIAS + disponible:
            x, y = MARGEN_PESTANIAS, y + ALTO_PESTANIA + SEPARACION_PESTANIAS
        pestania.prepareGeometryChange()
        pestania.rect = QRectF(0, 0, ancho, ALTO_PESTANIA)
        pestania.setPos(x, y)
        x += ancho + SEPARACION_PESTANIAS
    return y + ALTO_PESTANIA + MARGEN_PESTANIAS - arriba


def ancho_deseado(anchos: list[float], ancho_maximo: float) -> float:
    """Ancho para que las pestañas entren en una fila (sin pasar `ancho_maximo`)."""
    if not anchos:
        return 0.0
    total = sum(anchos) + SEPARACION_PESTANIAS * (len(anchos) - 1) + 2 * MARGEN_PESTANIAS
    return min(total, ancho_maximo)

