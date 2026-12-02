from mindweaver2.core.almacen import crear_configuracion, crear_sesion
from mindweaver2.modules.mapa.lienzo import EscenaMapa
from mindweaver2.ui.ventana_principal import VentanaPrincipal


def _ventana(app):
    return VentanaPrincipal(crear_configuracion(), crear_sesion())


def test_escena_hijos_hermanos_borrado_y_guardado(app):
    escena = EscenaMapa()
    hijo = escena.agregar_hijo(editar=False)
    escena.agregar_hermano(editar=False)
    escena.agregar_hijo(hijo, editar=False)
    assert len(escena.nodos()) == 4
    datos = escena.a_dict()
    copia = EscenaMapa(datos)
    assert len(copia.nodos()) == 4 and copia.raiz.texto == "Idea central"
    escena.clearSelection()
    hijo.setSelected(True)
    assert escena.eliminar_seleccionados() == 2  # el hijo y su nieto
    escena.clearSelection()
    escena.raiz.setSelected(True)
    assert escena.eliminar_seleccionados() == 0  # la idea central no se borra


def test_datos_rotos_no_rompen_la_escena(app):
    escena = EscenaMapa({"nodos": "cualquier cosa"})
    assert len(escena.nodos()) == 1


def test_ribbon_pestanias_colores_y_favoritos(app):
    ventana = _ventana(app)
    ribbon = ventana.ribbon
    assert ribbon.nombres_pestanias() == ["PRINCIPAL", "MAPA", "VISTA", "AYUDA"]
    assert ribbon.ubicacion("nodo.hijo") == ("MAPA", "NODOS")
    ribbon.ir_a_pestania("VISTA")
    assert ribbon.property("tab_accent") == "violeta"
    assert ventana.config.obtener("pestania_ribbon") == "VISTA"

    ribbon.agregar_favorito("vista.acercar")
    ribbon.reconstruir_principal()
    assert "vista.acercar" in crear_configuracion().obtener("favoritos")
    ribbon.quitar_favorito("vista.acercar")
    assert "vista.acercar" not in ribbon.favoritos()
    ribbon.agregar_favorito("no.existe")
    assert "no.existe" not in ribbon.favoritos()
    ventana.close()


def test_pestanias_de_mapas_historial_y_sesion(app):
    ventana = _ventana(app)
    area = ventana.area
    assert area.count() == 1
    area.nuevo_mapa("Ideas")
    area.escena_actual().agregar_hijo(editar=False)
    area.duplicar()
    assert area.count() == 3 and area.tabText(2) == "Ideas (copia)"
    area.cerrar(1)
    assert area.count() == 2 and area.cantidad_en_historial == 1
    assert area.reabrir_ultima()
    assert area.tabText(area.currentIndex()) == "Ideas"
    assert len(area.escena_actual().nodos()) == 2
    area.cerrar_otras(area.currentIndex())
    assert area.count() == 1
    area.cerrar(0)
    assert area.count() == 1  # siempre queda un mapa abierto
    area.nuevo_mapa("Guardado")
    ventana.close()

    otra = _ventana(app)
    assert otra.area.count() == 2 and otra.area.tabText(1) == "Guardado"
    assert otra.area.currentIndex() == 1  # vuelve a la pestaña que estaba activa
    otra.close()


def test_buscador_y_tema(app):
    ventana = _ventana(app)
    resultados = ventana.buscador.buscar("actualizacion")
    assert resultados and resultados[0].id_accion == "ayuda.actualizaciones"
    assert ventana.buscador.buscar("hijo")[0].id_accion == "nodo.hijo"
    cantidad = len(ventana.area.escena_actual().nodos())
    ventana.buscador.ejecutar("nodo.hijo")
    assert len(ventana.area.escena_actual().nodos()) == cantidad + 1
    assert ventana.ribbon.tabText(ventana.ribbon.currentIndex()) == "MAPA"

    ventana.aplicar_tema("claro")
    assert crear_configuracion().obtener("tema") == "claro"
    assert ventana.registro.obtener("vista.tema_claro").isChecked()
    ventana.close()
