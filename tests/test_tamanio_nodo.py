"""Cambiar el tamaño de los nodos arrastrando la esquina (y que viaje en el formato del 1)."""

import json

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent

from mindweaver2.modules.mapa.formato_v1 import (
    CLAVE_MW2,
    escribir_archivo,
    leer_archivo,
    mapa_a_v1,
    v1_a_mapa,
)
from mindweaver2.modules.mapa.lienzo import ALTO_MINIMO_NODO, ANCHO_MINIMO_NODO, EscenaMapa, VistaMapa
from mindweaver2.modules.mapa.plantillas import CARPETA_PLANTILLAS


def _mouse(vista: VistaMapa, tipo, punto_escena: QPointF, botones=Qt.LeftButton) -> None:
    punto = QPointF(vista.mapFromScene(punto_escena))
    global_ = QPointF(vista.viewport().mapToGlobal(punto.toPoint()))
    boton = Qt.NoButton if tipo == QEvent.MouseMove else Qt.LeftButton
    evento = QMouseEvent(tipo, punto, global_, boton, botones, Qt.NoModifier)
    vista.viewport().setFocus()
    from PySide6.QtWidgets import QApplication

    QApplication.sendEvent(vista.viewport(), evento)


def _vista(app) -> tuple[EscenaMapa, VistaMapa]:
    escena = EscenaMapa()
    vista = VistaMapa(escena)
    vista.resize(900, 700)
    vista.show()
    app.processEvents()
    return escena, vista


def test_arrastrar_la_esquina_cambia_el_tamanio(app):
    escena, vista = _vista(app)
    nodo = escena.agregar_hijo(editar=False)
    nodo.etiqueta.setPlainText("Un texto bastante largo para ver cómo se reacomoda al ancho nuevo")
    vista.centerOn(nodo)
    app.processEvents()
    hijo = escena.agregar_hijo(nodo, editar=False)
    ancho_antes = nodo.rect().width()
    esquina = nodo.mapToScene(nodo.rect().bottomRight()) - QPointF(3, 3)
    assert isinstance(vista.itemAt(vista.mapFromScene(esquina)), type(nodo.manija))
    assert nodo.manija.cursor().shape() == Qt.SizeFDiagCursor

    _mouse(vista, QEvent.MouseButtonPress, esquina)
    _mouse(vista, QEvent.MouseMove, esquina + QPointF(-60, 40))
    _mouse(vista, QEvent.MouseButtonRelease, esquina + QPointF(-60, 40), Qt.NoButton)

    assert nodo.tamanio_manual
    assert abs(nodo.rect().width() - (ancho_antes - 60)) <= 1
    assert nodo.extra["size"]["width"] == round(nodo.rect().width())
    # El texto se reacomoda al ancho nuevo y las conexiones siguen al borde del nodo.
    assert nodo.etiqueta.textWidth() == nodo.rect().width() - 2 * nodo.RELLENO
    conexion = escena.conexion_entre(nodo, hijo)
    assert conexion.path().elementAt(0).x == nodo.punto_lateral(derecho=True).x()
    vista.close()


def test_tamanio_minimo_y_texto_que_no_entra(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    nodo.fijar_tamanio(5, 5)
    assert nodo.rect().width() == ANCHO_MINIMO_NODO
    assert nodo.rect().height() >= ALTO_MINIMO_NODO
    assert nodo.extra["size"] == {"width": ANCHO_MINIMO_NODO, "height": ALTO_MINIMO_NODO}
    # Si el texto no entra a lo alto, el nodo crece (sin cambiar lo que eligió el usuario).
    nodo.etiqueta.setPlainText("Mucho texto " * 20)
    assert nodo.rect().width() == ANCHO_MINIMO_NODO
    assert nodo.rect().height() > 200
    assert nodo.extra["size"]["height"] == ALTO_MINIMO_NODO
    # Más ancho que el automático también se puede.
    nodo.fijar_tamanio(500, 120)
    assert nodo.rect().width() == 500


def test_nodo_fijado_no_se_redimensiona(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    ancho = nodo.rect().width()
    escena.cambiar_dato([nodo], "isPinned", True)
    assert not nodo.manija.isVisible()
    assert not nodo.fijar_tamanio(400, 200)
    assert nodo.rect().width() == ancho and not nodo.tamanio_manual
    escena.cambiar_dato([nodo], "isPinned", False)
    assert nodo.manija.isVisible()


def test_manija_se_ve_al_elegir_el_nodo(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    nodo.setSelected(False)
    assert not nodo.manija.visible_ahora()
    nodo.setSelected(True)
    assert nodo.manija.visible_ahora()


def test_doble_clic_en_la_manija_vuelve_al_automatico(app):
    escena, vista = _vista(app)
    nodo = escena.agregar_hijo(editar=False)
    automatico = nodo.rect().width()
    nodo.fijar_tamanio(400, 150)
    vista.centerOn(nodo)
    app.processEvents()
    abiertos = []
    escena.abrir_nodo_pedido.connect(abiertos.append)
    esquina = nodo.mapToScene(nodo.rect().bottomRight()) - QPointF(3, 3)
    _mouse(vista, QEvent.MouseButtonPress, esquina)
    _mouse(vista, QEvent.MouseButtonRelease, esquina, Qt.NoButton)
    _mouse(vista, QEvent.MouseButtonDblClick, esquina)
    _mouse(vista, QEvent.MouseButtonRelease, esquina, Qt.NoButton)
    assert not nodo.tamanio_manual and "size" not in nodo.extra
    assert nodo.rect().width() == automatico
    assert abiertos == []  # el doble clic en la manija no abre el editor
    vista.close()


def test_el_tamanio_vuelve_al_reabrir_en_formato_del_1(app, tmp_path):
    escena = EscenaMapa()
    grande = escena.agregar_hijo(editar=False)
    grande.etiqueta.setPlainText("Grande")
    grande.fijar_tamanio(321, 147)
    justo = escena.agregar_hijo(editar=False)
    justo.etiqueta.setPlainText("Justo 180×80")
    justo.fijar_tamanio(180, 80)
    largo = escena.agregar_hijo(editar=False)
    largo.etiqueta.setPlainText("Automático con mucho texto " * 4)
    ruta = tmp_path / "tamanios.json"
    escribir_archivo(ruta, escena.a_dict(), "Tamaños")

    archivo = json.loads(ruta.read_text(encoding="utf-8"))
    por_titulo = {n["title"]: n for n in archivo["nodes"]}
    assert por_titulo["Grande"]["size"] == {"width": 321, "height": 147}  # el mismo campo que usa el 1
    assert por_titulo["Justo 180×80"]["size"] == {"width": 180, "height": 80}

    _titulo, datos = leer_archivo(ruta)
    reabierta = EscenaMapa(datos)
    nodos = {n.texto: n for n in reabierta.nodos()}
    assert nodos["Grande"].tamanio_manual
    assert (nodos["Grande"].rect().width(), nodos["Grande"].rect().height()) == (321, 147)
    assert nodos["Justo 180×80"].tamanio_manual and nodos["Justo 180×80"].rect().width() == 180
    # Un nodo automático sigue siéndolo aunque el archivo le haya puesto un tamaño para el 1.
    assert not nodos["Automático con mucho texto " * 4].tamanio_manual
    assert not nodos["Idea central"].tamanio_manual


def test_tamanios_que_vienen_del_1(app):
    cafe = json.loads((CARPETA_PLANTILLAS / "cafe_v1.json").read_text(encoding="utf-8"))
    cafe["nodes"][0]["size"] = {"width": 180, "height": 80}  # el de fábrica del 1: automático
    escena = EscenaMapa(v1_a_mapa(cafe))
    nodos = escena.nodos()
    assert not nodos[0].tamanio_manual
    assert nodos[1].tamanio_manual and nodos[1].rect().width() == cafe["nodes"][1]["size"]["width"]

    # Guardado por el 2 como automático y después agrandado en el 1: gana lo del 1.
    nodos[1].etiqueta.setPlainText("Un título largo que pasa los 180 de ancho " * 3)
    nodos[1].volver_a_tamanio_automatico()
    archivo = mapa_a_v1(escena.a_dict(), "Café")
    id_nodo = str(archivo["nodes"][1]["id"])
    assert archivo[CLAVE_MW2]["tamanioAuto"][id_nodo] == list(archivo["nodes"][1]["size"].values())
    reabierta = EscenaMapa(v1_a_mapa(archivo))
    assert not reabierta.nodos()[1].tamanio_manual
    archivo["nodes"][1]["size"] = {"width": 400, "height": 200}
    agrandada = EscenaMapa(v1_a_mapa(archivo))
    assert agrandada.nodos()[1].tamanio_manual and agrandada.nodos()[1].rect().width() == 400
