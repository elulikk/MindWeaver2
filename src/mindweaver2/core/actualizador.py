"""Buscar y aplicar actualizaciones desde GitHub (elulikk/MindWeaver2).

- Buscar: mira la última release; si no hay releases, la etiqueta (tag) más alta.
  Las notas salen de la release o, si no tiene, de la sección del CHANGELOG de esa versión.
- Aplicar: si la carpeta es un clon de git, hace `git pull --ff-only`; si no, baja el zip
  de esa versión y reemplaza los archivos. Después reinstala dependencias con pip.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from mindweaver2 import __version__
from mindweaver2.core.logger import log_error, log_info
from mindweaver2.core.rutas import RAIZ_PROYECTO, es_instalacion_de_codigo
from mindweaver2.core.versiones import es_mas_nueva, extraer_seccion_changelog, parsear_version

REPO_GITHUB = "elulikk/MindWeaver2"
URL_API = f"https://api.github.com/repos/{REPO_GITHUB}"
URL_RAW = f"https://raw.githubusercontent.com/{REPO_GITHUB}"
AGENTE = "MindWeaver2-actualizador"
SIN_VENTANA = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
CARPETAS_QUE_NO_SE_TOCAN = {".git", ".venv", "venv", "__pycache__"}

Descargador = Callable[[str], bytes]


class ErrorActualizacion(Exception):
    """Algo falló al buscar o aplicar una actualización; el mensaje es para el usuario."""


@dataclass
class InfoActualizacion:
    version: str
    etiqueta: str
    notas: str
    url_zip: str
    hay_nueva: bool


def descargar(url: str, tiempo_limite: float = 15) -> bytes:
    pedido = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(pedido, timeout=tiempo_limite) as respuesta:
        return respuesta.read()


def buscar_actualizacion(version_actual: str = __version__, obtener: Descargador = descargar) -> InfoActualizacion:
    etiqueta = ""
    notas = ""
    try:
        try:
            release = json.loads(obtener(f"{URL_API}/releases/latest"))
            etiqueta = release.get("tag_name", "")
            notas = release.get("body") or ""
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
        if not etiqueta:
            etiquetas = [t.get("name", "") for t in json.loads(obtener(f"{URL_API}/tags?per_page=100"))]
            etiquetas = [t for t in etiquetas if parsear_version(t) != (0, 0, 0)]
            if not etiquetas:
                return InfoActualizacion(version_actual, "", "", "", False)
            etiqueta = max(etiquetas, key=parsear_version)
    except (urllib.error.URLError, OSError, ValueError) as error:
        log_error(f"Fallo al buscar actualizaciones: {error}")
        raise ErrorActualizacion(f"No se pudo consultar GitHub: {error}") from error

    version = ".".join(str(n) for n in parsear_version(etiqueta))
    if not notas:
        try:
            changelog = obtener(f"{URL_RAW}/{etiqueta}/CHANGELOG.md").decode("utf-8")
            notas = extraer_seccion_changelog(changelog, version)
        except (urllib.error.URLError, OSError, UnicodeDecodeError) as error:
            log_error(f"No se pudieron bajar las notas de {etiqueta}: {error}")
    hay_nueva = es_mas_nueva(version, version_actual)
    log_info(f"Actualizaciones: actual {version_actual}, última {version}, hay nueva: {hay_nueva}")
    return InfoActualizacion(version, etiqueta, notas, f"{URL_API}/zipball/{etiqueta}", hay_nueva)


def _ejecutar(comando: list[str], carpeta: Path) -> str:
    log_info(f"Actualizador ejecuta: {' '.join(comando)}")
    try:
        resultado = subprocess.run(
            comando, cwd=carpeta, capture_output=True, text=True, timeout=600, creationflags=SIN_VENTANA
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ErrorActualizacion(f"No se pudo ejecutar {comando[0]}: {error}") from error
    if resultado.returncode != 0:
        detalle = (resultado.stderr or resultado.stdout).strip().splitlines()[-5:]
        raise ErrorActualizacion(f"Falló «{' '.join(comando[:3])}»:\n" + "\n".join(detalle))
    return resultado.stdout


def _reemplazar_con_zip(info: InfoActualizacion, raiz: Path, obtener: Descargador) -> None:
    try:
        contenido = obtener(info.url_zip)
    except (urllib.error.URLError, OSError) as error:
        raise ErrorActualizacion(f"No se pudo bajar la versión {info.version}: {error}") from error
    with tempfile.TemporaryDirectory(prefix="mindweaver2-") as temporal:
        with zipfile.ZipFile(io.BytesIO(contenido)) as archivo_zip:
            archivo_zip.extractall(temporal)
        carpetas = [p for p in Path(temporal).iterdir() if p.is_dir()]
        if len(carpetas) != 1 or not es_instalacion_de_codigo(carpetas[0]):
            raise ErrorActualizacion("El zip descargado no tiene la forma esperada.")
        origen = carpetas[0]
        # El paquete se reemplaza entero para que no queden archivos viejos sueltos.
        shutil.rmtree(raiz / "src" / "mindweaver2", ignore_errors=True)
        for elemento in origen.iterdir():
            if elemento.name in CARPETAS_QUE_NO_SE_TOCAN:
                continue
            destino = raiz / elemento.name
            if elemento.is_dir():
                shutil.copytree(elemento, destino, dirs_exist_ok=True)
            else:
                shutil.copy2(elemento, destino)


def aplicar_actualizacion(info: InfoActualizacion, raiz: Path = RAIZ_PROYECTO, obtener: Descargador = descargar) -> str:
    """Deja el código en la versión nueva. Devuelve con qué método lo hizo."""
    if not es_instalacion_de_codigo(raiz):
        raise ErrorActualizacion("Esta instalación no se puede actualizar sola: falta la carpeta del proyecto.")
    if (raiz / ".git").exists() and shutil.which("git"):
        _ejecutar(["git", "pull", "--ff-only"], raiz)
        metodo = "git pull"
    else:
        _reemplazar_con_zip(info, raiz, obtener)
        metodo = f"zip de {info.etiqueta}"
    _ejecutar(
        [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "-e", str(raiz)], raiz
    )
    log_info(f"Actualización aplicada con {metodo}")
    return metodo


def reiniciar_aplicacion(raiz: Path = RAIZ_PROYECTO) -> None:
    """Abre una instancia nueva de la app; quien llama tiene que cerrar la actual."""
    entorno = dict(os.environ)
    entorno["PYTHONPATH"] = os.pathsep.join(filter(None, [str(raiz / "src"), entorno.get("PYTHONPATH", "")]))
    subprocess.Popen([sys.executable, "-m", "mindweaver2"], cwd=raiz, env=entorno, creationflags=SIN_VENTANA)
