"""Editor de nodo (doble clic), menús de clic derecho y conexiones hechas a mano."""

import json

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMenu

from mindweaver2.core.almacen import crear_configuracion, crear_sesion
from mindweaver2.modules.mapa.editor_nodo import DialogoNodo, tipo_diente
from mindweaver2.modules.mapa.formato_v1 import mapa_a_v1, v1_a_mapa
from mindweaver2.modules.mapa.lienzo import ALTO_INDICADORES, EscenaMapa, VistaMapa
from mindweaver2.modules.mapa.menus import crear_menu
from mindweaver2.modules.mapa.plantillas import CARPETA_PLANTILLAS
from mindweaver2.ui.ventana_principal import VentanaPrincipal

CAFE_V1 = CARPETA_PLANTILLAS / "cafe_v1.json"


def _cafe() -> dict:
    return json.loads(CAFE_V1.read_text(encoding="utf-8"))


def _textos(menu: QMenu) -> list[str]:
    return [a.text().split("\t")[0].strip() for a in menu.actions() if not a.isSeparator()]


def _buscar(menu: QMenu, texto: str):
    for accion in menu.actions():
        if texto in accion.text().split("\t")[0]:
            return accion
        if accion.menu() and (encontrada := _buscar(accion.menu(), texto)):
            return encontrada
    return None


def _accion(menu: QMenu, texto: str):
    accion = _buscar(menu, texto)
    assert accion is not None, f"No hay «{texto}» en el menú: {_textos(menu)}"
    return accion


def test_editor_cambia_todo_y_vuelve_al_formato_del_1(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    dialogo = DialogoNodo(escena, nodo)
    assert not dialogo.hay_cambios()
    dialogo.titulo.setText("Comprar café")
    dialogo.editor.texto.setPlainText("# Lista\n* grano\n* filtro")
    dialogo._poner_color("#e74c3c")
    dialogo._poner_dificultad(7)
    dialogo.tiempo.setValue(25)
    dialogo.completado.setChecked(True)
    dialogo.fijado.setChecked(True)
    dialogo.logica.setCurrentIndex(1)
    dialogo.dientes.agregar()
    dialogo.dientes.nombre.setText("receta.py")
    dialogo.dientes._nombre_cambiado("receta.py")
    dialogo.dientes.contenido.setPlainText("print('hola')")
    assert dialogo.hay_cambios()
    alto_antes = nodo.rect().height()
    dialogo.accept()

    assert nodo.texto == "Comprar café" and nodo.completado and nodo.fijado and nodo.tiempo == 25
    assert nodo.dificultad == 7 and nodo.color_propio.name() == "#e74c3c" and nodo.dientes == 1
    assert not nodo.flags() & nodo.GraphicsItemFlag.ItemIsMovable  # fijado: no se arrastra
    # fila de íconos y, debajo, la minipestaña del diente
    assert len(nodo.pestanias) == 1 and nodo.alto_pestanias > 0
    assert nodo.rect().height() > alto_antes + ALTO_INDICADORES
    assert "grano" in nodo.toolTip()

    archivo = mapa_a_v1(escena.a_dict(), "Prueba")
    guardado = next(n for n in archivo["nodes"] if n["title"] == "Comprar café")
    assert guardado["isComplete"] and guardado["isPinned"] and guardado["difficulty"] == 7
    assert guardado["time"] == 25 and guardado["inputLogic"] == "OR" and guardado["color"] == "#e74c3c"
    assert guardado["description"].startswith("# Lista")
    (diente,) = archivo["mininodes"]
    assert diente["parentId"] == guardado["id"] and diente["title"] == "receta.py"
    assert diente["icon"] == "py" and diente["content"] == "print('hola')"

    # Reabierto en el 2: los dientes y los datos siguen ahí.
    copia = EscenaMapa(v1_a_mapa(archivo))
    reabierto = next(n for n in copia.nodos() if n.texto == "Comprar café")
    assert reabierto.dientes == 1 and reabierto.completado
    assert DialogoNodo(copia, reabierto).dientes.dientes[0]["content"] == "print('hola')"


def test_editor_sin_cambios_no_toca_un_mapa_del_1(app):
    original = _cafe()
    escena = EscenaMapa(v1_a_mapa(original))
    for nodo in escena.nodos():
        dialogo = DialogoNodo(escena, nodo)
        assert not dialogo.hay_cambios(), nodo.texto
        dialogo.accept()
    guardado = mapa_a_v1(escena.a_dict(), original["canvasTitle"])
    assert guardado["nodes"] == original["nodes"]
    assert guardado["mininodes"] == original["mininodes"]


def test_editor_navega_al_padre_y_a_los_hijos_guardando(app):
    escena = EscenaMapa()
    hijo = escena.agregar_hijo(editar=False)
    nieto = escena.agregar_hijo(hijo, editar=False)
    dialogo = DialogoNodo(escena, hijo)
    assert dialogo.boton_padre.isEnabled() and dialogo.boton_hijos.isEnabled()
    dialogo.titulo.setText("Rama")
    dialogo._ir_al_hijo()
    assert dialogo.nodo is nieto and hijo.texto == "Rama"  # al moverse guarda el anterior
    assert not dialogo.boton_hijos.isEnabled()
    dialogo._ir_al_padre()
    dialogo._ir_al_padre()
    assert dialogo.nodo is escena.raiz and not dialogo.boton_padre.isEnabled()


def test_formato_markdown(app):
    escena = EscenaMapa()
    dialogo = DialogoNodo(escena, escena.raiz)
    editor = dialogo.editor
    editor.texto.setPlainText("hola")
    cursor = editor.texto.textCursor()
    cursor.select(cursor.SelectionType.Document)
    editor.texto.setTextCursor(cursor)
    editor.envolver("**", "**", "negrita")
    assert editor.valor() == "**hola**"
    editor.texto.setPlainText("uno\ndos")
    cursor = editor.texto.textCursor()
    cursor.select(cursor.SelectionType.Document)
    editor.texto.setTextCursor(cursor)
    editor.prefijar_lineas("", numerada=True)
    assert editor.valor() == "1. uno\n2. dos"
    editor.poner_modo("preview")
    assert editor.texto.isHidden() and not editor.vista.isHidden()
    assert tipo_diente("algo.PS1") == "ps1" and tipo_diente("sin_extension") == "generic"


def test_menu_de_nodo_varios_conexion_y_lienzo(app):
    escena = EscenaMapa()
    vista = VistaMapa(escena)
    hijo = escena.agregar_hijo(editar=False)
    otro = escena.agregar_hermano(editar=False)

    menu = crear_menu(vista, hijo.etiqueta, QPointF())  # clic derecho sobre el texto = sobre el nodo
    assert hijo.isSelected() and not otro.isSelected()
    assert "📝  Abrir nodo…" in _textos(menu)
    _accion(menu, "Completado").trigger()
    assert hijo.completado
    _accion(menu, "Verde").trigger()
    assert hijo.color_propio.name() == "#2ecc71"
    _accion(menu, "Agregar hijo").trigger()
    assert escena.padre_de(escena.seleccionado()) is hijo

    escena.clearSelection()
    hijo.setSelected(True)
    otro.setSelected(True)
    varios = crear_menu(vista, otro, QPointF())
    assert "2 nodos elegidos" in _textos(varios) and "📝  Abrir nodo…" not in _textos(varios)
    _accion(varios, "Fijado").trigger()
    assert hijo.fijado and otro.fijado
    _accion(varios, "★★★★★★★★★★").trigger()
    assert hijo.dificultad == otro.dificultad == 10

    raiz = crear_menu(vista, escena.raiz, QPointF())
    assert not _accion(raiz, "idea central no se borra").isEnabled()

    conexion = next(c for c in hijo.conexiones if c.destino is hijo)
    menu_conexion = crear_menu(vista, conexion, QPointF())
    _accion(menu_conexion, "inalámbrica").trigger()
    assert conexion.inalambrica and conexion.pen().style() == Qt.DashLine
    _accion(menu_conexion, "Insertar nodo").trigger()
    medio = escena.seleccionado()
    assert escena.padre_de(medio) is escena.raiz and escena.padre_de(hijo) is medio
    assert all(c.inalambrica for c in medio.conexiones)  # sigue siendo inalámbrica

    cantidad = escena.cantidad_nodos()
    lienzo = crear_menu(vista, None, QPointF(500, 500))
    _accion(lienzo, "Nuevo nodo acá").trigger()
    suelto = escena.seleccionado()
    assert escena.cantidad_nodos() == cantidad + 1 and escena.padre_de(suelto) is None
    assert suelto.sceneBoundingRect().contains(QPointF(500, 500))


def test_conexiones_a_mano(app):
    escena = EscenaMapa()
    vista = VistaMapa(escena)
    vista.resize(800, 600)
    hijo = escena.agregar_hijo(editar=False)
    suelto = escena.agregar_nodo_suelto(QPointF(400, 300), editar=False)
    assert escena.conectar_nodos(hijo, suelto) is not None
    assert escena.conectar_nodos(suelto, hijo) is None  # ya estaban conectados
    assert escena.conectar_nodos(hijo, hijo) is None
    conexion = escena.conexion_entre(hijo, suelto)
    escena.eliminar_conexion(conexion)
    assert escena.conexion_entre(hijo, suelto) is None and conexion.scene() is None

    vista.empezar_conexion(hijo)
    assert vista.conectando
    vista.cancelar_conexion()
    assert not vista.conectando and vista._linea_guia is None


def test_conexion_se_puede_clickear_cerca_de_la_linea(app):
    escena = EscenaMapa()
    hijo = escena.agregar_hijo(editar=False)
    conexion = next(c for c in hijo.conexiones if c.destino is hijo)
    punta = conexion.path().pointAtPercent(0.5)
    assert conexion.contains(punta + QPointF(0, 4))  # a 4 px de la línea todavía la agarra
    assert not conexion.contains(punta + QPointF(0, 30))


def test_doble_clic_y_enter_abren_el_editor(app, monkeypatch):
    escena = EscenaMapa()
    vista = VistaMapa(escena)
    vista.resize(800, 600)
    vista.show()
    hijo = escena.agregar_hijo(editar=False)
    vista.centerOn(hijo)
    abiertos = []
    monkeypatch.setattr(vista, "abrir_nodo", lambda nodo=None, **_: abiertos.append(nodo or escena.seleccionado()) or True)
    punto = vista.mapFromScene(hijo.sceneBoundingRect().center())
    QTest.mouseDClick(vista.viewport(), Qt.LeftButton, Qt.NoModifier, punto)
    QTest.qWait(20)  # se abre después del evento del mouse
    assert abiertos == [hijo] and not hijo.etiqueta.editando
    QTest.keyClick(vista, Qt.Key_Return)
    assert abiertos == [hijo, hijo]


def test_acciones_de_la_ribbon(app):
    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    assert ventana.ribbon.ubicacion("nodo.abrir") == ("MAPA", "NODOS")
    assert ventana.ribbon.ubicacion("nodo.completado") == ("MAPA", "ESTADO")
    escena = ventana.area.escena_actual()
    escena._seleccionar_solo(escena.raiz)
    ventana.registro.obtener("nodo.completado").trigger()
    assert escena.raiz.completado
    ventana.registro.obtener("nodo.fijar").trigger()
    assert escena.raiz.fijado
    ventana.registro.obtener("nodo.conectar").trigger()
    assert ventana.area.vista_actual().conectando
    ventana.close()


# --- conectar con eventos de mouse reales y agregar padre ---


def _vista_con_dos_nodos():
    escena = EscenaMapa()
    vista = VistaMapa(escena)
    vista.resize(900, 600)
    vista.show()
    hijo = escena.agregar_hijo(editar=False)
    suelto = escena.agregar_nodo_suelto(QPointF(150, 220), editar=False)
    vista.centerOn(QPointF(100, 100))
    QTest.qWait(10)
    return escena, vista, hijo, suelto


def _clic_en(vista, nodo):
    punto = vista.mapFromScene(nodo.sceneBoundingRect().center())
    QTest.mouseMove(vista.viewport(), punto)
    QTest.mousePress(vista.viewport(), Qt.LeftButton, Qt.NoModifier, punto)
    QTest.mouseRelease(vista.viewport(), Qt.LeftButton, Qt.NoModifier, punto)


def test_conectar_con_el_mouse(app):
    escena, vista, hijo, suelto = _vista_con_dos_nodos()
    vista.empezar_conexion(hijo)
    # La línea guía sigue al mouse y su punta queda justo bajo el cursor, encima del nodo destino.
    punto = vista.mapFromScene(suelto.sceneBoundingRect().center())
    QTest.mouseMove(vista.viewport(), punto)
    assert vista._linea_guia.line().p2() == vista.mapToScene(punto)
    _clic_en(vista, suelto)
    assert escena.conexion_entre(hijo, suelto) is not None
    assert not vista.conectando and escena.seleccionado() is suelto
    # Un clic en el vacío cancela sin conectar nada.
    vista.empezar_conexion(suelto)
    QTest.mouseClick(vista.viewport(), Qt.LeftButton, Qt.NoModifier, vista.mapFromScene(QPointF(900, 900)))
    assert not vista.conectando


def test_conectar_desde_el_menu_de_clic_derecho(app):
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QContextMenuEvent
    from PySide6.QtWidgets import QApplication

    escena, vista, hijo, suelto = _vista_con_dos_nodos()
    punto = vista.mapFromScene(hijo.sceneBoundingRect().center())

    def elegir_en_el_menu() -> None:
        menu = QApplication.activePopupWidget()
        accion = _accion(menu, "Conectar con otro nodo")
        menu.setActiveAction(accion)
        QTest.keyClick(menu, Qt.Key_Return)

    QTimer.singleShot(50, elegir_en_el_menu)
    evento = QContextMenuEvent(QContextMenuEvent.Mouse, punto, vista.viewport().mapToGlobal(punto))
    QApplication.sendEvent(vista.viewport(), evento)  # bloquea en QMenu.exec hasta elegir
    assert vista.conectando
    _clic_en(vista, suelto)
    assert escena.conexion_entre(hijo, suelto) is not None


def test_agregar_padre(app):
    escena = EscenaMapa()
    hijo = escena.agregar_hijo(editar=False)
    nieto = escena.agregar_hijo(hijo, editar=False)
    x_nieto = nieto.pos().x()
    assert escena.agregar_padre(escena.raiz) is None  # la idea central no lleva padre

    nuevo = escena.agregar_padre(hijo, editar=False)
    assert escena.padre_de(nuevo) is escena.raiz and escena.padre_de(hijo) is nuevo
    assert escena.conexion_entre(escena.raiz, hijo) is None
    assert escena.seleccionado() is nuevo
    # La rama se corrió para hacerle lugar: nada se pisa.
    assert not nuevo.sceneBoundingRect().intersects(hijo.sceneBoundingRect())
    assert nuevo.sceneBoundingRect().right() < hijo.sceneBoundingRect().left()
    assert nieto.pos().x() > x_nieto and escena.padre_de(nieto) is hijo

    suelto = escena.agregar_nodo_suelto(QPointF(600, 400), editar=False)
    padre_suelto = escena.agregar_padre(suelto, editar=False)
    assert escena.padre_de(suelto) is padre_suelto and escena.padre_de(padre_suelto) is None
    assert padre_suelto.sceneBoundingRect().right() < suelto.sceneBoundingRect().left()


def test_agregar_padre_desde_menu_ribbon_y_teclado(app):
    escena = EscenaMapa()
    vista = VistaMapa(escena)
    hijo = escena.agregar_hijo(editar=False)
    menu_raiz = crear_menu(vista, escena.raiz, QPointF())
    assert not _accion(menu_raiz, "Agregar padre").isEnabled()
    _accion(crear_menu(vista, hijo, QPointF()), "Agregar padre").trigger()
    assert escena.padre_de(hijo) is escena.seleccionado() and escena.seleccionado().etiqueta.editando
    # Shift+Tab mientras se escribe: termina y le agrega otro padre.
    medio = escena.seleccionado()
    # Sin pantalla la escena no queda activa: la tecla se le entrega directo al texto con foco.
    escena.focusItem().sceneEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Backtab, Qt.ShiftModifier))
    assert escena.padre_de(medio) is escena.seleccionado() and not medio.etiqueta.editando

    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    assert ventana.ribbon.ubicacion("nodo.padre") == ("MAPA", "NODOS")
    escena = ventana.area.escena_actual()
    hijo = escena.agregar_hijo(editar=False)
    ventana.registro.obtener("nodo.padre").trigger()
    assert escena.padre_de(hijo) is escena.seleccionado() is not None
    ventana.close()
