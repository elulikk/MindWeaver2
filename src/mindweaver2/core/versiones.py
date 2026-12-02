"""Comparación de versiones y lectura del CHANGELOG."""

from __future__ import annotations

import re

from mindweaver2.core.logger import log_error
from mindweaver2.core.rutas import RAIZ_PROYECTO


def parsear_version(texto: str) -> tuple[int, int, int]:
    """'v1.2.3' -> (1, 2, 3). Si no encuentra una versión, devuelve (0, 0, 0)."""
    coincidencia = re.search(r"(\d+)\.(\d+)\.(\d+)", texto or "")
    if not coincidencia:
        return (0, 0, 0)
    mayor, menor, parche = (int(x) for x in coincidencia.groups())
    return (mayor, menor, parche)


def es_mas_nueva(candidata: str, actual: str) -> bool:
    return parsear_version(candidata) > parsear_version(actual)


def extraer_seccion_changelog(texto: str, version: str) -> str:
    """Devuelve el contenido de la sección `## [version]` del changelog (sin el título)."""
    version = ".".join(str(n) for n in parsear_version(version))
    patron = re.compile(
        r"^## \[" + re.escape(version) + r"\][^\n]*\n(.*?)(?=^## \[|^\[[^\]]+\]:|\Z)",
        re.S | re.M,
    )
    coincidencia = patron.search(texto or "")
    return coincidencia.group(1).strip() if coincidencia else ""


def leer_changelog_local() -> str | None:
    ruta = RAIZ_PROYECTO / "CHANGELOG.md"
    try:
        return ruta.read_text(encoding="utf-8")
    except OSError as error:
        log_error(f"No se pudo leer el CHANGELOG local: {error}")
        return None
