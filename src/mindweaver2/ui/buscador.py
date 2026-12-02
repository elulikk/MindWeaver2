"""Buscador de acciones (Ctrl+K), como el de la ribbon de Magneto.

Mientras se escribe muestra las acciones que coinciden (sin importar tildes ni mayúsculas),
con su ubicación en la ribbon y su atajo. Enter o clic: va a esa pestaña y ejecuta la acción.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QCompleter, QLineEdit, QWidget

from mindweaver2.ui.ribbon import RegistroAcciones, Ribbon

ROL_ID = Qt.UserRole + 1
MAXIMO_RESULTADOS = 30


def normalizar(texto: str) -> str:
    texto = (texto or "").replace("&", "").replace("\n", " ").strip().lower()
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


@dataclass
class EntradaBuscador:
    id_accion: str
    etiqueta: str
    clave: str


class BuscadorAcciones(QLineEdit):
    def __init__(self, registro: RegistroAcciones, ribbon: Ribbon, al_terminar=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.registro = registro
        self.ribbon = ribbon
        self._al_terminar = al_terminar
        self.setObjectName("buscadorAcciones")
        self.setPlaceholderText("🔍  Buscar acción…   Ctrl+K")
        self.setFixedWidth(240)
        self.setClearButtonEnabled(True)

        self._modelo = QStandardItemModel(self)
        self._completador = QCompleter(self._modelo, self)
        self._completador.setWidget(self)
        self._completador.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self._completador.setMaxVisibleItems(12)
        self._completador.popup().setObjectName("buscadorPopup")
        self._completador.activated[QModelIndex].connect(self._al_elegir)

        self.textEdited.connect(self._filtrar)
        self.returnPressed.connect(self._ejecutar_primero)

    def entradas(self) -> list[EntradaBuscador]:
        resultado = []
        for id_accion, accion in self.registro.items():
            nombre = accion.text().replace("\n", " ")
            ubicacion = self.ribbon.ubicacion(id_accion)
            lugar = f"{ubicacion[0]} › {ubicacion[1]}" if ubicacion else "ATAJO"
            atajo = accion.shortcut().toString()
            etiqueta = f"{nombre}    ·  {lugar}" + (f"   [{atajo}]" if atajo else "")
            resultado.append(EntradaBuscador(id_accion, etiqueta, normalizar(f"{nombre} {lugar} {id_accion}")))
        return resultado

    def buscar(self, texto: str) -> list[EntradaBuscador]:
        palabras = normalizar(texto).split()
        if not palabras:
            return []
        coincidencias = [e for e in self.entradas() if all(p in e.clave for p in palabras)]
        # Primero las que empiezan con lo escrito.
        coincidencias.sort(key=lambda e: not e.clave.startswith(palabras[0]))
        return coincidencias[:MAXIMO_RESULTADOS]

    def _filtrar(self, texto: str) -> None:
        self._modelo.clear()
        for entrada in self.buscar(texto):
            item = QStandardItem(self.registro.obtener(entrada.id_accion).icon(), entrada.etiqueta)
            item.setData(entrada.id_accion, ROL_ID)
            self._modelo.appendRow(item)
        if self._modelo.rowCount():
            self._completador.complete()
        else:
            self._completador.popup().hide()

    def _al_elegir(self, indice: QModelIndex) -> None:
        self.ejecutar(indice.data(ROL_ID))

    def _ejecutar_primero(self) -> None:
        if self._completador.popup().isVisible() and self._completador.popup().currentIndex().isValid():
            return  # lo resuelve el completador con la fila marcada
        resultados = self.buscar(self.text())
        if resultados:
            self.ejecutar(resultados[0].id_accion)

    def ejecutar(self, id_accion: str | None) -> None:
        accion = self.registro.obtener(id_accion or "")
        if accion is None:
            return
        ubicacion = self.ribbon.ubicacion(id_accion)
        if ubicacion:
            self.ribbon.ir_a_pestania(ubicacion[0])
        self.clear()
        self._completador.popup().hide()
        if self._al_terminar:
            self._al_terminar()
        accion.trigger()

    def enfocar(self) -> None:
        self.setFocus(Qt.ShortcutFocusReason)
        self.selectAll()

    def keyPressEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.key() == Qt.Key_Escape:
            self.clear()
            self._completador.popup().hide()
            if self._al_terminar:
                self._al_terminar()
            return
        if evento.key() == Qt.Key_Down and not self._completador.popup().isVisible() and self.text():
            self._filtrar(self.text())
            return
        super().keyPressEvent(evento)
