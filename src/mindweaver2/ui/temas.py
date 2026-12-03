"""Temas claro y oscuro. Todo el estilo sale de una plantilla QSS y unos pocos colores (tokens)."""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from mindweaver2.core.logger import log_info

# Acentos por categoría de pestaña de la ribbon (idea de Magneto: cada pestaña con su color).
ACENTOS = {
    "cyan": "#00bcd4",
    "verde": "#2ecc71",
    "naranja": "#f39c12",
    "violeta": "#9b59b6",
    "rosa": "#e84393",
    "azul": "#3498db",
}

TEMAS: dict[str, dict[str, str]] = {
    "oscuro": {
        "nombre": "Oscuro",
        "fondo": "#0b0d11",
        "panel": "#1e222b",
        "panel_alto": "#262b36",
        "ribbon": "#222834",
        "borde": "#363e4e",
        "texto": "#e8ecf4",
        "texto_suave": "#8892a0",
        "hover": "rgba(255, 255, 255, 0.08)",
        "presionado": "rgba(255, 255, 255, 0.15)",
        "acento": "#00bcd4",
        "lienzo": "#101318",
        "grilla": "#272d3a",
        "nodo": "#1f2836",
        "nodo_texto": "#e8ecf4",
        "conexion": "#3a7f8c",
        "raiz_texto": "#0b1216",
        "icono_titulo": "#dcdcdc",
        "barra_pestanias": "#171b23",
        "estado": "#0b0d11",
        "exito": "#2ecc71",
        "estrella": "#f5b301",
        # Historial de cambios: versión más nueva y distintivos por categoría (como en MindWeaver 1).
        "version_ultima": "#facc15",
        "insignia_texto": "#ffffff",
        "cat_agregado": "#16a34a",
        "cat_cambiado": "#2563eb",
        "cat_corregido": "#dc2626",
        "cat_eliminado": "#71717a",
        "cat_obsoleto": "#ca8a04",
        "cat_seguridad": "#9333ea",
        "cat_otro": "#52525b",
        "diente": "#0ea5e9",
        "peligro": "#ef4444",
        "boton_nodo_texto": "#ffffff",
    },
    "claro": {
        "nombre": "Claro",
        "fondo": "#d5dce6",
        "panel": "#ffffff",
        "panel_alto": "#f4f6f9",
        "ribbon": "#ffffff",
        "borde": "#c2cad6",
        "texto": "#1f2733",
        "texto_suave": "#5f6b7a",
        "hover": "rgba(0, 0, 0, 0.06)",
        "presionado": "rgba(0, 0, 0, 0.12)",
        "acento": "#0097a7",
        "lienzo": "#f4f7fa",
        "grilla": "#d3dbe5",
        "nodo": "#ffffff",
        "nodo_texto": "#1f2733",
        "conexion": "#7fbcc6",
        "raiz_texto": "#ffffff",
        "icono_titulo": "#333333",
        "barra_pestanias": "#e4e9ef",
        "estado": "#d5dce6",
        "exito": "#1e9e55",
        "estrella": "#d99a00",
        "version_ultima": "#b7791f",
        "insignia_texto": "#ffffff",
        "cat_agregado": "#15803d",
        "cat_cambiado": "#1d4ed8",
        "cat_corregido": "#b91c1c",
        "cat_eliminado": "#71717a",
        "cat_obsoleto": "#a16207",
        "cat_seguridad": "#7e22ce",
        "cat_otro": "#52525b",
        "diente": "#0284c7",
        "peligro": "#dc2626",
        "boton_nodo_texto": "#ffffff",
    },
}
TEMA_POR_DEFECTO = "oscuro"

# Colores que se le pueden dar a un nodo (son datos del mapa, no del tema: viajan en el archivo).
PALETA_NODOS: list[tuple[str, str]] = [
    ("Rojo", "#e74c3c"),
    ("Naranja", "#f39c12"),
    ("Amarillo", "#f1c40f"),
    ("Verde", "#2ecc71"),
    ("Turquesa", "#1abc9c"),
    ("Celeste", "#3498db"),
    ("Azul", "#3f51b5"),
    ("Violeta", "#9b59b6"),
    ("Rosa", "#e84393"),
    ("Marrón", "#a0522d"),
    ("Gris", "#95a5a6"),
]

PLANTILLA_QSS = """
QWidget { color: %(texto)s; font-family: "Segoe UI", "Inter", sans-serif; font-size: 9pt; }
QMainWindow, QWidget#raizVentana { background: %(fondo)s; }
QWidget#raizVentana[borde="qss"] { border: 1px solid %(borde)s; }

/* --- Ribbon --- */
QTabWidget#ribbon { background: %(fondo)s; }
QTabWidget#ribbon::pane { background: %(ribbon)s; border: none; border-top: 1px solid %(borde)s; }
QWidget#ribbonPagina { background: %(ribbon)s; }
QTabWidget#ribbon > QTabBar::tab {
    height: 30px; padding: 0px 16px; font-size: 8pt; font-weight: bold; color: %(texto_suave)s;
    background: transparent; border: 1px solid transparent; border-top: 3px solid transparent;
    border-bottom: none; margin-right: 3px; border-top-left-radius: 4px; border-top-right-radius: 4px;
}
QTabWidget#ribbon > QTabBar::tab:hover:!selected { color: %(texto)s; background: %(hover)s; }
QTabWidget#ribbon > QTabBar::tab:selected { color: %(texto)s; }
%(acentos_pestanias)s
QWidget[variant="ribbon-group"] { border-right: 1px solid %(borde)s; background: transparent; }
QLabel#ribbonGroupLabel { color: %(texto_suave)s; font-size: 7pt; font-weight: bold; }
QLabel#ribbonAviso { color: %(texto_suave)s; font-style: italic; padding-left: 12px; }
QToolButton[variant="ribbon"] {
    border: 1px solid transparent; border-radius: 4px; padding: 2px 4px; font-size: 8pt; background: transparent;
}
QToolButton[variant="ribbon"]:hover { background: %(hover)s; border: 1px solid %(borde)s; }
QToolButton[variant="ribbon"]:pressed { background: %(presionado)s; }
QToolButton[variant="ribbon"]:checked { background: %(acento_suave)s; border: 1px solid %(acento)s; }
QFrame#divisorRibbon { background: %(divisor)s; border: none; }

/* --- Barra de título integrada (ventana sin marco) --- */
QWidget#esquinaLogo, QWidget#esquinaTitulo { background: transparent; }
QLabel#tituloApp { font-weight: bold; font-size: 9pt; color: %(texto)s; }
QLabel#tituloAppVersion { color: %(texto_suave)s; font-size: 8pt; }
QPushButton#btnTituloMin, QPushButton#btnTituloMax, QPushButton#btnTituloCerrar {
    background: transparent; border: none; border-radius: 4px; padding: 0px;
}
QPushButton#btnTituloMin:hover, QPushButton#btnTituloMax:hover { background: %(hover)s; }
QPushButton#btnTituloCerrar:hover { background: #e81123; }

/* --- Buscador (Ctrl+K) --- */
QLineEdit#buscadorAcciones {
    background: %(panel)s; border: 1px solid %(borde)s; border-radius: 12px; padding: 2px 10px;
    min-height: 20px; color: %(texto)s;
}
QLineEdit#buscadorAcciones:focus { border: 1px solid %(acento)s; }
QListView#buscadorPopup {
    background: %(panel)s; border: 1px solid %(borde)s; padding: 4px; outline: none;
}
QListView#buscadorPopup::item { padding: 5px 8px; border-radius: 4px; }
QListView#buscadorPopup::item:selected { background: %(acento_suave)s; color: %(texto)s; }

/* --- Pestañas de mapas --- */
QTabWidget#areaTrabajo::pane { border: none; }
QTabWidget#areaTrabajo > QTabBar { background: %(barra_pestanias)s; border-bottom: 1px solid %(borde)s; }
QTabWidget#areaTrabajo > QTabBar::tab {
    background: transparent; color: %(texto_suave)s; padding: 5px 10px 5px 14px; min-width: 90px; max-width: 220px;
    border: none; border-right: 1px solid %(borde)s; border-bottom: 2px solid transparent;
}
QTabWidget#areaTrabajo > QTabBar::tab:hover:!selected { background: %(hover)s; color: %(texto)s; }
QTabWidget#areaTrabajo > QTabBar::tab:selected {
    background: %(lienzo)s; color: %(texto)s; border-bottom: 2px solid %(acento)s; font-weight: bold;
}

QToolButton#btnCerrarPestania { border: none; border-radius: 3px; padding: 2px; background: transparent; }
QToolButton#btnCerrarPestania:hover { background: %(hover)s; }

/* --- Barra de estado, diálogos y controles --- */
QStatusBar { background: %(estado)s; color: %(texto_suave)s; border-top: 1px solid %(borde)s; }
QStatusBar QLabel { color: %(texto_suave)s; background: transparent; padding: 0 8px; }
QDialog, QMessageBox, QInputDialog, QProgressDialog { background: %(panel)s; }
QPushButton {
    background: %(panel_alto)s; border: 1px solid %(borde)s; border-radius: 4px; padding: 5px 14px;
}
QPushButton:hover { border: 1px solid %(acento)s; }
QPushButton[variant="primary"] { background: %(acento)s; color: #ffffff; border: none; font-weight: bold; }
QPushButton[variant="primary"]:hover { background: %(acento_fuerte)s; }
QLineEdit { background: %(fondo)s; border: 1px solid %(borde)s; border-radius: 4px; padding: 4px 6px; }
QTextBrowser { background: %(fondo)s; border: 1px solid %(borde)s; border-radius: 6px; padding: 8px; }
QLabel#tituloDialogo { font-size: 13pt; font-weight: bold; }
QListWidget#listaPlantillas { background: %(fondo)s; border: 1px solid %(borde)s; border-radius: 6px; padding: 4px; outline: none; }
QListWidget#listaPlantillas::item { padding: 8px 6px; border-radius: 4px; }
QListWidget#listaPlantillas::item:hover { background: %(hover)s; }
QListWidget#listaPlantillas::item:selected { background: %(acento_suave)s; color: %(texto)s; }
QMenu { background: %(panel)s; border: 1px solid %(borde)s; padding: 4px; }
QMenu::item { padding: 5px 22px 5px 14px; border-radius: 3px; }
QMenu::item:selected { background: %(acento_suave)s; }
QMenu::item:disabled { color: %(texto_suave)s; }
QMenu::separator { height: 1px; background: %(borde)s; margin: 4px 6px; }
QPlainTextEdit, QSpinBox, QComboBox {
    background: %(fondo)s; border: 1px solid %(borde)s; border-radius: 4px; padding: 3px 6px;
    selection-background-color: %(acento_suave)s; selection-color: %(texto)s;
}
QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus, QLineEdit:focus { border: 1px solid %(acento)s; }
QComboBox QAbstractItemView { background: %(panel)s; border: 1px solid %(borde)s; selection-background-color: %(acento_suave)s; }
QCheckBox { spacing: 6px; }
QCheckBox::indicator { width: 14px; height: 14px; border: 1px solid %(borde)s; border-radius: 3px; background: %(fondo)s; }
QCheckBox::indicator:hover { border: 1px solid %(acento)s; }
QCheckBox::indicator:checked { background: %(acento)s; border: 1px solid %(acento)s; }
QSplitter::handle { background: %(borde)s; }

/* --- Editor de nodo --- */
QLineEdit#tituloNodo { font-size: 13pt; font-weight: bold; padding: 5px 8px; }
QTabWidget#pestaniasNodo::pane { border: 1px solid %(borde)s; border-radius: 4px; top: -1px; background: %(panel)s; }
QTabWidget#pestaniasNodo > QTabBar::tab {
    background: transparent; color: %(texto_suave)s; padding: 6px 14px; border: 1px solid transparent;
    border-bottom: 2px solid transparent; margin-right: 2px;
}
QTabWidget#pestaniasNodo > QTabBar::tab:hover:!selected { color: %(texto)s; background: %(hover)s; }
QTabWidget#pestaniasNodo > QTabBar::tab:selected { color: %(texto)s; border-bottom: 2px solid %(acento)s; font-weight: bold; }
QToolButton[variant="formato"] {
    border: 1px solid transparent; border-radius: 4px; padding: 3px 6px; background: transparent; min-width: 18px;
}
QToolButton[variant="formato"]:hover { background: %(hover)s; border: 1px solid %(borde)s; }
QToolButton[variant="formato"]:checked { background: %(acento_suave)s; border: 1px solid %(acento)s; }
QToolButton[variant="estrella"] { border: none; background: transparent; font-size: 13pt; padding: 0px; color: %(borde)s; }
QToolButton[variant="estrella"]:hover { color: %(texto_suave)s; }
QToolButton[variant="estrella"][activa="true"] { color: %(estrella)s; }
QToolButton[variant="navegar"] {
    border: 1px solid %(borde)s; border-radius: 4px; padding: 4px 8px; background: %(panel_alto)s;
}
QToolButton[variant="navegar"]:hover { border: 1px solid %(acento)s; }
QToolButton[variant="navegar"]:disabled { color: %(texto_suave)s; border: 1px solid %(panel_alto)s; }
QToolButton#botonColorNodo { border: 1px solid %(borde)s; border-radius: 4px; padding: 3px 8px; background: %(panel_alto)s; }
QToolButton#botonColorNodo:hover { border: 1px solid %(acento)s; }
QLabel#ayudaSuave { color: %(texto_suave)s; font-size: 8pt; }
QListWidget#listaDientes { background: %(fondo)s; border: 1px solid %(borde)s; border-radius: 4px; padding: 3px; outline: none; }
QListWidget#listaDientes::item { padding: 5px 6px; border-radius: 3px; }
QListWidget#listaDientes::item:selected { background: %(acento_suave)s; color: %(texto)s; }
/* --- Historial de cambios (Ver novedades / actualización), al estilo de MindWeaver 1 --- */
QTabWidget#pestaniasInfo::pane { border: 1px solid %(borde)s; border-radius: 4px; top: -1px; background: %(fondo)s; }
QTabWidget#pestaniasInfo > QTabBar::tab {
    background: transparent; color: %(texto_suave)s; padding: 6px 16px; border: 1px solid transparent;
    border-bottom: 2px solid transparent; margin-right: 2px;
}
QTabWidget#pestaniasInfo > QTabBar::tab:hover:!selected { color: %(texto)s; background: %(hover)s; }
QTabWidget#pestaniasInfo > QTabBar::tab:selected { color: %(texto)s; border-bottom: 2px solid %(acento)s; font-weight: bold; }
QScrollArea#scrollChangelog { background: %(fondo)s; border: none; }
QFrame#marcoChangelog { background: %(fondo)s; border: 1px solid %(borde)s; border-radius: 6px; }
QScrollArea#scrollChangelog QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; border: none; }
QScrollArea#scrollChangelog QScrollBar::handle:vertical { background: %(borde)s; border-radius: 3px; min-height: 30px; }
QScrollArea#scrollChangelog QScrollBar::handle:vertical:hover { background: %(texto_suave)s; }
QScrollArea#scrollChangelog QScrollBar::add-line:vertical, QScrollArea#scrollChangelog QScrollBar::sub-line:vertical { height: 0px; }
QScrollArea#scrollChangelog QScrollBar::add-page:vertical, QScrollArea#scrollChangelog QScrollBar::sub-page:vertical { background: none; }
QWidget#contenidoChangelog { background: %(fondo)s; }
QFrame#tarjetaVersion {
    background: %(panel)s; border: 1px solid %(borde)s; border-left: 4px solid %(acento)s; border-radius: 8px;
}
QFrame#tarjetaVersion[ultima="true"] { border-left: 4px solid %(version_ultima)s; }
QLabel#tituloVersion { font-size: 15pt; font-weight: bold; color: %(acento)s; }
QLabel#tituloVersion[ultima="true"] { font-weight: 900; color: %(version_ultima)s; }
QLabel#fechaVersion { color: %(texto_suave)s; font-size: 9pt; }
QLabel#marcaVersion {
    color: %(version_ultima)s; border: 1px solid %(version_ultima)s; border-radius: 9px; padding: 1px 9px;
    font-size: 7.5pt; font-weight: bold;
}
QLabel#resumenVersion { color: %(texto_suave)s; font-style: italic; }
QLabel#textoCambio { color: %(texto)s; font-size: 9.5pt; }
QLabel#subtituloInfo { font-size: 12pt; font-weight: bold; color: %(acento)s; }
QLabel#paginaChangelog { color: %(texto_suave)s; }
QLabel#insigniaCambio {
    color: %(insignia_texto)s; background: %(cat_otro)s; border-radius: 9px; padding: 2px 6px;
    font-size: 7.5pt; font-weight: bold;
}
QLabel#insigniaCambio[categoria="agregado"] { background: %(cat_agregado)s; }
QLabel#insigniaCambio[categoria="cambiado"] { background: %(cat_cambiado)s; }
QLabel#insigniaCambio[categoria="corregido"] { background: %(cat_corregido)s; }
QLabel#insigniaCambio[categoria="eliminado"] { background: %(cat_eliminado)s; }
QLabel#insigniaCambio[categoria="obsoleto"] { background: %(cat_obsoleto)s; }
QLabel#insigniaCambio[categoria="seguridad"] { background: %(cat_seguridad)s; }
QToolTip { background: %(panel)s; color: %(texto)s; border: 1px solid %(borde)s; padding: 4px; }
QGraphicsView { border: none; }
QProgressBar { border: 1px solid %(borde)s; border-radius: 4px; background: %(fondo)s; text-align: center; }
QProgressBar::chunk { background: %(acento)s; }
"""


def mezclar(color_a: str, color_b: str, proporcion: float) -> str:
    """Mezcla dos colores: proporción 0 = color_a, 1 = color_b."""
    a, b = QColor(color_a), QColor(color_b)
    canal = lambda x, y: round(x + (y - x) * proporcion)  # noqa: E731
    return QColor(canal(a.red(), b.red()), canal(a.green(), b.green()), canal(a.blue(), b.blue())).name()


def obtener_tema(nombre: str | None) -> dict[str, str]:
    clave = nombre if nombre in TEMAS else TEMA_POR_DEFECTO
    return {**TEMAS[clave], "id": clave}


def construir_qss(nombre: str | None) -> str:
    tema = obtener_tema(nombre)
    reglas = []
    for clave, color in ACENTOS.items():
        reglas.append(
            f'QTabWidget#ribbon[tab_accent="{clave}"] > QTabBar::tab:selected {{'
            f" background: {mezclar(tema['ribbon'], color, 0.14)};"
            f" border: 1px solid {mezclar(tema['ribbon'], color, 0.45)}; border-bottom: none;"
            f" border-top: 3px solid {color}; }}"
        )
    valores = {
        **tema,
        "acentos_pestanias": "\n".join(reglas),
        "acento_suave": mezclar(tema["panel"], tema["acento"], 0.22),
        "divisor": mezclar(tema["ribbon"], tema["acento"], 0.55),
        "acento_fuerte": QColor(tema["acento"]).darker(115).name(),
    }
    return PLANTILLA_QSS % valores


def aplicar_tema(app: QApplication, nombre: str | None) -> dict[str, str]:
    tema = obtener_tema(nombre)
    app.setStyle("Fusion")
    app.setStyleSheet(construir_qss(tema["id"]))
    # Los enlaces de QLabel / QTextBrowser toman el color de la paleta, no del QSS: que sigan al acento.
    paleta = app.palette()
    for rol in (QPalette.Link, QPalette.LinkVisited):
        paleta.setColor(rol, QColor(tema["acento"]))
    app.setPalette(paleta)
    log_info(f"Tema aplicado: {tema['nombre']}")
    return tema
