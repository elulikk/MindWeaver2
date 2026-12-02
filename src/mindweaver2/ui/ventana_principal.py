"""Ventana principal: ribbon + pestañas de mapas + barra de estado, sin marco del sistema."""

from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt, QTimer
from PySide6.QtGui import QActionGroup, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from mindweaver2 import __version__
from mindweaver2.core.actualizador import (
    REPO_GITHUB,
    InfoActualizacion,
    aplicar_actualizacion,
    buscar_actualizacion,
    reiniciar_aplicacion,
)
from mindweaver2.core.almacen import AlmacenJson
from mindweaver2.core.logger import log_error, log_info
from mindweaver2.core.versiones import leer_changelog_local
from mindweaver2.ui.buscador import BuscadorAcciones
from mindweaver2.modules.mapa.formato_v1 import (
    EXTENSION,
    FILTRO_ARCHIVOS,
    ErrorArchivoMapa,
    escribir_archivo,
    leer_archivo,
)
from mindweaver2.modules.mapa.lienzo import NodoMapa
from mindweaver2.modules.mapa.plantillas import NODOS_MAPA_GIGANTE, PLANTILLAS, Plantilla
from mindweaver2.ui.dialogos import DialogoPlantillas, dialogo_actualizacion, dialogo_atajos, dialogo_novedades
from mindweaver2.ui.marco import MarcoVentana
from mindweaver2.ui.pestanias import AreaDeTrabajo
from mindweaver2.ui.ribbon import DefinicionPestania, RegistroAcciones, Ribbon
from mindweaver2.ui.tareas import TareaEnSegundoPlano
from mindweaver2.ui.temas import aplicar_tema

AUTOGUARDADO_MS = 30_000

DISPOSICION_RIBBON = [
    DefinicionPestania(
        "MAPA",
        "cyan",
        [
            ("Archivo", ["archivo.abrir", "archivo.guardar", "archivo.guardar_como", "mapa.plantilla"]),
            ("Pestañas", ["mapa.nuevo", "mapa.duplicar", "mapa.renombrar", "mapa.cerrar", "mapa.reabrir"]),
            ("Nodos", ["nodo.hijo", "nodo.hermano", "nodo.padre", "nodo.abrir", "nodo.editar", "nodo.eliminar"]),
            ("Estado", ["nodo.completado", "nodo.fijar", "nodo.conectar"]),
        ],
    ),
    DefinicionPestania(
        "VISTA",
        "violeta",
        [
            ("Zoom", ["vista.acercar", "vista.alejar", "vista.centrar"]),
            ("Orden", ["vista.ordenar"]),
            ("Tema", ["vista.tema_oscuro", "vista.tema_claro"]),
        ],
    ),
    DefinicionPestania(
        "AYUDA",
        "rosa",
        [
            ("Actualizaciones", ["ayuda.actualizaciones", "ayuda.novedades"]),
            ("Ayuda", ["ayuda.atajos", "ayuda.acerca"]),
        ],
    ),
]


class VentanaPrincipal(QMainWindow):
    def __init__(self, config: AlmacenJson, sesion: AlmacenJson) -> None:
        super().__init__()
        self.config = config
        self.sesion = sesion
        self.tokens: dict[str, str] = {}
        self._tareas: set[TareaEnSegundoPlano] = set()
        self._reiniciando = False
        self.setWindowTitle(f"MindWeaver 2 — v{__version__}")
        self.setMinimumSize(760, 480)
        self.setAcceptDrops(True)

        raiz = QWidget()
        raiz.setObjectName("raizVentana")
        columna = QVBoxLayout(raiz)
        columna.setSpacing(0)

        self.area = AreaDeTrabajo()
        self.registro = RegistroAcciones(self)
        self._registrar_acciones()
        self.ribbon = Ribbon(self.registro, config)
        self.buscador = BuscadorAcciones(self.registro, self.ribbon, al_terminar=self._enfocar_lienzo)
        self.ribbon.construir(DISPOSICION_RIBBON)

        divisor = QFrame()
        divisor.setObjectName("divisorRibbon")
        divisor.setFixedHeight(2)
        self.barra_estado = QStatusBar()
        self.barra_estado.setSizeGripEnabled(False)
        self.etiqueta_estado = QLabel()
        self.barra_estado.addPermanentWidget(self.etiqueta_estado)

        columna.addWidget(self.ribbon)
        columna.addWidget(divisor)
        columna.addWidget(self.area, 1)
        columna.addWidget(self.barra_estado)
        self.setCentralWidget(raiz)

        self.marco = MarcoVentana(self, raiz, self.ribbon, extra_derecha=self.buscador)
        self.aplicar_tema(config.obtener("tema"), guardar=False)
        self._restaurar_sesion()

        self.area.pestanias_cambiadas.connect(self.guardar_sesion)
        self._autoguardado = QTimer(self, interval=AUTOGUARDADO_MS, timeout=self.guardar_sesion)
        self._autoguardado.start()
        self._refresco_estado = QTimer(self, interval=400, timeout=self._actualizar_estado)
        self._refresco_estado.start()
        self.barra_estado.showMessage("Listo. Ctrl+K busca cualquier acción · F1 muestra los atajos", 8000)

    # --- acciones ---
    def _registrar_acciones(self) -> None:
        r = self.registro.registrar
        a = self.area
        r("mapa.nuevo", "Nuevo\nmapa", "🗺️", lambda: a.nuevo_mapa(), "Ctrl+N", "Abre un mapa nuevo en otra pestaña")
        r("mapa.duplicar", "Duplicar\nmapa", "📑", lambda: a.duplicar(), "Ctrl+D", "Copia el mapa actual en otra pestaña")
        r("mapa.renombrar", "Renombrar", "🏷️", lambda: a.renombrar(), "Ctrl+R", "Cambia el nombre de la pestaña")
        r("mapa.cerrar", "Cerrar\nmapa", "✖️", a.cerrar_actual, "Ctrl+W", "Cierra la pestaña (se puede reabrir)")
        r("mapa.reabrir", "Reabrir\ncerrado", "♻️", self._reabrir, "Ctrl+Shift+T", "Vuelve a abrir el último mapa cerrado")
        r("archivo.abrir", "Abrir", "📂", lambda: self.abrir_archivo(), "Ctrl+O",
          "Abre un mapa .json (de MindWeaver 1 o 2)")
        r("archivo.guardar", "Guardar", "💾", self.guardar_archivo, "Ctrl+S",
          "Guarda el mapa en su archivo (formato compatible con MindWeaver 1)")
        r("archivo.guardar_como", "Guardar\ncomo…", "📝", self.guardar_archivo_como, "Ctrl+Shift+S",
          "Guarda el mapa en un archivo nuevo")
        r("mapa.plantilla", "Desde\nplantilla", "🧩", self.nuevo_desde_plantilla, "Ctrl+Shift+N",
          "Abre un mapa nuevo a partir de una plantilla")
        r("mapa.siguiente", "Pestaña siguiente", "➡️", a.siguiente, "Ctrl+Tab")
        r("mapa.anterior", "Pestaña anterior", "⬅️", a.anterior, "Ctrl+Shift+Tab")
        r("nodo.hijo", "Agregar\nhijo", "🌱", self._en_escena(lambda e: e.agregar_hijo()), "Tab", "Agrega un nodo hijo al elegido")
        r("nodo.hermano", "Agregar\nhermano", "🌿", self._en_escena(lambda e: e.agregar_hermano()),
          ["Ctrl+Return", "Ctrl+Enter"], "Agrega un nodo al lado del elegido")
        r("nodo.padre", "Agregar\npadre", "🌳", self._agregar_padre, "Shift+Tab",
          "Mete un nodo nuevo entre el elegido y su padre (o le da padre a un nodo suelto)")
        r("nodo.abrir", "Abrir\nnodo", "📝", self._abrir_nodo, None,
          "Abre el editor del nodo: descripción, color, dificultad, tiempo, dientes… (doble clic o Enter)")
        r("nodo.editar", "Editar\ntexto", "✍️", self._editar_nodo, "F2", "Edita el texto del nodo elegido")
        r("nodo.completado", "Completado", "✔️", lambda: self._alternar_dato("isComplete"), "Ctrl+Space",
          "Marca o desmarca los nodos elegidos como completados")
        r("nodo.fijar", "Fijar", "📌", lambda: self._alternar_dato("isPinned"), None,
          "Fija los nodos elegidos para que no se muevan (o los suelta)")
        r("nodo.conectar", "Conectar\nnodos", "🔗", self._conectar_nodo, None,
          "Conecta el nodo elegido con el próximo nodo que cliquees")
        r("nodo.eliminar", "Eliminar", "🗑️", self._eliminar_nodos, "Delete", "Borra los nodos elegidos con su rama")
        r("vista.acercar", "Acercar", "🔍", self._en_vista(lambda v: v.acercar()), ["Ctrl++", "Ctrl+="])
        r("vista.alejar", "Alejar", "🔎", self._en_vista(lambda v: v.alejar()), "Ctrl+-")
        r("vista.centrar", "Encuadrar", "🎯", self._en_vista(lambda v: v.encuadrar()), "Ctrl+0", "Muestra todo el mapa")
        r("vista.ordenar", "Ordenar\nmapa", "🪄", self._ordenar_mapa, "Ctrl+Shift+O",
          "Acomoda las ramas a los dos lados de la idea central")
        oscuro = r("vista.tema_oscuro", "Tema\noscuro", "🌙", lambda: self.aplicar_tema("oscuro"))
        claro = r("vista.tema_claro", "Tema\nclaro", "☀️", lambda: self.aplicar_tema("claro"))
        r("vista.alternar_tema", "Alternar tema claro / oscuro", "🌓", self._alternar_tema, "Ctrl+Shift+L")
        grupo_tema = QActionGroup(self)
        for accion in (oscuro, claro):
            accion.setCheckable(True)
            grupo_tema.addAction(accion)
        r("app.buscar", "Buscar acción", "🔍", lambda: self.buscador.enfocar(), "Ctrl+K")
        r("ayuda.actualizaciones", "Buscar\nactualizaciones", "🔄", self.buscar_actualizaciones, None,
          "Se fija en GitHub si hay una versión nueva")
        r("ayuda.novedades", "Ver\nnovedades", "📰", self.ver_novedades, None, "Muestra el changelog")
        r("ayuda.atajos", "Atajos", "⌨️", self.ver_atajos, "F1", "Lista de atajos de teclado")
        r("ayuda.acerca", "Acerca de", "ℹ️", self.ver_acerca_de)

    def _en_escena(self, funcion):
        def ejecutar() -> None:
            escena = self.area.escena_actual()
            if escena is not None:
                funcion(escena)
        return ejecutar

    def _en_vista(self, funcion):
        def ejecutar() -> None:
            vista = self.area.vista_actual()
            if vista is not None:
                funcion(vista)
        return ejecutar

    def _editar_nodo(self) -> None:
        escena = self.area.escena_actual()
        nodo = escena.seleccionado() if escena else None
        if nodo is not None:
            nodo.etiqueta.empezar_edicion()

    def _abrir_nodo(self) -> None:
        vista = self.area.vista_actual()
        if vista is not None and not vista.abrir_nodo():
            self.barra_estado.showMessage("Elegí un nodo para abrirlo.", 3000)

    def _alternar_dato(self, clave: str) -> None:
        escena = self.area.escena_actual()
        if escena is None:
            return
        elegidos = [n for n in escena.selectedItems() if isinstance(n, NodoMapa)]
        if elegidos:
            escena.cambiar_dato(elegidos, clave, not all(bool(n.extra.get(clave)) for n in elegidos))

    def _agregar_padre(self) -> None:
        escena = self.area.escena_actual()
        nodo = escena.seleccionado() if escena else None
        if nodo is None:
            self.barra_estado.showMessage("Elegí el nodo al que querés agregarle un padre.", 3000)
        elif escena.agregar_padre(nodo) is None:
            self.barra_estado.showMessage("La idea central no puede tener padre.", 3000)

    def _conectar_nodo(self) -> None:
        vista = self.area.vista_actual()
        nodo = vista.escena.seleccionado() if vista else None
        if nodo is None:
            self.barra_estado.showMessage("Elegí el nodo desde el que querés conectar.", 3000)
            return
        vista.empezar_conexion(nodo)
        vista.setFocus()
        self.barra_estado.showMessage("Cliqueá el nodo a conectar (Escape cancela).", 6000)

    def _eliminar_nodos(self) -> None:
        escena = self.area.escena_actual()
        if escena is None:
            return
        borrados = escena.eliminar_seleccionados()
        if borrados:
            self.barra_estado.showMessage(f"Se borraron {borrados} nodo(s).", 4000)

    def _ordenar_mapa(self) -> None:
        escena = self.area.escena_actual()
        if escena is None:
            return
        acomodados = escena.ordenar()
        vista = self.area.vista_actual()
        if vista is not None:
            vista.encuadrar()
        self.barra_estado.showMessage(f"Mapa ordenado ({acomodados} nodos).", 4000)

    # --- archivos ---
    def abrir_archivo(self, ruta: str | None = None) -> bool:
        if not ruta:
            ruta, _filtro = QFileDialog.getOpenFileName(self, "Abrir mapa", self._carpeta_archivos(), FILTRO_ARCHIVOS)
            if not ruta:
                return False
        ya_abierta = self.area.indice_con_ruta(ruta)
        if ya_abierta >= 0:
            self.area.setCurrentIndex(ya_abierta)
            self.barra_estado.showMessage("Ese mapa ya estaba abierto.", 3000)
            return True
        inicio = time.perf_counter()
        try:
            titulo, datos = leer_archivo(ruta)
        except ErrorArchivoMapa as error:
            log_error(str(error))
            QMessageBox.warning(self, "Abrir mapa", str(error))
            return False
        vista = self.area.nuevo_mapa(titulo, datos, ruta=ruta)
        vista.encuadrar()
        self.config.guardar_valor("carpeta_archivos", str(Path(ruta).parent))
        segundos = time.perf_counter() - inicio
        cantidad = vista.escena.cantidad_nodos()
        log_info(f"Mapa abierto: {ruta} ({cantidad} nodos, {segundos:.2f} s)")
        self.barra_estado.showMessage(f"Abierto «{Path(ruta).name}»: {cantidad} nodos en {segundos:.2f} s.", 6000)
        return True

    def guardar_archivo(self) -> bool:
        vista = self.area.vista_actual()
        if vista is None:
            return False
        if not vista.ruta:
            return self.guardar_archivo_como()
        return self._escribir(vista, vista.ruta)

    def guardar_archivo_como(self, ruta: str | None = None) -> bool:
        vista = self.area.vista_actual()
        if vista is None:
            return False
        if not ruta:
            nombre = self.area.tabText(self.area.currentIndex())
            sugerido = vista.ruta or str(Path(self._carpeta_archivos()) / f"{nombre}{EXTENSION}")
            ruta, _filtro = QFileDialog.getSaveFileName(self, "Guardar mapa", sugerido, FILTRO_ARCHIVOS)
            if not ruta:
                return False
        if not Path(ruta).suffix:
            ruta += EXTENSION
        if not self._escribir(vista, ruta):
            return False
        indice = self.area.indexOf(vista)
        vista.ruta = ruta
        self.area.setTabText(indice, Path(ruta).stem)
        self.area.actualizar_ayuda(indice)
        self.config.guardar_valor("carpeta_archivos", str(Path(ruta).parent))
        self.guardar_sesion()
        return True

    def _escribir(self, vista, ruta: str) -> bool:
        try:
            escribir_archivo(ruta, vista.escena.a_dict(), self.area.tabText(self.area.indexOf(vista)))
        except ErrorArchivoMapa as error:
            log_error(str(error))
            QMessageBox.warning(self, "Guardar mapa", str(error))
            return False
        log_info(f"Mapa guardado: {ruta}")
        self.barra_estado.showMessage(f"Guardado en «{Path(ruta).name}» (también se abre en MindWeaver 1).", 5000)
        return True

    def _carpeta_archivos(self) -> str:
        carpeta = self.config.obtener("carpeta_archivos")
        return carpeta if isinstance(carpeta, str) and Path(carpeta).is_dir() else str(Path.home())

    def dragEnterEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if any(url.toLocalFile().lower().endswith(EXTENSION) for url in evento.mimeData().urls()):
            evento.acceptProposedAction()

    def dropEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        for url in evento.mimeData().urls():
            ruta = url.toLocalFile()
            if ruta.lower().endswith(EXTENSION):
                self.abrir_archivo(ruta)
        evento.acceptProposedAction()

    # --- plantillas ---
    def nuevo_desde_plantilla(self) -> None:
        dialogo = DialogoPlantillas(PLANTILLAS, self)
        if dialogo.exec() != QDialog.Accepted or dialogo.elegida() is None:
            return
        self.crear_desde_plantilla(dialogo.elegida())

    def crear_desde_plantilla(self, plantilla: Plantilla, cantidad: int | None = None) -> None:
        if plantilla.pide_cantidad and cantidad is None:
            cantidad, aceptado = QInputDialog.getInt(
                self, plantilla.nombre, "¿Cuántos nodos?", NODOS_MAPA_GIGANTE, 10, 50_000, 500
            )
            if not aceptado:
                return
        inicio = time.perf_counter()
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            datos = plantilla.crear(cantidad) if plantilla.pide_cantidad else plantilla.crear()
            vista = self.area.nuevo_mapa(plantilla.nombre, datos)
            vista.encuadrar()
        except (OSError, ValueError, KeyError) as error:
            log_error(f"No se pudo crear la plantilla {plantilla.id}: {error}", con_traza=True)
            QMessageBox.warning(self, "Plantillas", f"No se pudo crear «{plantilla.nombre}».\n\n{error}")
            return
        finally:
            QApplication.restoreOverrideCursor()
        segundos = time.perf_counter() - inicio
        cantidad_nodos = vista.escena.cantidad_nodos()
        log_info(f"Plantilla {plantilla.id}: {cantidad_nodos} nodos en {segundos:.2f} s")
        self.barra_estado.showMessage(f"«{plantilla.nombre}»: {cantidad_nodos} nodos en {segundos:.2f} s.", 6000)

    def _reabrir(self) -> None:
        if not self.area.reabrir_ultima():
            self.barra_estado.showMessage("No hay mapas cerrados para reabrir.", 3000)

    def _enfocar_lienzo(self) -> None:
        vista = self.area.vista_actual()
        if vista is not None:
            vista.setFocus()

    # --- tema ---
    def aplicar_tema(self, nombre: str | None, guardar: bool = True) -> None:
        self.tokens = aplicar_tema(QApplication.instance(), nombre)
        self.area.aplicar_tema(self.tokens)
        self.marco.aplicar_tema(self.tokens)
        accion = self.registro.obtener(f"vista.tema_{self.tokens['id']}")
        if accion is not None:
            accion.setChecked(True)
        if guardar:
            self.config.guardar_valor("tema", self.tokens["id"])

    def _alternar_tema(self) -> None:
        self.aplicar_tema("claro" if self.tokens.get("id") == "oscuro" else "oscuro")

    # --- sesión y geometría ---
    def _restaurar_sesion(self) -> None:
        abiertas = self.area.restaurar(
            {"pestanias": self.sesion.obtener("pestanias"), "activa": self.sesion.obtener("activa")}
        )
        if abiertas == 0:
            self.area.nuevo_mapa()
        log_info(f"Sesión restaurada: {abiertas} mapa(s)")

    def guardar_sesion(self) -> None:
        self.sesion.reemplazar(self.area.a_dict())

    def mostrar(self) -> None:
        geometria = self.config.obtener("geometria_ventana")
        restaurada = False
        if geometria:
            restaurada = self.restoreGeometry(QByteArray.fromBase64(geometria.encode("ascii")))
        if not restaurada:
            self.resize(1280, 800)
            pantalla = QGuiApplication.primaryScreen()
            if pantalla is not None:
                self.move(pantalla.availableGeometry().center() - self.rect().center())
        self.show()
        self.marco.aplicar_estilo_nativo()
        self.activateWindow()
        self._enfocar_lienzo()

    def changeEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        if evento.type() == evento.Type.WindowStateChange and hasattr(self, "marco"):
            self.marco.actualizar_estado()
        super().changeEvent(evento)

    def closeEvent(self, evento) -> None:  # noqa: N802 (API de Qt)
        self.guardar_sesion()
        self.config.guardar_valor("geometria_ventana", bytes(self.saveGeometry().toBase64()).decode("ascii"))
        for tarea in list(self._tareas):
            tarea.wait(5000)
        super().closeEvent(evento)

    # --- barra de estado ---
    def _actualizar_estado(self) -> None:
        vista = self.area.vista_actual()
        if vista is None:
            return
        nodos = vista.escena.cantidad_nodos()
        self.etiqueta_estado.setText(f"{nodos} nodo{'s' if nodos != 1 else ''}  ·  zoom {round(vista.zoom_actual() * 100)}%")

    # --- tareas en segundo plano ---
    def _lanzar(self, funcion, al_terminar, al_fallar) -> None:
        tarea = TareaEnSegundoPlano(funcion, self)
        self._tareas.add(tarea)
        tarea.terminada.connect(al_terminar)
        tarea.fallo.connect(al_fallar)
        tarea.finished.connect(lambda: self._tareas.discard(tarea))
        tarea.start()

    # --- actualizaciones y ayuda ---
    def buscar_actualizaciones(self) -> None:
        self.barra_estado.showMessage("Buscando actualizaciones…")
        self._lanzar(buscar_actualizacion, self._al_encontrar_actualizacion, self._al_fallar_busqueda)

    def _al_fallar_busqueda(self, error: str) -> None:
        self.barra_estado.clearMessage()
        QMessageBox.warning(self, "Actualizaciones", f"No se pudo buscar actualizaciones.\n\n{error}")

    def _al_encontrar_actualizacion(self, info: InfoActualizacion) -> None:
        self.barra_estado.clearMessage()
        if not info.hay_nueva:
            QMessageBox.information(self, "Actualizaciones", f"Estás al día: tenés la última versión (v{__version__}).")
            return
        dialogo = dialogo_actualizacion(info, __version__, self)
        if dialogo.exec() == QDialog.Accepted:
            self._aplicar_actualizacion(info)

    def _aplicar_actualizacion(self, info: InfoActualizacion) -> None:
        self.guardar_sesion()
        progreso = QProgressDialog(f"Bajando e instalando la v{info.version}…", "", 0, 0, self)
        progreso.setWindowTitle("Actualizando MindWeaver 2")
        progreso.setCancelButton(None)
        progreso.setWindowModality(Qt.WindowModal)
        progreso.setMinimumDuration(0)
        progreso.show()

        def listo(metodo: str) -> None:
            progreso.close()
            QMessageBox.information(
                self, "Actualización lista", f"Se instaló la v{info.version} ({metodo}).\nMindWeaver 2 se va a reiniciar."
            )
            try:
                reiniciar_aplicacion()
            except OSError as error:
                log_error(f"No se pudo reiniciar sola: {error}")
                QMessageBox.warning(self, "Reinicio", "No se pudo reiniciar sola: abrila de nuevo a mano.")
            self._reiniciando = True
            self.close()

        def fallo(error: str) -> None:
            progreso.close()
            QMessageBox.critical(self, "Actualización", f"No se pudo actualizar. No se cambió nada importante.\n\n{error}")

        self._lanzar(lambda: aplicar_actualizacion(info), listo, fallo)

    def ver_novedades(self) -> None:
        texto = leer_changelog_local()
        if texto is None:
            QMessageBox.information(
                self, "Novedades", f"No encontré el CHANGELOG local. Lo podés ver en github.com/{REPO_GITHUB}."
            )
            return
        dialogo_novedades(texto, self).exec()

    def ver_atajos(self) -> None:
        filas = []
        for _id, accion in self.registro.items():
            atajos = " / ".join(s.toString() for s in accion.shortcuts())
            if atajos:
                filas.append((accion.text().replace("\n", " "), atajos))
        dialogo_atajos(filas, self).exec()

    def ver_acerca_de(self) -> None:
        QMessageBox.about(
            self,
            "Acerca de MindWeaver 2",
            f"<h3>MindWeaver 2 · v{__version__}</h3>"
            "<p>Editor de mapas mentales de escritorio, hecho con Python y Qt.</p>"
            f'<p><a href="https://github.com/{REPO_GITHUB}">github.com/{REPO_GITHUB}</a></p>'
            "<p>Hecho en San Martín de los Andes, Argentina.</p>",
        )
