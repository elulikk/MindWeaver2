"""Rutas de la app: dónde está el código y dónde se guardan los datos del usuario."""

from __future__ import annotations

import os
import sys
from pathlib import Path

PAQUETE = Path(__file__).resolve().parents[1]
# src/mindweaver2 -> src -> raíz del proyecto
RAIZ_PROYECTO = PAQUETE.parents[1]


def carpeta_usuario() -> Path:
    """Carpeta de datos del usuario (config, sesión, log). Se puede cambiar con MINDWEAVER2_HOME."""
    personalizada = os.environ.get("MINDWEAVER2_HOME")
    if personalizada:
        base = Path(personalizada)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(Path.home()))) / "MindWeaver2"
    else:
        base = Path.home() / ".config" / "mindweaver2"
    base.mkdir(parents=True, exist_ok=True)
    return base


def es_instalacion_de_codigo(raiz: Path = RAIZ_PROYECTO) -> bool:
    """True si la app corre desde una carpeta con el código fuente (clon o zip del repo)."""
    return (raiz / "pyproject.toml").is_file() and (raiz / "src" / "mindweaver2").is_dir()
