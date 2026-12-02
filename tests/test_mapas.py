"""Archivos de MindWeaver 1, plantillas, mapa gigante, edición con teclado y cursores."""

import json

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QEnterEvent, QKeyEvent
from PySide6.QtTest import QTest

from mindweaver2.core.almacen import crear_configuracion, crear_sesion
from mindweaver2.modules.mapa.formato_v1 import (
    CLAVE_MW2,
    ErrorArchivoMapa,
    escribir_archivo,
    leer_archivo,
    mapa_a_v1,
    v1_a_mapa,
)
from mindweaver2.modules.mapa.lienzo import EscenaMapa
from mindweaver2.modules.mapa.plantillas import CARPETA_PLANTILLAS, PLANTILLAS, mapa_gigante, obtener_plantilla
from mindweaver2.ui.ventana_principal import VentanaPrincipal

CAFE_V1 = CARPETA_PLANTILLAS / "cafe_v1.json"


def _cafe() -> dict:
    return json.loads(CAFE_V1.read_text(encoding="utf-8"))


def _clave_conexion(c: dict) -> tuple:
    return (c["fromNode"], c["fromPortId"], c["toNode"], c["toPortId"], c.get("isWireless", False))


def test_archivo_del_1_ida_y_vuelta_sin_perder_nada(app):
    original = _cafe()
    escena = EscenaMapa(v1_a_mapa(original))
    assert escena.cantidad_nodos() == 10
    assert escena.raiz.texto == "1. Seleccionar Ingredientes"  # primer nodo sin entradas
    assert sum(1 for i in escena.items() if i.zValue() == -2) == len(original["canvasObjects"])

    guardado = mapa_a_v1(escena.a_dict(), original["canvasTitle"])
    assert guardado["nodes"] == original["nodes"]
    assert sorted(map(_clave_conexion, guardado["connections"])) == sorted(map(_clave_conexion, original["connections"]))
    for clave in ("canvasObjects", "mininodes", "backgroundColor", "uuid", "canvasTitle"):
        assert guardado[clave] == original[clave]
    assert guardado[CLAVE_MW2]["raiz"] == 1


def test_nodos_nuevos_salen_con_formato_que_el_1_acepta(app):
    escena = EscenaMapa(v1_a_mapa(_cafe()))
    nuevo = escena.agregar_hijo(escena.raiz, editar=False)
    nuevo.etiqueta.setPlainText("Agregado en el 2")
    archivo = mapa_a_v1(escena.a_dict(), "Café")
    nodo = next(n for n in archivo["nodes"] if n["title"] == "Agregado en el 2")
    assert nodo["id"] == 11 and nodo["size"]["width"] >= 180
    conexion = next(c for c in archivo["connections"] if c["toNode"] == 11)
    # El 1 descarta conexiones sin puertos: tienen que existir en los dos nodos.
    assert any(p["id"] == conexion["toPortId"] for p in nodo["inputs"])
    origen = next(n for n in archivo["nodes"] if n["id"] == conexion["fromNode"])
    assert any(p["id"] == conexion["fromPortId"] for p in origen["outputs"])


def test_la_idea_central_se_recuerda_al_reabrir(app, tmp_path):
    escena = EscenaMapa(v1_a_mapa(_cafe()))
    ruta = tmp_path / "cafe.json"
    escribir_archivo(ruta, escena.a_dict(), "Café")
    titulo, datos = leer_archivo(ruta)
    assert titulo == "cafe"
    assert EscenaMapa(datos).raiz.texto == "1. Seleccionar Ingredientes"


def test_archivos_invalidos_avisan(app, tmp_path):
    roto = tmp_path / "roto.json"
    roto.write_text("{esto no es json", encoding="utf-8")
    otro = tmp_path / "otro.json"
    otro.write_text('{"hola": 1}', encoding="utf-8")
    for ruta in (roto, otro, tmp_path / "no_existe.json"):
        try:
            leer_archivo(ruta)
        except ErrorArchivoMapa:
            continue
        raise AssertionError(f"{ruta.name} debería fallar")


def test_mapa_del_1_vacio_o_con_ciclos(app):
    vacio = EscenaMapa(v1_a_mapa({"nodes": [], "connections": [], "canvasTitle": "Nada"}))
    assert vacio.cantidad_nodos() == 1 and vacio.raiz.texto == "Nada"
    ciclo = {
        "nodes": [{"id": 1, "title": "A", "pos": {"x": 0, "y": 0}}, {"id": 2, "title": "B", "pos": {"x": 300, "y": 0}}],
        "connections": [
            {"fromNode": 1, "fromPortId": "a", "toNode": 2, "toPortId": "b"},
            {"fromNode": 2, "fromPortId": "c", "toNode": 1, "toPortId": "d"},
        ],
    }
    escena = EscenaMapa(v1_a_mapa(ciclo))
    assert escena.raiz.texto == "A"
    escena.ordenar()  # no se cuelga con el ciclo
    hijo = next(n for n in escena.nodos() if n.texto == "B")
    escena._seleccionar_solo(hijo)
    assert escena.eliminar_seleccionados() == 1  # borra B; A es la idea central y queda


def test_plantillas_y_mapa_gigante(app):
    for plantilla in PLANTILLAS:
        datos = plantilla.crear(50) if plantilla.pide_cantidad else plantilla.crear()
        escena = EscenaMapa(datos)
        assert escena.cantidad_nodos() >= 1, plantilla.id
    gigante = EscenaMapa(mapa_gigante(2000))
    assert gigante.cantidad_nodos() == 2000
    # Ordenado: las ramas quedan a los dos lados y nada se superpone en una misma columna.
    xs = {round(n.pos().x()) for n in gigante.nodos()}
    assert min(xs) < gigante.raiz.pos().x() < max(xs)
    assert gigante.sceneRect().contains(gigante.itemsBoundingRect())


def test_abrir_y_guardar_desde_la_ventana(app, tmp_path):
    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    assert ventana.abrir_archivo(str(CAFE_V1))
    assert ventana.area.tabText(ventana.area.currentIndex()) == "cafe_v1"
    cantidad = ventana.area.count()
    assert ventana.abrir_archivo(str(CAFE_V1))  # ya estaba abierto: no duplica la pestaña
    assert ventana.area.count() == cantidad
    destino = tmp_path / "copia"
    assert ventana.guardar_archivo_como(str(destino))
    assert (tmp_path / "copia.json").exists()
    assert ventana.area.vista_actual().ruta.endswith("copia.json")
    ventana.guardar_sesion()
    pestanias = ventana.sesion.obtener("pestanias")
    assert any(p.get("ruta", "") and p["ruta"].endswith("copia.json") for p in pestanias)
    ventana.crear_desde_plantilla(obtener_plantilla("gigante"), 300)
    assert ventana.area.escena_actual().cantidad_nodos() == 300
    ventana.close()


def _tecla(app, escena, tecla, modificadores=Qt.NoModifier):
    # Sin pantalla la ventana nunca queda activa y la escena inactiva no le pasa el Tab al texto:
    # se le entrega directo al ítem con foco, que es lo que hace Qt con la ventana activa.
    escena.focusItem().sceneEvent(QKeyEvent(QEvent.KeyPress, tecla, modificadores))


def test_teclado_mientras_se_edita_un_nodo(app):
    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    ventana.show()
    ventana.crear_desde_plantilla(obtener_plantilla("vacio"))
    vista = ventana.area.vista_actual()
    escena = vista.escena
    vista.setFocus()
    hijo = escena.agregar_hijo()  # queda editando
    QTest.keyClicks(vista, "Hola")
    QTest.keyClick(vista, Qt.Key_Backspace)
    QTest.keyClick(vista, Qt.Key_Delete)  # mientras se escribe, Supr no borra el nodo
    assert hijo.texto == "Hol" and escena.cantidad_nodos() == 2
    _tecla(app, escena, Qt.Key_Tab)  # Tab: termina y crea un hijo
    assert escena.cantidad_nodos() == 3 and escena.padre_de(escena.seleccionado()) is hijo
    assert "\t" not in hijo.texto
    _tecla(app, escena, Qt.Key_Return, Qt.ControlModifier)  # Ctrl+Enter: hermano
    assert escena.cantidad_nodos() == 4 and escena.padre_de(escena.seleccionado()) is hijo
    _tecla(app, escena, Qt.Key_Escape)
    assert not escena.seleccionado().etiqueta.editando
    ventana.registro.obtener("nodo.eliminar").trigger()  # ya sin editar, Supr borra el nodo elegido
    assert escena.cantidad_nodos() == 3
    ventana.close()


def test_cursor_de_borde_no_queda_pegado(app):
    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    ventana.show()
    ventana.showNormal()
    raiz = ventana.centralWidget()

    class Movimiento:
        def type(self):
            return QEvent.MouseMove

        def position(self):
            return QPointF(2, raiz.height() / 2)

    ventana.marco._filtrar_evento(raiz, Movimiento())
    assert raiz.cursor().shape() == Qt.SizeHorCursor
    # Entrar rápido al área de mapas (sin pasar por un MouseMove de la raíz) limpia el cursor.
    app.sendEvent(ventana.area, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))
    assert not raiz.testAttribute(Qt.WA_SetCursor)
    assert ventana.area.vista_actual().escena.raiz.cursor().shape() == Qt.OpenHandCursor
    ventana.close()
