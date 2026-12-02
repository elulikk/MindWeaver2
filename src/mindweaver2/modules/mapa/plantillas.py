"""Plantillas para arrancar un mapa, incluido un mapa gigante para probar el rendimiento."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from mindweaver2.modules.mapa.formato_v1 import v1_a_mapa
from mindweaver2.modules.mapa.lienzo import FORMATO_MAPA

CARPETA_PLANTILLAS = Path(__file__).with_name("plantillas")
NODOS_MAPA_GIGANTE = 3000

Arbol = tuple[str, list["Arbol"]]


def _hojas(*textos: str) -> list[Arbol]:
    return [(t, []) for t in textos]


def arbol_a_datos(arbol: Arbol) -> dict[str, Any]:
    """Convierte (texto, hijos) en datos de mapa. Las posiciones las calcula la escena al cargar."""
    nodos: list[dict[str, Any]] = []
    conexiones: list[list[int]] = []
    pila: list[tuple[Arbol, int | None]] = [(arbol, None)]
    while pila:
        (texto, hijos), padre = pila.pop()
        indice = len(nodos)
        nodos.append({"texto": texto, "x": 0, "y": 0, "raiz": padre is None})
        if padre is not None:
            conexiones.append([padre, indice])
        pila.extend((hijo, indice) for hijo in reversed(hijos))
    return {"formato": FORMATO_MAPA, "nodos": nodos, "conexiones": conexiones, "ordenar": True}


def mapa_gigante(cantidad: int = NODOS_MAPA_GIGANTE) -> dict[str, Any]:
    """Un árbol de ~`cantidad` nodos en 4 niveles, para medir el rendimiento."""
    cantidad = max(10, int(cantidad))
    por_nivel = max(2, math.ceil((cantidad - 1) ** 0.25))
    creados = 1

    def rama(nombre: str, nivel: int) -> list[Arbol]:
        nonlocal creados
        hijos: list[Arbol] = []
        for i in range(1, por_nivel + 1):
            if creados >= cantidad:
                break
            creados += 1
            texto = f"{nombre}.{i}" if nombre else f"Rama {i}"
            hijos.append((texto, []))
        if nivel < 4:
            hijos = [(texto, rama(texto, nivel + 1)) for texto, _ in hijos]
        return hijos

    hijos = rama("", 1)
    # Si sobran nodos (redondeo), se suman como hojas extra en la primera rama.
    extra = 1
    while creados < cantidad and hijos:
        hijos[0][1].append((f"Extra {extra}", []))
        creados += 1
        extra += 1
    return arbol_a_datos((f"Mapa gigante ({creados} nodos)", hijos))


def _plantilla_v1(nombre_archivo: str) -> Callable[[], dict[str, Any]]:
    def cargar() -> dict[str, Any]:
        datos = json.loads((CARPETA_PLANTILLAS / nombre_archivo).read_text(encoding="utf-8"))
        return v1_a_mapa(datos)
    return cargar


@dataclass(frozen=True)
class Plantilla:
    id: str
    nombre: str
    emoji: str
    descripcion: str
    crear: Callable[[], dict[str, Any]]
    pide_cantidad: bool = False


PLANTILLAS = [
    Plantilla("vacio", "Mapa vacío", "🗺️", "Solo la idea central.", lambda: arbol_a_datos(("Idea central", []))),
    Plantilla(
        "ideas", "Lluvia de ideas", "💡", "Una pregunta en el centro y ramas para ir tirando ideas.",
        lambda: arbol_a_datos(("¿Qué queremos resolver?", [
            ("Ideas locas", _hojas("Idea 1", "Idea 2")),
            ("Ideas seguras", _hojas("Idea 1", "Idea 2")),
            ("Preguntas", _hojas("¿Para quién?", "¿Cuándo?")),
            ("Recursos", _hojas("Gente", "Plata", "Tiempo")),
        ])),
    ),
    Plantilla(
        "proyecto", "Proyecto", "🚀", "Objetivo, tareas, recursos, riesgos y plazos.",
        lambda: arbol_a_datos(("Mi proyecto", [
            ("Objetivo", _hojas("¿Qué es terminar?", "¿Cómo lo medimos?")),
            ("Tareas", [("Etapa 1", _hojas("Tarea", "Tarea")), ("Etapa 2", _hojas("Tarea", "Tarea"))]),
            ("Recursos", _hojas("Personas", "Herramientas", "Presupuesto")),
            ("Riesgos", _hojas("Qué puede salir mal", "Plan B")),
            ("Plazos", _hojas("Inicio", "Hitos", "Entrega")),
        ])),
    ),
    Plantilla(
        "foda", "FODA", "🧭", "Fortalezas, oportunidades, debilidades y amenazas.",
        lambda: arbol_a_datos(("Análisis FODA", [
            ("💪 Fortalezas", _hojas("…")), ("🌱 Oportunidades", _hojas("…")),
            ("⚠️ Debilidades", _hojas("…")), ("🌩️ Amenazas", _hojas("…")),
        ])),
    ),
    Plantilla(
        "semana", "Planificar la semana", "📅", "Un nodo por día, con mañana y tarde.",
        lambda: arbol_a_datos(("Semana", [
            (dia, _hojas("Mañana", "Tarde"))
            for dia in ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
        ])),
    ),
    Plantilla(
        "estudio", "Estudiar un tema", "📚", "Conceptos, ejemplos, dudas y repaso.",
        lambda: arbol_a_datos(("Tema", [
            ("Conceptos clave", _hojas("Concepto 1", "Concepto 2", "Concepto 3")),
            ("Ejemplos", _hojas("Ejemplo 1", "Ejemplo 2")),
            ("Dudas", _hojas("Pregunta")),
            ("Repaso", _hojas("Resumen", "Ejercicios")),
        ])),
    ),
    Plantilla(
        "cafe", "Hacer café (del MindWeaver 1)", "☕",
        "La plantilla de ejemplo del 1, con sus dibujos y conexiones inalámbricas.", _plantilla_v1("cafe_v1.json"),
    ),
    Plantilla(
        "gigante", "Mapa gigante (prueba de rendimiento)", "🏔️",
        f"Miles de nodos para probar qué tan fluido anda (por defecto {NODOS_MAPA_GIGANTE}).", mapa_gigante,
        pide_cantidad=True,
    ),
]


def obtener_plantilla(id_plantilla: str) -> Plantilla | None:
    return next((p for p in PLANTILLAS if p.id == id_plantilla), None)
