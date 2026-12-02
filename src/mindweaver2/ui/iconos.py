"""Íconos dibujados en código: no dependen de archivos y se ven nítidos en cualquier DPI."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap, QRadialGradient

_cache_emoji: dict[tuple[str, int], QIcon] = {}


def icono_emoji(emoji: str, tamanio: int = 64) -> QIcon:
    clave = (emoji, tamanio)
    if clave not in _cache_emoji:
        lienzo = QPixmap(tamanio, tamanio)
        lienzo.fill(Qt.transparent)
        pintor = QPainter(lienzo)
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setRenderHint(QPainter.TextAntialiasing)
        fuente = QFont("Segoe UI Emoji")
        fuente.setPixelSize(int(tamanio * 0.78))
        pintor.setFont(fuente)
        pintor.drawText(lienzo.rect(), Qt.AlignCenter, emoji)
        pintor.end()
        _cache_emoji[clave] = QIcon(lienzo)
    return _cache_emoji[clave]


def icono_titulo(tipo: str, color: str, fondo: str) -> QIcon:
    """Íconos de minimizar / maximizar / restaurar / cerrar para la barra de título."""
    lienzo = QPixmap(16, 16)
    lienzo.fill(Qt.transparent)
    pintor = QPainter(lienzo)
    trazo = QColor(color)
    if tipo == "min":
        pintor.setPen(QPen(trazo, 1.4))
        pintor.drawLine(3, 9, 13, 9)
    elif tipo == "max":
        pintor.setPen(QPen(trazo, 1.3))
        pintor.drawRect(3, 3, 10, 10)
    elif tipo == "restaurar":
        pintor.setPen(QPen(trazo, 1.2))
        pintor.drawRect(5, 2, 8, 8)
        pintor.fillRect(2, 5, 9, 9, QColor(fondo))
        pintor.drawRect(2, 5, 8, 8)
    elif tipo == "cerrar":
        pintor.setRenderHint(QPainter.Antialiasing)
        pintor.setPen(QPen(trazo, 1.5))
        pintor.drawLine(3, 3, 12, 12)
        pintor.drawLine(12, 3, 3, 12)
    pintor.end()
    return QIcon(lienzo)


def pixmap_logo(tamanio: int, acento: str = "#00bcd4") -> QPixmap:
    """Logo de MindWeaver 2: un nodo central con tres ramas."""
    lienzo = QPixmap(tamanio, tamanio)
    lienzo.fill(Qt.transparent)
    pintor = QPainter(lienzo)
    pintor.setRenderHint(QPainter.Antialiasing)
    s = tamanio / 32
    centro = QPointF(13 * s, 16 * s)
    satelites = [QPointF(26 * s, 6 * s), QPointF(28 * s, 17 * s), QPointF(24 * s, 27 * s), QPointF(4 * s, 26 * s)]
    color = QColor(acento)
    pintor.setPen(QPen(color, max(1.2, 2 * s), Qt.SolidLine, Qt.RoundCap))
    for punto in satelites:
        pintor.drawLine(centro, punto)
    pintor.setPen(Qt.NoPen)
    brillo = QRadialGradient(centro, 8 * s)
    brillo.setColorAt(0, color.lighter(150))
    brillo.setColorAt(1, color)
    pintor.setBrush(brillo)
    pintor.drawEllipse(centro, 7 * s, 7 * s)
    pintor.setBrush(color.lighter(120))
    for punto in satelites:
        pintor.drawEllipse(QRectF(punto.x() - 3.2 * s, punto.y() - 3.2 * s, 6.4 * s, 6.4 * s))
    pintor.end()
    return lienzo


def icono_app() -> QIcon:
    icono = QIcon()
    for tamanio in (16, 24, 32, 48, 64, 128, 256):
        icono.addPixmap(pixmap_logo(tamanio))
    return icono
