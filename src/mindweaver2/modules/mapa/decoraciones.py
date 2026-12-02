"""Dibujos sueltos de MindWeaver 1 (textos, rectángulos, elipses y líneas del lienzo).

Se muestran detrás de los nodos y no se pueden elegir ni mover: son de solo lectura.
Los datos originales viajan intactos en `extra_mapa["canvasObjects"]` y se guardan tal cual.
"""

from __future__ import annotations

import re
from typing import Any

from PySide6.QtCore import QLineF, QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPen, QTextOption
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsTextItem,
)

from mindweaver2.core.logger import log_error

COLOR_POR_DEFECTO = "#a7b4c2"
_RGBA = re.compile(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)", re.I)


def color_css(texto: Any, por_defecto: str = COLOR_POR_DEFECTO) -> QColor:
    """Convierte un color CSS (#hex, rgb(), rgba() o nombre) a QColor."""
    if isinstance(texto, str):
        coincidencia = _RGBA.fullmatch(texto.strip())
        if coincidencia:
            r, g, b, a = coincidencia.groups()
            color = QColor(int(float(r)), int(float(g)), int(float(b)))
            if a is not None:
                color.setAlphaF(max(0.0, min(1.0, float(a))))
            return color
        color = QColor(texto.strip())
        if color.isValid():
            return color
    return QColor(por_defecto)


def _con_opacidad(color: QColor, opacidad: Any) -> QColor:
    if isinstance(opacidad, (int, float)):
        color = QColor(color)
        color.setAlphaF(color.alphaF() * max(0.0, min(1.0, float(opacidad))))
    return color


def _punto(dato: Any) -> QPointF:
    return QPointF(float(dato.get("x", 0)), float(dato.get("y", 0)))


def _texto(objeto: dict[str, Any]) -> QGraphicsItem:
    item = QGraphicsTextItem()
    fuente = QFont(item.font())
    fuente.setPixelSize(max(6, int(objeto.get("fontSize", 16))))
    item.setFont(fuente)
    item.setDefaultTextColor(color_css(objeto.get("color"), "#e4e4e7"))
    item.setHtml(str(objeto.get("text", "")).replace("\n", "<br>"))
    item.setTextWidth(float(objeto.get("width", 150)))
    alineacion = {"center": Qt.AlignHCenter, "right": Qt.AlignRight}.get(objeto.get("textAlign"), Qt.AlignLeft)
    item.document().setDefaultTextOption(QTextOption(alineacion))
    item.setPos(_punto(objeto["pos"]))
    return item


def _forma(objeto: dict[str, Any]) -> QGraphicsItem:
    tamanio = objeto.get("size") or {}
    clase = QGraphicsEllipseItem if objeto["type"] == "ellipse" else QGraphicsRectItem
    item = clase(0, 0, float(tamanio.get("width", 100)), float(tamanio.get("height", 100)))
    item.setBrush(QBrush(_con_opacidad(color_css(objeto.get("fillColor"), "transparent"), objeto.get("fillOpacity"))))
    trazo = _con_opacidad(color_css(objeto.get("strokeColor")), objeto.get("strokeOpacity"))
    item.setPen(QPen(trazo, float(objeto.get("strokeWidth", 2))))
    item.setPos(_punto(objeto["pos"]))
    return item


def _linea(objeto: dict[str, Any]) -> QGraphicsItem:
    trazo = _con_opacidad(color_css(objeto.get("strokeColor")), objeto.get("strokeOpacity"))
    item = QGraphicsLineItem(QLineF(_punto(objeto["start"]), _punto(objeto["end"])))
    item.setPen(QPen(trazo, float(objeto.get("strokeWidth", 2)), Qt.SolidLine, Qt.RoundCap))
    return item


CONSTRUCTORES = {"text": _texto, "rect": _forma, "ellipse": _forma, "line": _linea}


def crear_decoraciones(objetos: Any) -> list[QGraphicsItem]:
    if not isinstance(objetos, list):
        return []
    items: list[QGraphicsItem] = []
    for objeto in objetos:
        if not isinstance(objeto, dict):
            continue
        constructor = CONSTRUCTORES.get(objeto.get("type"))
        if constructor is None:
            continue
        try:
            item = constructor(objeto)
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            log_error(f"Dibujo de MindWeaver 1 ignorado ({objeto.get('type')}): {error}")
            continue
        item.setZValue(-2)
        item.setAcceptedMouseButtons(Qt.NoButton)
        item.setAcceptHoverEvents(False)
        items.append(item)
    return items
