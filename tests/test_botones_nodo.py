"""Botones del nodo al pasar el mouse y minipestañas de los dientes (como en MindWeaver 1)."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from mindweaver2.modules.mapa.botones_nodo import MAXIMO_PESTANIAS
from mindweaver2.modules.mapa.lienzo import EscenaMapa, VistaMapa


def _vista(escena: EscenaMapa) -> VistaMapa:
    vista = VistaMapa(escena)
    vista.resize(900, 600)
    vista.show()
    QApplication.processEvents()
    return vista


def _punto(vista: VistaMapa, punto_escena: QPointF):
    return vista.mapFromScene(punto_escena)


def _dientes(cantidad: int) -> list[dict]:
    return [{"title": f"archivo{i}.py", "content": f"print({i})", "icon": "py"} for i in range(cantidad)]


def test_el_hover_muestra_los_botones_y_al_salir_se_esconden(app):
    escena = EscenaMapa()
    hijo = escena.agregar_hijo(editar=False)
    vista = _vista(escena)
    assert hijo.botones is None  # no se crean hasta que pasa el mouse
    QTest.mouseMove(vista.viewport(), _punto(vista, hijo.centro()))
    QApplication.processEvents()
    assert hijo.botones is not None and hijo.botones.isVisible()
    assert set(hijo.botones.visibles()) == {"padre", "hijo", "hermano", "diente", "fijar", "eliminar"}
    QTest.mouseMove(vista.viewport(), _punto(vista, hijo.centro() + QPointF(0, 300)))
    QApplication.processEvents()
    assert not hijo.botones.isVisible()


def test_la_idea_central_no_ofrece_padre_hermano_ni_eliminar(app):
    escena = EscenaMapa()
    escena.raiz.mostrar_botones()
    assert set(escena.raiz.botones.visibles()) == {"hijo", "diente", "fijar"}


def test_clic_en_el_boton_de_hijo_agrega_un_hijo(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    vista = _vista(escena)
    QTest.mouseMove(vista.viewport(), _punto(vista, nodo.centro()))
    boton = nodo.botones.botones["hijo"]
    posicion = QPointF(nodo.pos())
    QTest.mouseClick(vista.viewport(), Qt.LeftButton, Qt.NoModifier, _punto(vista, boton.scenePos()))
    QApplication.processEvents()
    assert len(escena.hijos_de(nodo)) == 1
    assert nodo.pos() == posicion  # el clic no arrastró el nodo


def test_botones_padre_hermano_fijar_y_eliminar(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    nodo.mostrar_botones()
    botones = nodo.botones.botones

    botones["padre"].pulsar()  # el nodo «antes»: queda entre la raíz y el nodo
    nuevo_padre = escena.padre_de(nodo)
    assert nuevo_padre is not escena.raiz and escena.padre_de(nuevo_padre) is escena.raiz

    botones["hermano"].pulsar()
    assert len(escena.hijos_de(nuevo_padre)) == 2

    botones["fijar"].pulsar()
    assert nodo.fijado
    botones["fijar"].pulsar()
    assert not nodo.fijado

    antes = escena.cantidad_nodos()
    botones["eliminar"].pulsar()
    assert escena.cantidad_nodos() == antes - 1 and nodo.scene() is None


def test_agregar_padre_a_un_nodo_suelto(app):
    escena = EscenaMapa()
    suelto = escena.agregar_nodo_suelto(QPointF(400, 200), editar=False)
    padre = escena.agregar_padre(suelto, editar=False)
    assert escena.padre_de(suelto) is padre and padre.centro().x() < suelto.centro().x()


def test_a_la_izquierda_de_la_raiz_el_hijo_va_a_la_izquierda(app):
    escena = EscenaMapa()
    izquierda = escena.agregar_nodo("Izquierda", QPointF(-500, 0), escena.raiz)
    izquierda.mostrar_botones()
    botones = izquierda.botones.botones
    assert botones["hijo"].pos().x() < botones["padre"].pos().x()
    hijo = botones["hijo"]
    hijo.pulsar()
    assert escena.hijos_de(izquierda)[0].centro().x() < izquierda.centro().x()


def test_boton_diente_abre_el_editor_con_un_diente_nuevo(app, monkeypatch):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    vista = _vista(escena)
    pedidos = []
    monkeypatch.setattr(vista, "abrir_nodo", lambda *a, **k: pedidos.append((a, k)) or True)
    nodo.mostrar_botones()
    nodo.botones.botones["diente"].pulsar()
    QApplication.processEvents()
    assert pedidos == [((nodo,), {"pestania": "dientes", "nuevo_diente": True})]


def test_los_dientes_se_ven_como_minipestanias(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    alto_sin = nodo.rect().height()
    escena.reemplazar_dientes(nodo, _dientes(2))
    assert [p.texto for p in nodo.pestanias] == ["archivo0.py", "archivo1.py"]
    assert all(p.icono == "🐍" for p in nodo.pestanias)
    assert nodo.rect().height() > alto_sin
    for pestania in nodo.pestanias:  # pegadas al pie, dentro del nodo
        assert nodo.rect().contains(pestania.mapRectToParent(pestania.rect))
    escena.reemplazar_dientes(nodo, [])
    assert nodo.pestanias == [] and nodo.rect().height() == alto_sin


def test_muchos_dientes_terminan_en_una_pestania_mas(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    escena.reemplazar_dientes(nodo, _dientes(10))
    assert len(nodo.pestanias) == MAXIMO_PESTANIAS
    assert nodo.pestanias[-1].texto == f"+{10 - MAXIMO_PESTANIAS + 1}"


def test_los_dientes_de_un_mapa_cargado_tienen_pestanias(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    escena.reemplazar_dientes(nodo, _dientes(3))
    copia = EscenaMapa(escena.a_dict())
    reabierto = next(n for n in copia.nodos() if n.texto == nodo.texto)
    assert [p.texto for p in reabierto.pestanias] == ["archivo0.py", "archivo1.py", "archivo2.py"]


def test_clic_en_una_minipestania_abre_ese_diente(app, monkeypatch):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    escena.reemplazar_dientes(nodo, _dientes(3))
    vista = _vista(escena)
    pedidos = []
    monkeypatch.setattr(vista, "abrir_nodo", lambda *a, **k: pedidos.append((a, k)) or True)
    pestania = nodo.pestanias[1]
    centro = pestania.mapToScene(pestania.rect.center())
    QTest.mouseMove(vista.viewport(), _punto(vista, centro))
    QTest.mouseClick(vista.viewport(), Qt.LeftButton, Qt.NoModifier, _punto(vista, centro))
    QApplication.processEvents()
    QApplication.processEvents()
    assert pedidos == [((nodo,), {"pestania": "dientes", "diente": 1})]


def test_el_editor_abre_con_el_diente_elegido(app):
    escena = EscenaMapa()
    nodo = escena.agregar_hijo(editar=False)
    escena.reemplazar_dientes(nodo, _dientes(3))
    vista = VistaMapa(escena)
    dialogo = vista.crear_dialogo(nodo, pestania="dientes", diente=2)
    assert dialogo.pestanias.currentWidget() is dialogo.dientes
    assert dialogo.dientes.lista.currentRow() == 2
    assert dialogo.dientes.contenido.toPlainText() == "print(2)"
