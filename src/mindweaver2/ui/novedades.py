"""Historial de cambios con el aspecto del de MindWeaver 1: una tarjeta por versión, la versión y la fecha
arriba (la más nueva resaltada) y cada cambio con su distintivo de color (Nuevo, Corregido, Cambiado…).
Va paginado de a CINCO versiones, como en el 1. Todo el color sale de los tokens de ui/temas.py vía QSS
(objectName y propiedades), así sigue al tema claro u oscuro sin tocar nada acá.
"""

from __future__ import annotations

import platform

from PySide6 import __version__ as VERSION_PYSIDE
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from mindweaver2 import __version__
from mindweaver2.core.changelog import Version, markdown_en_linea_a_html, parsear_changelog

VERSIONES_POR_PAGINA = 5


def _etiqueta(texto: str, nombre: str, rico: bool = False) -> QLabel:
    etiqueta = QLabel(texto)
    etiqueta.setObjectName(nombre)
    etiqueta.setWordWrap(True)
    if rico:
        etiqueta.setTextFormat(Qt.RichText)
        etiqueta.setOpenExternalLinks(True)
        etiqueta.setTextInteractionFlags(Qt.TextBrowserInteraction)
    return etiqueta


class TarjetaVersion(QFrame):
    """Una versión: «v0.2.0 · 1 de diciembre de 2026», su resumen y la lista de cambios con distintivos."""

    def __init__(self, version: Version, ultima: bool, parent: QWidget | None = None,
                 texto_marca: str = "Última") -> None:
        super().__init__(parent)
        self.setObjectName("tarjetaVersion")
        self.setProperty("ultima", "true" if ultima else "false")
        columna = QVBoxLayout(self)
        columna.setContentsMargins(16, 12, 16, 14)
        columna.setSpacing(6)

        cabecera = QHBoxLayout()
        cabecera.setSpacing(10)
        nombre = f"v{version.version}" if version.publicada else version.version
        titulo = QLabel(nombre)
        titulo.setObjectName("tituloVersion")
        titulo.setProperty("ultima", "true" if ultima else "false")
        cabecera.addWidget(titulo, 0, Qt.AlignBaseline)
        fecha = version.fecha_legible if version.publicada else "en desarrollo"
        if fecha:
            etiqueta_fecha = QLabel(f"— {fecha}")
            etiqueta_fecha.setObjectName("fechaVersion")
            cabecera.addWidget(etiqueta_fecha, 0, Qt.AlignBaseline)
        cabecera.addStretch(1)
        if ultima and version.publicada:
            cabecera.addWidget(self._marca(texto_marca), 0, Qt.AlignVCenter)
        elif not version.publicada:
            cabecera.addWidget(self._marca("Próxima"), 0, Qt.AlignVCenter)
        columna.addLayout(cabecera)

        if version.resumen:
            columna.addWidget(_etiqueta(markdown_en_linea_a_html(version.resumen), "resumenVersion", rico=True))

        lista = QVBoxLayout()
        lista.setContentsMargins(4, 4, 0, 0)
        lista.setSpacing(5)
        for cambio in version.cambios:
            fila = QHBoxLayout()
            fila.setSpacing(10)
            insignia = QLabel(cambio.etiqueta)
            insignia.setObjectName("insigniaCambio")
            insignia.setProperty("categoria", cambio.categoria)
            insignia.setAlignment(Qt.AlignCenter)
            insignia.setFixedWidth(78)
            fila.addWidget(insignia, 0, Qt.AlignTop)
            fila.addWidget(_etiqueta(markdown_en_linea_a_html(cambio.texto), "textoCambio", rico=True), 1)
            lista.addLayout(fila)
        if not version.cambios:
            lista.addWidget(_etiqueta("Sin cambios anotados.", "resumenVersion"))
        columna.addLayout(lista)

    @staticmethod
    def _marca(texto: str) -> QLabel:
        marca = QLabel(texto)
        marca.setObjectName("marcaVersion")
        return marca


class VistaChangelog(QWidget):
    """Tarjetas de versiones en un área con scroll y, si hay más de una página, Anterior / Siguiente."""

    def __init__(self, versiones: list[Version], parent: QWidget | None = None,
                 por_pagina: int = VERSIONES_POR_PAGINA, texto_marca: str = "Última") -> None:
        super().__init__(parent)
        self.versiones = versiones
        self.texto_marca = texto_marca
        self.por_pagina = max(1, por_pagina)
        self.pagina = 0
        columna = QVBoxLayout(self)
        columna.setContentsMargins(0, 0, 0, 0)
        columna.setSpacing(8)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("scrollChangelog")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        columna.addWidget(self.scroll, 1)

        self.paginador = QWidget()
        fila = QHBoxLayout(self.paginador)
        fila.setContentsMargins(0, 2, 0, 0)
        fila.addStretch(1)
        self.boton_anterior = QPushButton("‹  Anterior")
        self.boton_anterior.clicked.connect(lambda: self.ir_a_pagina(self.pagina - 1))
        self.etiqueta_pagina = QLabel()
        self.etiqueta_pagina.setObjectName("paginaChangelog")
        self.boton_siguiente = QPushButton("Siguiente  ›")
        self.boton_siguiente.clicked.connect(lambda: self.ir_a_pagina(self.pagina + 1))
        fila.addWidget(self.boton_anterior)
        fila.addSpacing(10)
        fila.addWidget(self.etiqueta_pagina)
        fila.addSpacing(10)
        fila.addWidget(self.boton_siguiente)
        fila.addStretch(1)
        columna.addWidget(self.paginador)
        self.ir_a_pagina(0)

    @property
    def total_paginas(self) -> int:
        return max(1, -(-len(self.versiones) // self.por_pagina))

    def ir_a_pagina(self, pagina: int) -> None:
        self.pagina = min(max(0, pagina), self.total_paginas - 1)
        contenido = QWidget()
        contenido.setObjectName("contenidoChangelog")
        columna = QVBoxLayout(contenido)
        columna.setContentsMargins(4, 4, 10, 4)
        columna.setSpacing(12)
        inicio = self.pagina * self.por_pagina
        # La más nueva *publicada* va resaltada (si arriba está «Sin publicar», es la siguiente).
        ultima_publicada = next((v for v in self.versiones if v.publicada), None)
        self.tarjetas = [
            TarjetaVersion(version, ultima=version is ultima_publicada, texto_marca=self.texto_marca)
            for version in self.versiones[inicio:inicio + self.por_pagina]
        ]
        for tarjeta in self.tarjetas:
            columna.addWidget(tarjeta)
        columna.addStretch(1)
        self.scroll.setWidget(contenido)
        self.etiqueta_pagina.setText(f"Página {self.pagina + 1} de {self.total_paginas}")
        self.boton_anterior.setEnabled(self.pagina > 0)
        self.boton_siguiente.setEnabled(self.pagina < self.total_paginas - 1)
        self.paginador.setVisible(self.total_paginas > 1)


class DialogoNovedades(QDialog):
    """«Ver novedades»: pestañas Historial de cambios y Acerca de, como el modal de MindWeaver 1."""

    def __init__(self, markdown: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Novedades de MindWeaver 2")
        self.resize(760, 620)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(18, 16, 18, 14)
        columna.setSpacing(10)
        titulo = QLabel("Novedades de MindWeaver 2")
        titulo.setObjectName("tituloDialogo")
        columna.addWidget(titulo)

        self.pestanias = QTabWidget()
        self.pestanias.setObjectName("pestaniasInfo")
        self.vista = VistaChangelog(parsear_changelog(markdown))
        historial = QWidget()
        capa = QVBoxLayout(historial)
        capa.setContentsMargins(10, 10, 10, 10)
        capa.addWidget(self.vista)
        self.pestanias.addTab(historial, "Historial de cambios")
        self.pestanias.addTab(self._acerca_de(), "Acerca de")
        columna.addWidget(self.pestanias, 1)

        botones = QHBoxLayout()
        botones.addStretch(1)
        cerrar = QPushButton("Cerrar")
        cerrar.setProperty("variant", "primary")
        cerrar.setDefault(True)
        cerrar.clicked.connect(self.accept)
        botones.addWidget(cerrar)
        columna.addLayout(botones)

    @staticmethod
    def _acerca_de() -> QWidget:
        hoja = QWidget()
        columna = QVBoxLayout(hoja)
        columna.setContentsMargins(22, 18, 22, 18)
        columna.setSpacing(10)
        nombre = QLabel("MindWeaver 2")
        nombre.setObjectName("tituloVersion")
        nombre.setProperty("ultima", "false")
        columna.addWidget(nombre)
        columna.addWidget(_etiqueta(
            "Editor de mapas mentales de escritorio para planificar proyectos, ordenar ideas y armar tutoriales. "
            "Es la reescritura de MindWeaver 1 (web) y abre y guarda sus mismos archivos.",
            "textoCambio",
        ))
        columna.addWidget(_etiqueta(
            f"Versión {__version__} · Python {platform.python_version()} · PySide6 {VERSION_PYSIDE}", "fechaVersion"
        ))
        columna.addSpacing(6)
        subtitulo = QLabel("Hecho con")
        subtitulo.setObjectName("subtituloInfo")
        columna.addWidget(subtitulo)
        columna.addWidget(_etiqueta(
            '<b>Python</b> y <a href="https://doc.qt.io/qtforpython-6/">Qt for Python (PySide6)</a>, '
            "con la arquitectura y la estética de MAGNETO: ribbon con colores, ventana sin marco y temas "
            "claro y oscuro. Las novedades se leen del "
            "<span style='font-family: Consolas, monospace;'>CHANGELOG.md</span> y las actualizaciones "
            '<a href="https://github.com/elulikk/MindWeaver2">salen de GitHub</a>.',
            "textoCambio",
            rico=True,
        ))
        columna.addSpacing(6)
        columna.addWidget(_etiqueta("Desarrollado con 🤘 por ulik.", "fechaVersion"))
        columna.addStretch(1)
        return hoja


class DialogoActualizacion(QDialog):
    """«¡Hay una versión nueva!»: las notas de esa versión como tarjeta; si son texto libre, en Markdown."""

    def __init__(self, version: str, notas: str, version_actual: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("¡Hay una versión nueva!")
        self.resize(720, 560)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(18, 16, 18, 14)
        columna.setSpacing(10)
        titulo = QLabel("¡Hay una versión nueva!")
        titulo.setObjectName("tituloDialogo")
        columna.addWidget(titulo)
        sub = QLabel(
            f"Tenés la v{version_actual} y está disponible la v{version}. "
            "Al actualizar, MindWeaver 2 se reinicia y vuelve a abrir tus mapas."
        )
        sub.setWordWrap(True)
        columna.addWidget(sub)

        versiones = parsear_changelog(notas) if notas.lstrip().startswith("## [") else []
        if not versiones:
            versiones_sueltas = parsear_changelog(f"## [{version}]\n\n{notas}")
            if versiones_sueltas and versiones_sueltas[0].cambios:
                versiones = versiones_sueltas
        if versiones:
            self.vista: QWidget = VistaChangelog(versiones, texto_marca="Nueva")
            marco = QFrame()
            marco.setObjectName("marcoChangelog")
            capa = QVBoxLayout(marco)
            capa.setContentsMargins(10, 10, 10, 10)
            capa.addWidget(self.vista)
            columna.addWidget(marco, 1)
        else:
            self.vista = QTextBrowser()
            self.vista.setOpenExternalLinks(True)
            self.vista.setMarkdown(notas or "_Esta versión no trae notas._")
            columna.addWidget(self.vista, 1)

        botones = QHBoxLayout()
        botones.addStretch(1)
        mas_tarde = QPushButton("Más tarde")
        mas_tarde.clicked.connect(self.reject)
        actualizar = QPushButton("Actualizar ahora")
        actualizar.setProperty("variant", "primary")
        actualizar.setDefault(True)
        actualizar.clicked.connect(self.accept)
        botones.addWidget(mas_tarde)
        botones.addWidget(actualizar)
        columna.addLayout(botones)
