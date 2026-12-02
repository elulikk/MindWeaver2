"""Menús de clic derecho del lienzo: sobre un nodo (o varios), sobre una conexión y sobre el vacío."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from PySide6.QtCore import QPointF
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QColorDialog, QGraphicsItem, QMenu

from mindweaver2.modules.mapa.lienzo import COLORES_NODO_NEUTROS_V1, ConexionMapa, NodoMapa
from mindweaver2.ui.temas import PALETA_NODOS

if TYPE_CHECKING:
    from mindweaver2.modules.mapa.lienzo import VistaMapa

COLOR_NEUTRO = "#475569"  # el «sin color» de MindWeaver 1


def muestra_color(color: str | None, lado: int = 14) -> QIcon:
    """Cuadradito del color (o vacío, con borde, si es None)."""
    imagen = QPixmap(lado, lado)
    imagen.fill(QColor(0, 0, 0, 0))
    pintor = QPainter(imagen)
    pintor.setRenderHint(QPainter.Antialiasing)
    pintor.setPen(QColor(128, 128, 128))
    pintor.setBrush(QColor(color) if color else QColor(0, 0, 0, 0))
    pintor.drawRoundedRect(1, 1, lado - 2, lado - 2, 3, 3)
    if not color:
        pintor.drawLine(3, lado - 3, lado - 3, 3)
    pintor.end()
    return QIcon(imagen)


def color_de(nodo: NodoMapa) -> str | None:
    color = nodo.extra.get("color")
    if isinstance(color, str) and color.lower() not in COLORES_NODO_NEUTROS_V1 and QColor(color).isValid():
        return color
    return None


def _accion(
    menu: QMenu,
    texto: str,
    funcion: Callable[[], object],
    atajo: str | None = None,
    habilitada: bool = True,
    marcada: bool | None = None,
) -> QAction:
    # El atajo va después de un tabulador: QMenu lo muestra alineado a la derecha (es solo informativo).
    accion = menu.addAction(f"{texto}\t{atajo}" if atajo else texto)
    accion.setEnabled(habilitada)
    if marcada is not None:
        accion.setCheckable(True)
        accion.setChecked(marcada)
    accion.triggered.connect(lambda *_: funcion())
    return accion


def crear_menu(vista: VistaMapa, item: QGraphicsItem | None, punto_escena: QPointF) -> QMenu:
    while item is not None and not isinstance(item, (NodoMapa, ConexionMapa)):
        item = item.parentItem()
    if isinstance(item, NodoMapa):
        return menu_nodo(vista, item)
    if isinstance(item, ConexionMapa):
        return menu_conexion(vista, item)
    return menu_lienzo(vista, punto_escena)


def agregar_submenu_color(menu: QMenu, al_elegir: Callable[[str], None], actual: str | None) -> QMenu:
    submenu = menu.addMenu(muestra_color(actual), "Color")
    for nombre, valor in PALETA_NODOS:
        accion = _accion(submenu, nombre, lambda v=valor: al_elegir(v), marcada=bool(actual) and actual.lower() == valor)
        accion.setIcon(muestra_color(valor))
    submenu.addSeparator()
    sin_color = _accion(submenu, "Sin color", lambda: al_elegir(COLOR_NEUTRO), marcada=actual is None)
    sin_color.setIcon(muestra_color(None))

    def otro() -> None:
        elegido = QColorDialog.getColor(QColor(actual or "#3498db"), menu.parentWidget(), "Color del nodo")
        if elegido.isValid():
            al_elegir(elegido.name())

    _accion(submenu, "Otro color…", otro)
    return submenu


def menu_nodo(vista: VistaMapa, nodo: NodoMapa) -> QMenu:
    escena = vista.escena
    if not nodo.isSelected():
        escena._seleccionar_solo(nodo)
    elegidos = [n for n in escena.selectedItems() if isinstance(n, NodoMapa)] or [nodo]
    varios = len(elegidos) > 1
    menu = QMenu(vista)

    if varios:
        titulo = menu.addAction(f"{len(elegidos)} nodos elegidos")
        titulo.setEnabled(False)
    else:
        _accion(menu, "📝  Abrir nodo…", lambda: vista.abrir_nodo(nodo), "Doble clic")
        _accion(menu, "✍️  Editar texto", nodo.etiqueta.empezar_edicion, "F2")
        menu.addSeparator()
        _accion(menu, "🌱  Agregar hijo", lambda: escena.agregar_hijo(nodo), "Tab")
        _accion(menu, "🌳  Agregar padre", lambda: escena.agregar_padre(nodo), "Shift+Tab", habilitada=not nodo.es_raiz)

        def hermano() -> None:
            escena._seleccionar_solo(nodo)
            escena.agregar_hermano()

        _accion(menu, "🌿  Agregar hermano", hermano, "Ctrl+Enter")
        _accion(menu, "🦷  Agregar diente…", lambda: vista.abrir_nodo(nodo, pestania="dientes", nuevo_diente=True))
        _accion(menu, "🔗  Conectar con otro nodo…", lambda: vista.empezar_conexion(nodo))
    menu.addSeparator()

    completos = all(n.completado for n in elegidos)
    _accion(menu, "✓  Completado", lambda: escena.cambiar_dato(elegidos, "isComplete", not completos), marcada=completos)
    fijos = all(n.fijado for n in elegidos)
    _accion(menu, "📌  Fijado (no se mueve)", lambda: escena.cambiar_dato(elegidos, "isPinned", not fijos), marcada=fijos)
    colores = {color_de(n) for n in elegidos}
    agregar_submenu_color(
        menu, lambda valor: escena.cambiar_dato(elegidos, "color", valor), colores.pop() if len(colores) == 1 else None
    )
    dificultades = {n.dificultad for n in elegidos}
    submenu = menu.addMenu("⭐  Dificultad")
    for nivel in range(1, 11):
        _accion(
            submenu,
            f"{'★' * nivel}{'☆' * (10 - nivel)}   {nivel}",
            lambda n=nivel: escena.cambiar_dato(elegidos, "difficulty", n),
            marcada=dificultades == {nivel},
        )
    menu.addSeparator()

    textos = "\n".join(n.texto for n in elegidos)
    _accion(menu, "📋  Copiar texto", lambda: QGuiApplication.clipboard().setText(textos))
    menu.addSeparator()
    se_puede_borrar = any(not n.es_raiz for n in elegidos)
    etiqueta = "🗑️  Eliminar con su rama" if se_puede_borrar else "🗑️  La idea central no se borra"
    _accion(menu, etiqueta, escena.eliminar_seleccionados, "Supr", habilitada=se_puede_borrar)
    return menu


def menu_conexion(vista: VistaMapa, conexion: ConexionMapa) -> QMenu:
    escena = vista.escena
    menu = QMenu(vista)
    titulo = menu.addAction(f"{conexion.origen.texto[:30]}  →  {conexion.destino.texto[:30]}")
    titulo.setEnabled(False)
    menu.addSeparator()
    _accion(menu, "➕  Insertar nodo en el medio", lambda: escena.insertar_nodo_en(conexion))
    if conexion.inalambrica:
        _accion(menu, "🔗  Hacer con cable", lambda: escena.alternar_inalambrica(conexion))
    else:
        _accion(menu, "📶  Hacer inalámbrica (punteada)", lambda: escena.alternar_inalambrica(conexion))
    menu.addSeparator()
    _accion(menu, "✂️  Eliminar conexión", lambda: escena.eliminar_conexion(conexion))
    return menu


def menu_lienzo(vista: VistaMapa, punto: QPointF) -> QMenu:
    escena = vista.escena
    menu = QMenu(vista)
    _accion(menu, "➕  Nuevo nodo acá", lambda: escena.agregar_nodo_suelto(punto))
    _accion(menu, "🌱  Agregar hijo a la idea central", lambda: escena.agregar_hijo(escena.raiz))
    menu.addSeparator()

    def seleccionar_todo() -> None:
        for nodo in escena.nodos():
            nodo.setSelected(True)

    _accion(menu, "☑️  Seleccionar todos los nodos", seleccionar_todo)

    def ordenar() -> None:
        escena.ordenar()
        vista.encuadrar()

    _accion(menu, "🪄  Ordenar mapa", ordenar, "Ctrl+Shift+O")
    _accion(menu, "🎯  Encuadrar todo", vista.encuadrar, "Ctrl+0")
    return menu
