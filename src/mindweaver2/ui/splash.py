"""Splash animada: el nodo central aparece, las ramas salen disparadas y se arma el mapa.

Todo se dibuja en función del tiempo transcurrido, así que se ve bien aunque el hilo
principal esté ocupado y la pantalla se repinte de a ratos (misma idea que la de Magneto).
"""

from __future__ import annotations

import math
from typing import Callable

from PySide6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget

ANCHO, ALTO = 560, 320
DURACION_ENTRADA = 1.5
DURACION_SALIDA = 0.3


def _limitar(x: float) -> float:
    return max(0.0, min(1.0, x))


def _rebote(x: float) -> float:
    """Ease-out-back: se pasa un poquito y vuelve."""
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


class SplashMindWeaver(QWidget):
    def __init__(self, version: str, tokens: dict[str, str]) -> None:
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.resize(ANCHO, ALTO)
        self.version = version
        self.tokens = tokens
        self._reloj = QElapsedTimer()
        self._cuadros = QTimer(self, interval=16, timeout=self.update)
        self._inicio_salida: float | None = None
        self._al_cerrar: Callable[[], None] | None = None
        pantalla = QGuiApplication.primaryScreen()
        if pantalla is not None:
            self.move(pantalla.availableGeometry().center() - self.rect().center())

        self._centro = QPointF(ANCHO / 2, 128)
        # Ramas: ángulo, distancia, retardo; y sub-ramas que salen de cada una.
        self._ramas = []
        for k, angulo in enumerate((-160, -115, -65, -20, 25, 155)):
            radianes = math.radians(angulo)
            destino = self._centro + QPointF(math.cos(radianes) * 150, math.sin(radianes) * 78)
            hijos = []
            if k in (0, 3, 4):
                for desvio in (-22, 22):
                    r2 = math.radians(angulo + desvio)
                    hijos.append(destino + QPointF(math.cos(r2) * 62, math.sin(r2) * 30))
            self._ramas.append({"destino": destino, "retardo": 0.25 + k * 0.07, "hijos": hijos})

    def _tiempo(self) -> float:
        return self._reloj.elapsed() / 1000 if self._reloj.isValid() else 0.0

    def showEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self._reloj.start()
        self._cuadros.start()
        super().showEvent(evento)

    def terminar(self, al_cerrar: Callable[[], None]) -> None:
        """Espera a que termine la entrada y después se desvanece y llama a `al_cerrar`."""
        self._al_cerrar = al_cerrar
        faltan = max(0.0, DURACION_ENTRADA + 0.2 - self._tiempo())
        QTimer.singleShot(int(faltan * 1000), self._empezar_salida)

    def _empezar_salida(self) -> None:
        self._inicio_salida = self._tiempo()

    def _finalizar(self) -> None:
        self._cuadros.stop()
        self.close()
        if self._al_cerrar:
            callback, self._al_cerrar = self._al_cerrar, None
            callback()

    def paintEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        t = self._tiempo()
        opacidad = 1.0
        if self._inicio_salida is not None:
            opacidad = 1 - (t - self._inicio_salida) / DURACION_SALIDA
            if opacidad <= 0:
                QTimer.singleShot(0, self._finalizar)
                return
        acento = QColor(self.tokens["acento"])
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(opacidad)

        # Panel
        fondo = QLinearGradient(0, 0, 0, ALTO)
        fondo.setColorAt(0, QColor(self.tokens["panel"]))
        fondo.setColorAt(1, QColor(self.tokens["fondo"]))
        p.setPen(QPen(QColor(self.tokens["borde"]), 1))
        p.setBrush(fondo)
        p.drawRoundedRect(QRectF(0.5, 0.5, ANCHO - 1, ALTO - 1), 14, 14)

        # Brillo detrás del nodo central
        brillo = QRadialGradient(self._centro, 150)
        color_brillo = QColor(acento)
        color_brillo.setAlpha(int(70 * _limitar(t / 0.6)))
        brillo.setColorAt(0, color_brillo)
        brillo.setColorAt(1, QColor(0, 0, 0, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(brillo)
        p.drawEllipse(self._centro, 220, 130)

        # Ramas
        linea = QColor(acento)
        for rama in self._ramas:
            avance = _rebote(_limitar((t - rama["retardo"]) / 0.45))
            if avance <= 0:
                continue
            punto = self._centro + (rama["destino"] - self._centro) * avance
            linea.setAlpha(170)
            p.setPen(QPen(linea, 2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(self._centro, punto)
            for i, hijo in enumerate(rama["hijos"]):
                avance_hijo = _rebote(_limitar((t - rama["retardo"] - 0.35 - i * 0.06) / 0.4))
                if avance_hijo <= 0:
                    continue
                punto_hijo = rama["destino"] + (hijo - rama["destino"]) * avance_hijo
                linea.setAlpha(110)
                p.setPen(QPen(linea, 1.5, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(rama["destino"], punto_hijo)
                p.setPen(Qt.NoPen)
                p.setBrush(acento.lighter(110))
                p.drawEllipse(punto_hijo, 4.5 * min(1.0, avance_hijo), 4.5 * min(1.0, avance_hijo))
            p.setPen(Qt.NoPen)
            p.setBrush(acento.lighter(125))
            p.drawEllipse(punto, 8 * min(1.0, avance), 8 * min(1.0, avance))

        # Pulso que recorre las ramas cuando ya están armadas
        if t > 1.0:
            for k, rama in enumerate(self._ramas):
                fase = ((t * 0.9) + k * 0.17) % 1.0
                punto = self._centro + (rama["destino"] - self._centro) * fase
                pulso = QColor("#ffffff")
                pulso.setAlpha(int(160 * math.sin(math.pi * fase)))
                p.setBrush(pulso)
                p.drawEllipse(punto, 2.2, 2.2)

        # Nodo central
        escala = _rebote(_limitar(t / 0.4))
        if escala > 0:
            p.setBrush(acento)
            p.setPen(QPen(acento.lighter(150), 2))
            p.drawEllipse(self._centro, 22 * escala, 22 * escala)

        # Título
        alfa_titulo = _limitar((t - 0.8) / 0.45)
        if alfa_titulo > 0:
            p.setOpacity(opacidad * alfa_titulo)
            fuente = QFont("Segoe UI", 24)
            fuente.setBold(True)
            p.setFont(fuente)
            p.setPen(QColor(self.tokens["texto"]))
            desplazamiento = (1 - alfa_titulo) * 10
            p.drawText(QRectF(0, 222 + desplazamiento, ANCHO, 40), Qt.AlignCenter, "MindWeaver 2")
            fuente_chica = QFont("Segoe UI", 9)
            p.setFont(fuente_chica)
            p.setPen(QColor(self.tokens["texto_suave"]))
            p.drawText(QRectF(0, 262, ANCHO, 24), Qt.AlignCenter, f"v{self.version}  ·  tejiendo ideas…")
        p.end()
