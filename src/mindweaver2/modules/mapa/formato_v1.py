"""Archivos de mapa: lectura y escritura compatibles con MindWeaver 1.

MindWeaver 2 guarda en el mismo formato que exporta MindWeaver 1 (un .json con `nodes`,
`connections`, `schemaVersion`…), así un archivo sirve en las dos versiones:

- Al abrir, cada nodo del 1 pasa a ser un nodo del 2 y todo lo que el 2 no usa (descripción,
  puertos, dificultad, «dientes», dibujos…) viaja guardado aparte, sin tocarse.
- Al guardar, se rearma el archivo del 1 con esos datos + los cambios hechos en el 2.
- El 2 necesita una «idea central». Se anota en una clave propia (`mindweaver2`), que el 1 ignora;
  si falta, se elige el primer nodo sin entradas.
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any

from mindweaver2 import __version__
from mindweaver2.modules.mapa.lienzo import FORMATO_MAPA

ESQUEMA_V1 = 7
CLAVE_MW2 = "mindweaver2"
EXTENSION = ".json"
FILTRO_ARCHIVOS = "Mapas de MindWeaver (*.json);;Todos los archivos (*)"

TAMANIO_NODO_V1 = {"width": 180, "height": 80}
NODO_POR_DEFECTO_V1: dict[str, Any] = {
    "description": "",
    "color": "#475569",
    "isComplete": False,
    "inputLogic": "AND",
    "difficulty": 1,
    "isPinned": False,
    "time": 0,
}
MAPA_POR_DEFECTO_V1: dict[str, Any] = {
    "mininodes": [],
    "canvasObjects": [],
    "backgroundColor": "#202c3c",
    "gridColor": "#3b4a60",
    "nodeColor": "#475569",
    "showMininodePreviews": False,
    "checkboxPosition": "left",
    "contextMenuEnabled": True,
    "defaultEditorMode": "split",
    "autosaveEnabled": False,
}


class ErrorArchivoMapa(Exception):
    """El archivo no es un mapa que se pueda abrir."""


def _es_id(valor: Any) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def es_formato_v1(datos: Any) -> bool:
    return isinstance(datos, dict) and isinstance(datos.get("nodes"), list)


def es_formato_mw2(datos: Any) -> bool:
    return isinstance(datos, dict) and isinstance(datos.get("nodos"), list) and "formato" in datos


def _numero(valor: Any) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def _elegir_raiz(nodos: list[dict[str, Any]], conexiones: list[tuple[int, int, dict]], preferida: Any) -> int:
    for i, nodo in enumerate(nodos):
        if _es_id(preferida) and nodo["id"] == preferida:
            return i
    con_entrada = {destino for _origen, destino, _p in conexiones}
    candidatos = [i for i in range(len(nodos)) if i not in con_entrada] or list(range(len(nodos)))
    return min(candidatos, key=lambda i: (_numero(nodos[i].get("orderIndex", nodos[i]["id"])), nodos[i]["id"]))


def _medidas(tamanio: Any) -> tuple[int, int] | None:
    """(ancho, alto) de un `size` del 1, o None si no sirve."""
    if not isinstance(tamanio, dict):
        return None
    try:
        return round(float(tamanio["width"])), round(float(tamanio["height"]))
    except (KeyError, TypeError, ValueError):
        return None


def _es_tamanio_manual(nodo: dict[str, Any], propio: dict[str, Any]) -> bool:
    """¿El `size` de este nodo lo eligió el usuario?

    El 1 guarda siempre un tamaño; el de fábrica (180×80) cuenta como automático. Cuando el 2 guarda
    un nodo automático con otro tamaño, lo anota en `mindweaver2.tamanioAuto` (y si el usuario eligió
    justo 180×80, en `mindweaver2.tamanioManual`), así al reabrir se respeta lo que era.
    """
    medidas = _medidas(nodo.get("size"))
    if medidas is None:
        return False
    clave = str(nodo["id"])
    manuales = propio.get("tamanioManual") if isinstance(propio.get("tamanioManual"), list) else []
    if nodo["id"] in manuales:
        return True
    if medidas == (TAMANIO_NODO_V1["width"], TAMANIO_NODO_V1["height"]):
        return False
    automaticos = propio.get("tamanioAuto") if isinstance(propio.get("tamanioAuto"), dict) else {}
    anotado = automaticos.get(clave)
    # Si el 1 lo cambió después de que el 2 lo guardó como automático, gana el tamaño nuevo.
    return not (isinstance(anotado, list) and _medidas({"width": anotado[0], "height": anotado[-1]}) == medidas)


def v1_a_mapa(datos: dict[str, Any]) -> dict[str, Any]:
    """Convierte un archivo de MindWeaver 1 al formato interno del 2."""
    nodos_v1: list[dict[str, Any]] = []
    indices: dict[int, int] = {}
    for nodo in datos.get("nodes") or []:
        if isinstance(nodo, dict) and _es_id(nodo.get("id")) and nodo["id"] not in indices:
            indices[nodo["id"]] = len(nodos_v1)
            nodos_v1.append(nodo)

    conexiones: list[tuple[int, int, dict]] = []
    for conexion in datos.get("connections") or []:
        if not isinstance(conexion, dict):
            continue
        origen, destino = indices.get(conexion.get("fromNode")), indices.get(conexion.get("toNode"))
        if origen is None or destino is None or origen == destino:
            continue
        puertos = {clave: conexion[clave] for clave in ("fromPortId", "toPortId", "isWireless") if clave in conexion}
        conexiones.append((origen, destino, puertos))

    nodos: list[dict[str, Any]] = []
    if nodos_v1:
        propio = datos.get(CLAVE_MW2) if isinstance(datos.get(CLAVE_MW2), dict) else {}
        raiz = _elegir_raiz(nodos_v1, conexiones, propio.get("raiz"))
        for i, nodo in enumerate(nodos_v1):
            posicion = nodo.get("pos") if isinstance(nodo.get("pos"), dict) else {}
            nodos.append({
                "texto": str(nodo.get("title") or "Nodo sin título"),
                "x": _numero(posicion.get("x")),
                "y": _numero(posicion.get("y")),
                "raiz": i == raiz,
                "tamanio_manual": _es_tamanio_manual(nodo, propio),
                "extra": {k: v for k, v in nodo.items() if k not in ("pos", "title")},
            })
    else:
        nodos.append({"texto": str(datos.get("canvasTitle") or "Idea central"), "x": -70, "y": -22, "raiz": True})

    extra_mapa = {k: v for k, v in datos.items() if k not in ("nodes", "connections", CLAVE_MW2)}
    return {
        "formato": FORMATO_MAPA,
        "nodos": nodos,
        "conexiones": [[o, d, p] if p else [o, d] for o, d, p in conexiones],
        "extra_mapa": extra_mapa,
    }


def _agregar_puerto(puertos: list[dict[str, Any]], id_puerto: str) -> None:
    if not any(isinstance(p, dict) and p.get("id") == id_puerto for p in puertos):
        puertos.append({"id": id_puerto, "name": ""})


def mapa_a_v1(datos: dict[str, Any], titulo: str) -> dict[str, Any]:
    """Arma un archivo de MindWeaver 1 a partir del formato interno del 2."""
    nodos = datos.get("nodos") or []
    extras = [n.get("extra") if isinstance(n.get("extra"), dict) else {} for n in nodos]

    # Ids: se respetan los del 1 (los «dientes» apuntan a ellos) y los nodos nuevos toman los siguientes.
    ids: list[int] = []
    usados: set[int] = set()
    for extra in extras:
        candidato = extra.get("id")
        if _es_id(candidato) and candidato not in usados:
            ids.append(candidato)
            usados.add(candidato)
        else:
            ids.append(-1)
    siguiente = max(usados, default=0) + 1
    for i, valor in enumerate(ids):
        if valor == -1:
            ids[i] = siguiente
            usados.add(siguiente)
            siguiente += 1

    entradas = [[dict(p) for p in extra.get("inputs") or [] if isinstance(p, dict)] for extra in extras]
    salidas = [[dict(p) for p in extra.get("outputs") or [] if isinstance(p, dict)] for extra in extras]
    conexiones_v1 = []
    for fila in datos.get("conexiones") or []:
        origen, destino = int(fila[0]), int(fila[1])
        if not (0 <= origen < len(nodos) and 0 <= destino < len(nodos)):
            continue
        puertos = fila[2] if len(fila) > 2 and isinstance(fila[2], dict) else {}
        id_salida = puertos.get("fromPortId") or f"{ids[origen]}-out-mw2-{ids[destino]}"
        id_entrada = puertos.get("toPortId") or f"{ids[destino]}-in-mw2-{ids[origen]}"
        _agregar_puerto(salidas[origen], id_salida)
        _agregar_puerto(entradas[destino], id_entrada)
        conexion = {"fromNode": ids[origen], "fromPortId": id_salida, "toNode": ids[destino], "toPortId": id_entrada}
        if "isWireless" in puertos:
            conexion["isWireless"] = bool(puertos["isWireless"])
        conexiones_v1.append(conexion)

    nodos_v1 = []
    raiz_id = None
    tamanio_auto: dict[str, list[int]] = {}
    tamanio_manual: list[int] = []
    por_defecto = (TAMANIO_NODO_V1["width"], TAMANIO_NODO_V1["height"])
    for i, (nodo, extra) in enumerate(zip(nodos, extras)):
        tamanio = extra.get("size") if isinstance(extra.get("size"), dict) else {
            "width": max(TAMANIO_NODO_V1["width"], int(nodo.get("ancho", 0))),
            "height": max(TAMANIO_NODO_V1["height"], int(nodo.get("alto", 0))),
        }
        medidas = _medidas(tamanio)
        if nodo.get("tamanio_manual") and medidas == por_defecto:
            tamanio_manual.append(ids[i])
        elif not nodo.get("tamanio_manual") and medidas is not None and medidas != por_defecto:
            tamanio_auto[str(ids[i])] = list(medidas)
        nodos_v1.append({
            **NODO_POR_DEFECTO_V1,
            **extra,
            "id": ids[i],
            "pos": {"x": _numero(nodo.get("x")), "y": _numero(nodo.get("y"))},
            "title": str(nodo.get("texto", "")),
            "size": tamanio,
            "inputs": entradas[i],
            "outputs": salidas[i],
            "orderIndex": extra.get("orderIndex", i + 1),
        })
        if nodo.get("raiz") and raiz_id is None:
            raiz_id = ids[i]

    propio: dict[str, Any] = {"raiz": raiz_id, "version": __version__}
    if tamanio_auto:
        propio["tamanioAuto"] = tamanio_auto
    if tamanio_manual:
        propio["tamanioManual"] = tamanio_manual

    extra_mapa = datos.get("extra_mapa") if isinstance(datos.get("extra_mapa"), dict) else {}
    archivo = {**MAPA_POR_DEFECTO_V1, **extra_mapa}
    archivo["mininodes"] = [
        m for m in archivo.get("mininodes") or [] if isinstance(m, dict) and m.get("parentId") in usados
    ]
    archivo.update({
        "uuid": extra_mapa.get("uuid") or str(uuid.uuid4()),
        "nodes": nodos_v1,
        "connections": conexiones_v1,
        "canvasTitle": titulo,
        "schemaVersion": max(ESQUEMA_V1, int(_numero(extra_mapa.get("schemaVersion")))),
        CLAVE_MW2: propio,
    })
    return archivo


def leer_archivo(ruta: str | Path) -> tuple[str, dict[str, Any]]:
    """Lee un mapa (del 1 o del 2). Devuelve (título, datos internos)."""
    ruta = Path(ruta)
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ErrorArchivoMapa(f"No se pudo leer «{ruta.name}»: {error}") from error
    if es_formato_v1(datos):
        return ruta.stem, v1_a_mapa(datos)
    if es_formato_mw2(datos):
        return ruta.stem, datos
    raise ErrorArchivoMapa(f"«{ruta.name}» no parece un mapa de MindWeaver.")


def escribir_archivo(ruta: str | Path, datos: dict[str, Any], titulo: str) -> None:
    """Guarda el mapa en formato de MindWeaver 1 (sirve en las dos versiones). Escritura atómica."""
    ruta = Path(ruta)
    contenido = json.dumps(mapa_a_v1(datos, titulo), ensure_ascii=False, indent=2)
    temporal = ruta.with_name(ruta.name + ".tmp")
    try:
        temporal.write_text(contenido, encoding="utf-8")
        os.replace(temporal, ruta)
    except OSError as error:
        raise ErrorArchivoMapa(f"No se pudo guardar «{ruta.name}»: {error}") from error
