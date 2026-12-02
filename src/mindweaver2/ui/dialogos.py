"""Diálogos: novedades (changelog), actualización disponible, atajos de teclado y plantillas."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from mindweaver2.core.actualizador import InfoActualizacion


class DialogoTexto(QDialog):
    """Diálogo con un título y un texto en Markdown."""

    def __init__(self, titulo: str, markdown: str, parent: QWidget | None = None, subtitulo: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle(titulo)
        self.resize(680, 580)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(18, 16, 18, 14)
        columna.setSpacing(10)
        etiqueta = QLabel(titulo)
        etiqueta.setObjectName("tituloDialogo")
        columna.addWidget(etiqueta)
        if subtitulo:
            sub = QLabel(subtitulo)
            sub.setWordWrap(True)
            columna.addWidget(sub)
        self.texto = QTextBrowser()
        self.texto.setOpenExternalLinks(True)
        self.texto.setMarkdown(markdown)
        columna.addWidget(self.texto, 1)
        self.botones = QHBoxLayout()
        self.botones.addStretch(1)
        columna.addLayout(self.botones)

    def agregar_boton(self, texto: str, al_clic, principal: bool = False) -> QPushButton:
        boton = QPushButton(texto)
        if principal:
            boton.setProperty("variant", "primary")
            boton.setDefault(True)
        boton.clicked.connect(al_clic)
        self.botones.addWidget(boton)
        return boton


def dialogo_novedades(markdown: str, parent: QWidget | None = None) -> DialogoTexto:
    dialogo = DialogoTexto("Novedades de MindWeaver 2", markdown, parent)
    dialogo.agregar_boton("Cerrar", dialogo.accept, principal=True)
    return dialogo


def dialogo_actualizacion(info: InfoActualizacion, version_actual: str, parent: QWidget | None = None) -> DialogoTexto:
    notas = info.notas or "_Esta versión no trae notas._"
    dialogo = DialogoTexto(
        "¡Hay una versión nueva!",
        f"## Novedades de la v{info.version}\n\n{notas}",
        parent,
        subtitulo=f"Tenés la v{version_actual} y está disponible la v{info.version}. "
        "Al actualizar, MindWeaver 2 se reinicia y vuelve a abrir tus mapas.",
    )
    dialogo.agregar_boton("Más tarde", dialogo.reject)
    dialogo.agregar_boton("Actualizar ahora", dialogo.accept, principal=True)
    return dialogo


def dialogo_atajos(filas: list[tuple[str, str]], parent: QWidget | None = None) -> DialogoTexto:
    tabla = "| Acción | Atajo |\n|---|---|\n" + "\n".join(f"| {accion} | `{atajo}` |" for accion, atajo in filas)
    extras = (
        "\n\n**Además:** doble clic (o Enter) en un nodo abre su editor con todas sus opciones; "
        "F2 edita solo el texto (Enter termina); mientras escribís, Tab crea un hijo, Shift+Tab un padre y "
        "Ctrl+Enter un hermano. Clic derecho en un nodo, una conexión o el lienzo vacío "
        "abre su menú; «Conectar con otro nodo» espera el clic en el nodo destino (Escape cancela). "
        "Rueda del mouse para hacer zoom, botón del medio para mover el lienzo, clic del medio en una "
        "pestaña para cerrarla, doble clic en la pestaña para renombrarla y clic derecho en cualquier "
        "botón de la ribbon para sumarlo a PRINCIPAL."
    )
    dialogo = DialogoTexto("Atajos de teclado", tabla + extras, parent)
    dialogo.texto.setAlignment(Qt.AlignLeft)
    dialogo.agregar_boton("Cerrar", dialogo.accept, principal=True)
    return dialogo


class DialogoPlantillas(QDialog):
    """Lista de plantillas: doble clic o «Crear» abre la elegida en una pestaña nueva."""

    def __init__(self, plantillas, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nuevo mapa desde plantilla")
        self.resize(520, 460)
        self._plantillas = list(plantillas)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(18, 16, 18, 14)
        columna.setSpacing(10)
        titulo = QLabel("Elegí una plantilla")
        titulo.setObjectName("tituloDialogo")
        columna.addWidget(titulo)
        self.lista = QListWidget()
        self.lista.setObjectName("listaPlantillas")
        for plantilla in self._plantillas:
            item = QListWidgetItem(f"{plantilla.emoji}  {plantilla.nombre}\n      {plantilla.descripcion}")
            item.setToolTip(plantilla.descripcion)
            self.lista.addItem(item)
        self.lista.setCurrentRow(0)
        self.lista.itemDoubleClicked.connect(lambda _item: self.accept())
        columna.addWidget(self.lista, 1)
        fila = QHBoxLayout()
        fila.addStretch(1)
        cancelar = QPushButton("Cancelar")
        cancelar.clicked.connect(self.reject)
        crear = QPushButton("Crear")
        crear.setProperty("variant", "primary")
        crear.setDefault(True)
        crear.clicked.connect(self.accept)
        fila.addWidget(cancelar)
        fila.addWidget(crear)
        columna.addLayout(fila)

    def elegida(self):
        fila = self.lista.currentRow()
        return self._plantillas[fila] if 0 <= fila < len(self._plantillas) else None
