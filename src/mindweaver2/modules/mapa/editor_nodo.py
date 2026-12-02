"""Editor de nodo: se abre con doble clic, Enter o clic derecho › Abrir nodo.

Tiene todo lo que el nodo trae de MindWeaver 1: título, descripción en Markdown (con barra de
formato y vista previa), color, dificultad, tiempo estimado, completado, fijado, lógica de entrada,
orden y sus «dientes» (archivos adjuntos). Los flechas del costado llevan al padre y a los hijos.
Solo se escriben en el nodo los datos que cambiaron, así un mapa del 1 vuelve intacto.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QFont, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from mindweaver2.core.logger import log_error
from mindweaver2.modules.mapa.lienzo import EscenaMapa, NodoMapa, entero
from mindweaver2.modules.mapa.menus import COLOR_NEUTRO, agregar_submenu_color, color_de, muestra_color
from mindweaver2.ui.temas import PALETA_NODOS

TIPOS_DIENTE = ("txt", "py", "js", "html", "css", "json", "bat", "ps1", "php", "cmd")
MODOS_EDITOR = {"edit": "Editar", "split": "Dividir", "preview": "Vista previa"}
DATOS_DEL_NODO = ("description", "difficulty", "time", "isComplete", "isPinned", "inputLogic", "orderIndex")


def tipo_diente(titulo: str) -> str:
    """El ícono del diente sale de la extensión del nombre, como en el 1."""
    extension = titulo.rsplit(".", 1)[-1].lower() if "." in titulo else ""
    return extension if extension in TIPOS_DIENTE else "generic"


def _texto_seleccionado(cursor: QTextCursor) -> str:
    return cursor.selectedText().replace(" ", "\n")


class EditorMarkdown(QWidget):
    """Descripción del nodo: barra de formato + texto + vista previa (Editar / Dividir / Vista previa)."""

    def __init__(self, modo: str = "split", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        columna = QVBoxLayout(self)
        columna.setContentsMargins(0, 0, 0, 0)
        columna.setSpacing(6)

        barra = QHBoxLayout()
        barra.setSpacing(2)
        botones = [
            ("B", "Negrita (Ctrl+B)", lambda: self.envolver("**", "**", "negrita"), True),
            ("I", "Cursiva (Ctrl+I)", lambda: self.envolver("_", "_", "cursiva"), True),
            ("S", "Tachado", lambda: self.envolver("~~", "~~", "tachado"), True),
            ("U", "Subrayado (Ctrl+U)", lambda: self.envolver("<u>", "</u>", "subrayado"), False),
            (None, None, None, None),
            ("❝", "Cita", lambda: self.prefijar_lineas("> "), False),
            ("🔗", "Enlace (Ctrl+K)", lambda: self.envolver("[", "](https://)", "enlace"), False),
            (None, None, None, None),
            ("•", "Lista", lambda: self.prefijar_lineas("* "), False),
            ("1.", "Lista numerada", lambda: self.prefijar_lineas("1. ", numerada=True), False),
            ("☑", "Lista de tareas", lambda: self.prefijar_lineas("- [ ] "), False),
            ("▦", "Insertar tabla", self.insertar_tabla, False),
            (None, None, None, None),
            ("</>", "Código en línea", lambda: self.envolver("`", "`", "código"), False),
            ("―", "Línea horizontal", lambda: self.envolver("\n\n---\n\n", "", ""), False),
            ("⌨", "Bloque de código", lambda: self.envolver("\n```\n", "\n```\n", "código"), False),
            ("H", "Título", lambda: self.prefijar_lineas("## "), True),
        ]
        for texto, ayuda, funcion, negrita in botones:
            if texto is None:
                separador = QLabel("│")
                separador.setObjectName("ayudaSuave")
                barra.addWidget(separador)
                continue
            boton = QToolButton()
            boton.setText(texto)
            boton.setToolTip(ayuda)
            boton.setProperty("variant", "formato")
            if negrita:
                fuente = boton.font()
                fuente.setBold(True)
                boton.setFont(fuente)
            boton.clicked.connect(funcion)
            barra.addWidget(boton)
        barra.addStretch(1)
        self.grupo_modos = QButtonGroup(self)
        for clave, nombre in MODOS_EDITOR.items():
            boton = QToolButton()
            boton.setText(nombre)
            boton.setCheckable(True)
            boton.setProperty("variant", "formato")
            boton.setProperty("modo", clave)
            self.grupo_modos.addButton(boton)
            barra.addWidget(boton)
        self.grupo_modos.buttonClicked.connect(lambda boton: self.poner_modo(boton.property("modo")))
        columna.addLayout(barra)

        self.texto = QPlainTextEdit()
        self.texto.setPlaceholderText("Agregá detalles… # para títulos, * para listas, ``` para bloques de código.")
        fuente = QFont("Consolas")
        fuente.setStyleHint(QFont.Monospace)
        fuente.setPointSizeF(10)
        self.texto.setFont(fuente)
        self.texto.setTabChangesFocus(True)
        self.vista = QTextBrowser()
        self.vista.setOpenExternalLinks(True)
        self.divisor = QSplitter(Qt.Horizontal)
        self.divisor.addWidget(self.texto)
        self.divisor.addWidget(self.vista)
        self.divisor.setChildrenCollapsible(False)
        columna.addWidget(self.divisor, 1)

        self._demora = QTimer(self, singleShot=True, interval=200, timeout=self.actualizar_vista)
        self.texto.textChanged.connect(self._demora.start)
        for atajo, funcion in (
            ("Ctrl+B", lambda: self.envolver("**", "**", "negrita")),
            ("Ctrl+I", lambda: self.envolver("_", "_", "cursiva")),
            ("Ctrl+U", lambda: self.envolver("<u>", "</u>", "subrayado")),
            ("Ctrl+K", lambda: self.envolver("[", "](https://)", "enlace")),
        ):
            atajo_texto = QShortcut(QKeySequence(atajo), self.texto)
            atajo_texto.setContext(Qt.WidgetShortcut)
            atajo_texto.activated.connect(funcion)
        self.poner_modo(modo if modo in MODOS_EDITOR else "split")

    # --- contenido ---
    def valor(self) -> str:
        return self.texto.toPlainText()

    def cargar(self, markdown: str) -> None:
        self.texto.setPlainText(markdown)
        self.actualizar_vista()

    def actualizar_vista(self) -> None:
        barra = self.vista.verticalScrollBar()
        posicion = barra.value()
        markdown = self.valor()
        self.vista.setMarkdown(markdown if markdown.strip() else "_Sin descripción._")
        barra.setValue(posicion)

    def poner_modo(self, modo: str) -> None:
        self.modo = modo
        self.texto.setVisible(modo != "preview")
        self.vista.setVisible(modo != "edit")
        for boton in self.grupo_modos.buttons():
            boton.setChecked(boton.property("modo") == modo)
        if modo != "edit":
            self.actualizar_vista()

    # --- formato ---
    def envolver(self, antes: str, despues: str, ejemplo: str) -> None:
        """Pone `antes` y `despues` alrededor de lo elegido (o de un texto de ejemplo, que queda elegido)."""
        cursor = self.texto.textCursor()
        elegido = _texto_seleccionado(cursor) or ejemplo
        inicio = cursor.selectionStart()
        cursor.insertText(f"{antes}{elegido}{despues}")
        cursor.setPosition(inicio + len(antes))
        cursor.setPosition(inicio + len(antes) + len(elegido), QTextCursor.KeepAnchor)
        self.texto.setTextCursor(cursor)
        self.texto.setFocus()

    def prefijar_lineas(self, prefijo: str, numerada: bool = False) -> None:
        """Agrega el prefijo a cada línea elegida (o a la línea del cursor)."""
        cursor = self.texto.textCursor()
        documento = self.texto.document()
        primero = documento.findBlock(cursor.selectionStart())
        ultimo = documento.findBlock(cursor.selectionEnd())
        cursor.beginEditBlock()
        bloque, numero = primero, 1
        while bloque.isValid():
            linea = QTextCursor(bloque)
            linea.movePosition(QTextCursor.StartOfBlock)
            linea.insertText(f"{numero}. " if numerada else prefijo)
            numero += 1
            if bloque == ultimo:
                break
            bloque = bloque.next()
        cursor.endEditBlock()
        self.texto.setFocus()

    def insertar_tabla(self) -> None:
        tabla = "\n| Columna 1 | Columna 2 | Columna 3 |\n|---|---|---|\n| | | |\n| | | |\n"
        self.texto.textCursor().insertText(tabla)
        self.texto.setFocus()


class PanelDientes(QWidget):
    """Los «dientes» del nodo: archivos chicos (scripts, notas, configs) que viajan pegados a él."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.dientes: list[dict[str, Any]] = []
        self._cargando = False
        fila = QHBoxLayout(self)
        fila.setContentsMargins(0, 0, 0, 0)

        izquierda = QVBoxLayout()
        self.lista = QListWidget()
        self.lista.setObjectName("listaDientes")
        self.lista.setMinimumWidth(200)
        self.lista.currentRowChanged.connect(self._mostrar)
        izquierda.addWidget(self.lista, 1)
        botones = QHBoxLayout()
        self.boton_agregar = self._boton("➕ Agregar", self.agregar)
        self.boton_eliminar = self._boton("🗑️ Quitar", self.quitar)
        self.boton_exportar = self._boton("💾 Exportar…", self.exportar)
        for boton in (self.boton_agregar, self.boton_eliminar, self.boton_exportar):
            botones.addWidget(boton)
        izquierda.addLayout(botones)
        fila.addLayout(izquierda, 0)

        derecha = QVBoxLayout()
        self.nombre = QLineEdit()
        self.nombre.setPlaceholderText("nombre_del_archivo.txt (la extensión elige el ícono)")
        self.nombre.textEdited.connect(self._nombre_cambiado)
        self.contenido = QPlainTextEdit()
        fuente = QFont("Consolas")
        fuente.setStyleHint(QFont.Monospace)
        fuente.setPointSizeF(10)
        self.contenido.setFont(fuente)
        self.contenido.setTabChangesFocus(True)
        self.contenido.textChanged.connect(self._contenido_cambiado)
        self.vacio = QLabel("Este nodo no tiene dientes. «➕ Agregar» crea uno (un archivo de texto pegado al nodo).")
        self.vacio.setObjectName("ayudaSuave")
        self.vacio.setWordWrap(True)
        derecha.addWidget(self.vacio)
        derecha.addWidget(self.nombre)
        derecha.addWidget(self.contenido, 1)
        fila.addLayout(derecha, 1)

    @staticmethod
    def _boton(texto: str, funcion) -> QPushButton:
        boton = QPushButton(texto)
        boton.setAutoDefault(False)
        boton.clicked.connect(funcion)
        return boton

    def cargar(self, dientes: list[dict[str, Any]]) -> None:
        self.dientes = copy.deepcopy(dientes)
        self.lista.clear()
        for diente in self.dientes:
            self.lista.addItem(QListWidgetItem(self._rotulo(diente)))
        self.lista.setCurrentRow(0 if self.dientes else -1)
        self._mostrar(self.lista.currentRow())

    @staticmethod
    def _rotulo(diente: dict[str, Any]) -> str:
        return f"📄 {diente.get('title') or 'sin nombre'}"

    def _mostrar(self, fila: int) -> None:
        hay = 0 <= fila < len(self.dientes)
        self._cargando = True
        self.nombre.setText(str(self.dientes[fila].get("title") or "") if hay else "")
        self.contenido.setPlainText(str(self.dientes[fila].get("content") or "") if hay else "")
        self._cargando = False
        for widget in (self.nombre, self.contenido):
            widget.setVisible(hay)
        self.vacio.setVisible(not self.dientes)
        self.boton_eliminar.setEnabled(hay)
        self.boton_exportar.setEnabled(hay)

    def _nombre_cambiado(self, texto: str) -> None:
        fila = self.lista.currentRow()
        if self._cargando or not 0 <= fila < len(self.dientes):
            return
        self.dientes[fila]["title"] = texto
        self.dientes[fila]["icon"] = tipo_diente(texto)
        self.lista.item(fila).setText(self._rotulo(self.dientes[fila]))

    def _contenido_cambiado(self) -> None:
        fila = self.lista.currentRow()
        if not self._cargando and 0 <= fila < len(self.dientes):
            self.dientes[fila]["content"] = self.contenido.toPlainText()

    def agregar(self) -> None:
        diente = {"title": "nuevo_diente.txt", "content": "", "icon": "txt", "pos": {"x": 0, "y": 0}}
        self.dientes.append(diente)
        self.lista.addItem(QListWidgetItem(self._rotulo(diente)))
        self.lista.setCurrentRow(len(self.dientes) - 1)
        self.nombre.setFocus()
        self.nombre.setSelection(0, len("nuevo_diente"))

    def quitar(self) -> None:
        fila = self.lista.currentRow()
        if 0 <= fila < len(self.dientes):
            del self.dientes[fila]
            self.lista.takeItem(fila)
            self._mostrar(self.lista.currentRow())

    def exportar(self) -> None:
        fila = self.lista.currentRow()
        if not 0 <= fila < len(self.dientes):
            return
        diente = self.dientes[fila]
        ruta, _filtro = QFileDialog.getSaveFileName(self, "Exportar diente", str(diente.get("title") or "diente.txt"))
        if not ruta:
            return
        try:
            Path(ruta).write_text(str(diente.get("content") or ""), encoding="utf-8")
        except OSError as error:
            log_error(f"No se pudo exportar el diente a {ruta}: {error}")
            QMessageBox.warning(self, "Exportar diente", f"No se pudo guardar el archivo.\n\n{error}")


class DialogoNodo(QDialog):
    """Ventana con todas las opciones de un nodo. Ctrl+Enter guarda y cierra; Escape cancela."""

    def __init__(
        self,
        escena: EscenaMapa,
        nodo: NodoMapa,
        parent: QWidget | None = None,
        pestania: str | None = None,
        nuevo_diente: bool = False,
        diente: int | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("editorNodo")
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.resize(920, 640)
        self.escena = escena
        self.nodo = nodo
        self._color: str | None = None
        self._menu_color: QMenu | None = None
        self._dificultad = 1
        self._original: dict[str, Any] = {}

        columna = QVBoxLayout(self)
        columna.setContentsMargins(16, 14, 16, 12)
        columna.setSpacing(10)
        columna.addLayout(self._fila_titulo())
        columna.addLayout(self._fila_datos())

        self.pestanias = QTabWidget()
        self.pestanias.setObjectName("pestaniasNodo")
        modo = escena.extra_mapa.get("defaultEditorMode")
        self.editor = EditorMarkdown(modo if isinstance(modo, str) else "split")
        self.dientes = PanelDientes()
        self.pestanias.addTab(self.editor, "📝 Descripción")
        self.pestanias.addTab(self.dientes, "🦷 Dientes")
        self.pestanias.addTab(self._panel_ajustes(), "⚙️ Ajustes")
        columna.addWidget(self.pestanias, 1)
        columna.addLayout(self._fila_botones())

        self._cargar(nodo)
        if pestania == "dientes":
            self.pestanias.setCurrentWidget(self.dientes)
        elif pestania == "ajustes":
            self.pestanias.setCurrentIndex(2)
        if nuevo_diente:
            self.dientes.agregar()
        elif diente is not None and 0 <= diente < len(self.dientes.dientes):
            self.dientes.lista.setCurrentRow(diente)  # el diente de la minipestaña que se clickeó
            self.dientes.contenido.setFocus()
        else:
            self.editor.texto.setFocus()
        for widget in self.findChildren(QWidget):
            widget.installEventFilter(self)

    # --- armado ---
    def _fila_titulo(self) -> QHBoxLayout:
        fila = QHBoxLayout()
        self.boton_padre = QToolButton()
        self.boton_padre.setText("◀")
        self.boton_padre.setProperty("variant", "navegar")
        self.boton_padre.clicked.connect(self._ir_al_padre)
        self.titulo = QLineEdit()
        self.titulo.setObjectName("tituloNodo")
        self.titulo.setPlaceholderText("Título del nodo")
        self.tiempo = QSpinBox()
        self.tiempo.setRange(0, 999_999)
        self.tiempo.setPrefix("⏱ ")
        self.tiempo.setSuffix(" min")
        self.tiempo.setToolTip("Tiempo estimado")
        self.tiempo.setMinimumWidth(110)
        self.boton_hijos = QToolButton()
        self.boton_hijos.setText("▶")
        self.boton_hijos.setProperty("variant", "navegar")
        self.boton_hijos.clicked.connect(self._ir_al_hijo)
        fila.addWidget(self.boton_padre)
        fila.addWidget(self.titulo, 1)
        fila.addWidget(self.tiempo)
        fila.addWidget(self.boton_hijos)
        return fila

    def _fila_datos(self) -> QHBoxLayout:
        fila = QHBoxLayout()
        fila.setSpacing(14)
        self.boton_color = QToolButton()
        self.boton_color.setObjectName("botonColorNodo")
        self.boton_color.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.boton_color.setPopupMode(QToolButton.InstantPopup)
        fila.addWidget(self.boton_color)

        estrellas = QHBoxLayout()
        estrellas.setSpacing(0)
        etiqueta = QLabel("Dificultad")
        etiqueta.setObjectName("ayudaSuave")
        estrellas.addWidget(etiqueta)
        estrellas.addSpacing(6)
        self.estrellas: list[QToolButton] = []
        for nivel in range(1, 11):
            estrella = QToolButton()
            estrella.setText("★")
            estrella.setProperty("variant", "estrella")
            estrella.setToolTip(f"Dificultad {nivel} de 10")
            estrella.setCursor(Qt.PointingHandCursor)
            estrella.clicked.connect(lambda _=False, n=nivel: self._poner_dificultad(n))
            self.estrellas.append(estrella)
            estrellas.addWidget(estrella)
        self.etiqueta_dificultad = QLabel()
        self.etiqueta_dificultad.setObjectName("ayudaSuave")
        estrellas.addSpacing(6)
        estrellas.addWidget(self.etiqueta_dificultad)
        fila.addLayout(estrellas)

        self.completado = QCheckBox("Completado")
        self.completado.setToolTip("Marca la tarea del nodo como hecha (✓ en el lienzo)")
        self.fijado = QCheckBox("Fijado")
        self.fijado.setToolTip("Un nodo fijado no se puede arrastrar")
        fila.addWidget(self.completado)
        fila.addWidget(self.fijado)
        fila.addStretch(1)
        return fila

    def _panel_ajustes(self) -> QWidget:
        panel = QWidget()
        formulario = QFormLayout(panel)
        formulario.setContentsMargins(16, 16, 16, 16)
        formulario.setSpacing(12)
        self.logica = QComboBox()
        self.logica.addItem("Y — se cumple cuando se cumplen todas sus entradas", "AND")
        self.logica.addItem("O — alcanza con que se cumpla una entrada", "OR")
        self.orden = QSpinBox()
        self.orden.setRange(0, 999_999)
        self.orden.setToolTip("Orden del nodo al exportar y al recorrer con Tab en MindWeaver 1")
        self.info_conexiones = QLabel()
        self.info_conexiones.setObjectName("ayudaSuave")
        formulario.addRow("Lógica de entrada", self.logica)
        formulario.addRow("Orden de exportación", self.orden)
        formulario.addRow("Conexiones", self.info_conexiones)
        return panel

    def _fila_botones(self) -> QHBoxLayout:
        fila = QHBoxLayout()
        ayuda = QLabel("Ctrl+Enter guarda y cierra · Esc cancela · ◀ ▶ van al padre y a los hijos")
        ayuda.setObjectName("ayudaSuave")
        fila.addWidget(ayuda)
        fila.addStretch(1)
        cancelar = QPushButton("Cancelar")
        cancelar.setAutoDefault(False)
        cancelar.clicked.connect(self.reject)
        aplicar = QPushButton("Aplicar")
        aplicar.setAutoDefault(False)
        aplicar.clicked.connect(self.aplicar)
        guardar = QPushButton("Guardar y cerrar")
        guardar.setProperty("variant", "primary")
        guardar.setAutoDefault(False)
        guardar.clicked.connect(self.accept)
        for boton in (cancelar, aplicar, guardar):
            fila.addWidget(boton)
        return fila

    # --- color y dificultad ---
    def _poner_color(self, color: str | None) -> None:
        self._color = None if not color or color.lower() == COLOR_NEUTRO else color
        nombre = next((n for n, v in PALETA_NODOS if self._color and v == self._color.lower()), None)
        self.boton_color.setText(f"Color: {nombre or (self._color or 'sin color')}")
        self.boton_color.setIcon(muestra_color(self._color))
        if self._menu_color is not None:
            self._menu_color.deleteLater()  # se arma de nuevo para marcar el color actual
        self._menu_color = QMenu(self.boton_color)
        self.boton_color.setMenu(agregar_submenu_color(self._menu_color, self._poner_color, self._color))

    def _poner_dificultad(self, nivel: int) -> None:
        self._dificultad = min(10, max(1, nivel))
        for i, estrella in enumerate(self.estrellas, start=1):
            estrella.setProperty("activa", "true" if i <= self._dificultad else "false")
            estrella.style().unpolish(estrella)
            estrella.style().polish(estrella)
        self.etiqueta_dificultad.setText(f"{self._dificultad}/10")

    # --- cargar / leer / aplicar ---
    def _estado_de(self, nodo: NodoMapa) -> dict[str, Any]:
        extra = nodo.extra
        indice = next((i for i, n in enumerate(self.escena.nodos()) if n is nodo), 0)
        return {
            "texto": nodo.texto,
            "description": nodo.descripcion,
            "color": color_de(nodo),
            "difficulty": nodo.dificultad,
            "time": nodo.tiempo,
            "isComplete": nodo.completado,
            "isPinned": nodo.fijado,
            "inputLogic": "OR" if extra.get("inputLogic") == "OR" else "AND",
            "orderIndex": max(0, entero(extra.get("orderIndex"), indice + 1)),
            "dientes": self.escena.dientes_de(nodo),
        }

    def _cargar(self, nodo: NodoMapa) -> None:
        self.nodo = nodo
        estado = self._estado_de(nodo)
        self.titulo.setText(estado["texto"])
        self.editor.cargar(estado["description"])
        self._poner_color(estado["color"])
        self._poner_dificultad(estado["difficulty"])
        self.tiempo.setValue(estado["time"])
        self.completado.setChecked(estado["isComplete"])
        self.fijado.setChecked(estado["isPinned"])
        self.logica.setCurrentIndex(1 if estado["inputLogic"] == "OR" else 0)
        self.orden.setValue(estado["orderIndex"])
        self.dientes.cargar(estado["dientes"])
        self._original = self.leer_formulario()
        self._actualizar_navegacion()
        self.pestanias.setTabText(1, f"🦷 Dientes ({len(estado['dientes'])})" if estado["dientes"] else "🦷 Dientes")
        self.setWindowTitle(f"{'Idea central' if nodo.es_raiz else 'Nodo'} · {estado['texto'][:60]}")
        entran = sum(1 for c in nodo.conexiones if c.destino is nodo)
        salen = len(nodo.conexiones) - entran
        inalambricas = sum(1 for c in nodo.conexiones if c.inalambrica)
        texto = f"{entran} entra{'n' if entran != 1 else ''} · {salen} sale{'n' if salen != 1 else ''}"
        if inalambricas:
            texto += f" · {inalambricas} inalámbrica{'s' if inalambricas != 1 else ''}"
        self.info_conexiones.setText(texto + ("  ·  es la idea central" if nodo.es_raiz else ""))

    def leer_formulario(self) -> dict[str, Any]:
        return {
            "texto": self.titulo.text(),
            "description": self.editor.valor(),
            "color": self._color,
            "difficulty": self._dificultad,
            "time": self.tiempo.value(),
            "isComplete": self.completado.isChecked(),
            "isPinned": self.fijado.isChecked(),
            "inputLogic": self.logica.currentData(),
            "orderIndex": self.orden.value(),
            "dientes": copy.deepcopy(self.dientes.dientes),
        }

    def hay_cambios(self) -> bool:
        return self.leer_formulario() != self._original

    def aplicar(self) -> None:
        """Escribe en el nodo solo lo que cambió."""
        actual = self.leer_formulario()
        cambios = {clave: valor for clave, valor in actual.items() if valor != self._original.get(clave)}
        if not cambios:
            return
        nodo = self.nodo
        if "texto" in cambios:
            nodo.etiqueta.setPlainText(cambios["texto"].strip() or "Nodo sin título")
        for clave in DATOS_DEL_NODO:
            if clave in cambios:
                nodo.extra[clave] = cambios[clave]
        if "color" in cambios:
            nodo.extra["color"] = cambios["color"] or COLOR_NEUTRO
        if "dientes" in cambios:
            dientes = [{**d, "icon": tipo_diente(str(d.get("title") or ""))} for d in cambios["dientes"]]
            self.escena.reemplazar_dientes(nodo, dientes)
        nodo.refrescar()
        pestania = self.pestanias.currentIndex()
        self._cargar(nodo)  # relee (los dientes nuevos ya tienen id) y deja todo «sin cambios»
        self.pestanias.setCurrentIndex(pestania)

    # --- navegación entre nodos ---
    def _actualizar_navegacion(self) -> None:
        padre = self.escena.padre_de(self.nodo)
        self.boton_padre.setEnabled(padre is not None)
        self.boton_padre.setToolTip(f"Ir al padre: {padre.texto}" if padre else "Este nodo no tiene padre")
        hijos = self.escena.hijos_de(self.nodo)
        self.boton_hijos.setEnabled(bool(hijos))
        self.boton_hijos.setMenu(None)
        self.boton_hijos.setPopupMode(QToolButton.DelayedPopup)
        if len(hijos) > 1:
            menu = QMenu(self.boton_hijos)
            for hijo in hijos:
                menu.addAction(hijo.texto[:60]).triggered.connect(lambda *_, h=hijo: self._ir_a(h))
            self.boton_hijos.setMenu(menu)
            self.boton_hijos.setPopupMode(QToolButton.InstantPopup)
            self.boton_hijos.setToolTip(f"Ir a uno de sus {len(hijos)} hijos")
        elif hijos:
            self.boton_hijos.setToolTip(f"Ir al hijo: {hijos[0].texto}")
        else:
            self.boton_hijos.setToolTip("Este nodo no tiene hijos")

    def _ir_al_padre(self) -> None:
        padre = self.escena.padre_de(self.nodo)
        if padre is not None:
            self._ir_a(padre)

    def _ir_al_hijo(self) -> None:
        hijos = self.escena.hijos_de(self.nodo)
        if len(hijos) == 1:
            self._ir_a(hijos[0])

    def _ir_a(self, nodo: NodoMapa) -> None:
        self.aplicar()
        self.escena._seleccionar_solo(nodo)
        self._cargar(nodo)

    # --- cerrar ---
    def accept(self) -> None:
        self.aplicar()
        super().accept()

    def reject(self) -> None:
        if self.hay_cambios():
            aviso = QMessageBox(QMessageBox.Question, "Cambios sin guardar", "Hay cambios sin guardar en este nodo.", parent=self)
            guardar = aviso.addButton("Guardar", QMessageBox.AcceptRole)
            descartar = aviso.addButton("Descartar", QMessageBox.DestructiveRole)
            seguir = aviso.addButton("Seguir editando", QMessageBox.RejectRole)
            aviso.setDefaultButton(seguir)
            aviso.exec()
            if aviso.clickedButton() is guardar:
                self.accept()
                return
            if aviso.clickedButton() is not descartar:
                return
        super().reject()

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:  # noqa: N802 (API de Qt)
        # Ctrl+Enter guarda y cierra desde cualquier campo (también desde los textos largos).
        if evento.type() == QEvent.KeyPress and evento.key() in (Qt.Key_Return, Qt.Key_Enter):
            if evento.modifiers() & Qt.ControlModifier:
                self.accept()
                return True
            if objeto is self.titulo:
                self.editor.texto.setFocus()  # Enter en el título pasa a la descripción
                return True
        return super().eventFilter(objeto, evento)
