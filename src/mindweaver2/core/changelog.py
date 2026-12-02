"""Lectura estructurada del CHANGELOG (Keep a Changelog) para mostrarlo como tarjetas.

Cada `## [versión] - fecha` es una versión; el párrafo suelto debajo, su resumen; cada `### Título`,
una categoría (Agregado, Cambiado, Corregido…) y cada `- línea`, un cambio. Las líneas que siguen a un
ítem con sangría se pegan a ese ítem.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field

# Categoría de Keep a Changelog -> (clave del distintivo, texto del distintivo). La clave elige el color
# (token `cat_<clave>` de ui/temas.py), igual que en el historial de MindWeaver 1.
CATEGORIAS: dict[str, tuple[str, str]] = {
    "agregado": ("agregado", "Nuevo"),
    "cambiado": ("cambiado", "Cambiado"),
    "corregido": ("corregido", "Corregido"),
    "eliminado": ("eliminado", "Quitado"),
    "quitado": ("eliminado", "Quitado"),
    "obsoleto": ("obsoleto", "Obsoleto"),
    "seguridad": ("seguridad", "Seguridad"),
}
CATEGORIA_OTRA = ("otro", "Cambio")

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

_TITULO_VERSION = re.compile(r"^##\s+\[([^\]]+)\](?:\s*-\s*(\S+))?")
_TITULO_SECCION = re.compile(r"^###\s+(.*)$")
_ITEM = re.compile(r"^[-*]\s+(.*)$")
_REFERENCIA = re.compile(r"^\[[^\]]+\]:\s")


@dataclass
class Cambio:
    categoria: str  # clave: agregado, cambiado, corregido, eliminado, obsoleto, seguridad, otro
    etiqueta: str  # texto del distintivo: Nuevo, Corregido…
    texto: str  # Markdown en línea (negrita, `código`, enlaces)


@dataclass
class Version:
    version: str  # "0.2.0" o "Sin publicar"
    fecha: str = ""  # ISO, "2026-12-01"
    resumen: str = ""
    cambios: list[Cambio] = field(default_factory=list)

    @property
    def publicada(self) -> bool:
        return bool(re.match(r"\d+\.\d+\.\d+", self.version))

    @property
    def fecha_legible(self) -> str:
        return formatear_fecha(self.fecha)


def categoria_de(titulo: str) -> tuple[str, str]:
    """'✨ Agregado' -> ('agregado', 'Nuevo'). Ignora emojis, mayúsculas y tildes sueltas."""
    palabras = re.findall(r"[a-záéíóúñ]+", titulo.lower())
    for palabra in palabras:
        if palabra in CATEGORIAS:
            return CATEGORIAS[palabra]
    return CATEGORIA_OTRA


def formatear_fecha(iso: str) -> str:
    """'2026-12-01' -> '1 de diciembre de 2026'. Si no es una fecha ISO, la devuelve tal cual."""
    coincidencia = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", iso or "")
    if not coincidencia:
        return iso or ""
    anio, mes, dia = (int(x) for x in coincidencia.groups())
    if not 1 <= mes <= 12:
        return iso
    return f"{dia} de {MESES[mes - 1]} de {anio}"


def parsear_changelog(texto: str) -> list[Version]:
    """Convierte el CHANGELOG en una lista de versiones, de la más nueva a la más vieja."""
    versiones: list[Version] = []
    actual: Version | None = None
    categoria = CATEGORIA_OTRA
    for linea in (texto or "").splitlines():
        limpia = linea.strip()
        if _REFERENCIA.match(limpia):
            continue
        titulo_version = _TITULO_VERSION.match(limpia)
        if titulo_version:
            actual = Version(version=titulo_version.group(1).strip(), fecha=(titulo_version.group(2) or "").strip())
            versiones.append(actual)
            categoria = CATEGORIA_OTRA
            continue
        if actual is None:
            continue
        titulo_seccion = _TITULO_SECCION.match(limpia)
        if titulo_seccion:
            categoria = categoria_de(titulo_seccion.group(1))
            continue
        item = _ITEM.match(limpia)
        if item and not linea.startswith((" ", "\t")):
            actual.cambios.append(Cambio(categoria[0], categoria[1], item.group(1).strip()))
            continue
        if not limpia:
            continue
        if actual.cambios and linea.startswith((" ", "\t")):
            actual.cambios[-1].texto += " " + limpia
        elif not actual.cambios:
            actual.resumen = f"{actual.resumen} {limpia}".strip()
    return versiones


def markdown_en_linea_a_html(texto: str) -> str:
    """Negrita, cursiva, `código` y enlaces de una línea de Markdown a HTML simple (para un QLabel)."""
    codigos: list[str] = []

    def guardar_codigo(coincidencia: re.Match) -> str:
        codigos.append(coincidencia.group(1))
        return f"\x00{len(codigos) - 1}\x00"

    resultado = re.sub(r"`([^`]+)`", guardar_codigo, texto)
    resultado = html.escape(resultado, quote=False)
    resultado = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", resultado)
    resultado = re.sub(r"(?<![\w*])_(.+?)_(?![\w*])", r"<i>\1</i>", resultado)
    resultado = re.sub(r"(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)", r"<i>\1</i>", resultado)
    resultado = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', resultado)
    return re.sub(
        r"\x00(\d+)\x00",
        lambda c: f'<code style="font-family: Consolas, monospace;">{html.escape(codigos[int(c.group(1))], quote=False)}</code>',
        resultado,
    )
