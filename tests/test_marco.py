from mindweaver2.core.almacen import crear_configuracion, crear_sesion
from mindweaver2.ui.marco import ALTO_LINEA_PESTANIA
from mindweaver2.ui.ventana_principal import VentanaPrincipal


def _centro_vertical(ventana, widget) -> float:
    return widget.mapTo(ventana, widget.rect().topLeft()).y() + widget.height() / 2


def test_barra_de_titulo_alineada_con_las_pestanias(app):
    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    ventana.resize(1100, 500)
    for tema in ("oscuro", "claro"):
        ventana.aplicar_tema(tema)
        ventana.show()
        app.processEvents()
        barra = ventana.ribbon.tabBar()
        pestania = barra.tabRect(0)
        arriba_texto = barra.mapTo(ventana, pestania.topLeft()).y() + ALTO_LINEA_PESTANIA
        centro_texto = arriba_texto + (pestania.height() - ALTO_LINEA_PESTANIA) / 2
        marco = ventana.marco
        for widget in (*marco._etiquetas_titulo, ventana.buscador, marco.btn_min, marco.btn_max, marco.btn_cerrar):
            assert abs(_centro_vertical(ventana, widget) - centro_texto) <= 1, widget.objectName()
    ventana.close()


def test_borde_qss_solo_sin_esquinas_nativas_ni_maximizada(app):
    ventana = VentanaPrincipal(crear_configuracion(), crear_sesion())
    raiz = ventana.centralWidget()
    assert raiz.property("borde") == "qss"
    ventana.marco.esquinas_nativas = True
    ventana.marco.actualizar_estado()
    assert raiz.property("borde") == "ninguno"
    ventana.close()
