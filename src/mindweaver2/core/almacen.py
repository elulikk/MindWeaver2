"""Archivos JSON de la app (configuración y sesión), con guardado atómico y valores por defecto."""

from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any

from mindweaver2.core.logger import log_error
from mindweaver2.core.rutas import carpeta_usuario


class AlmacenJson:
    """Diccionario persistente en disco. Si el archivo está roto, arranca con los valores por defecto."""

    def __init__(self, nombre_archivo: str, por_defecto: dict[str, Any], ruta: Path | None = None) -> None:
        self.ruta = ruta or carpeta_usuario() / nombre_archivo
        self._por_defecto = por_defecto
        self._datos: dict[str, Any] = copy.deepcopy(por_defecto)
        self._cargar()

    def _cargar(self) -> None:
        if not self.ruta.exists():
            return
        try:
            datos = json.loads(self.ruta.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            log_error(f"No se pudo leer {self.ruta.name}, uso valores por defecto: {error}")
            return
        if isinstance(datos, dict):
            self._datos.update(datos)

    def obtener(self, clave: str) -> Any:
        if clave in self._datos:
            return copy.deepcopy(self._datos[clave])
        return copy.deepcopy(self._por_defecto.get(clave))

    def guardar_valor(self, clave: str, valor: Any) -> None:
        self._datos[clave] = valor
        self.guardar()

    def reemplazar(self, datos: dict[str, Any]) -> None:
        self._datos = copy.deepcopy(self._por_defecto)
        self._datos.update(datos)
        self.guardar()

    def guardar(self) -> None:
        temporal = self.ruta.with_suffix(self.ruta.suffix + ".tmp")
        try:
            temporal.write_text(json.dumps(self._datos, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporal, self.ruta)
        except OSError as error:
            log_error(f"No se pudo guardar {self.ruta.name}: {error}")


CONFIG_POR_DEFECTO: dict[str, Any] = {
    "tema": "oscuro",
    "favoritos": ["mapa.nuevo", "nodo.hijo", "vista.centrar", "ayuda.actualizaciones"],
    "pestania_ribbon": "MAPA",
    "geometria_ventana": "",
}


def crear_configuracion(ruta: Path | None = None) -> AlmacenJson:
    return AlmacenJson("config.json", CONFIG_POR_DEFECTO, ruta)


def crear_sesion(ruta: Path | None = None) -> AlmacenJson:
    return AlmacenJson("sesion.json", {"pestanias": [], "activa": 0}, ruta)
