# CLAUDE.md — MindWeaver 2

## Qué es
Editor de mapas mentales de escritorio. Reescritura desde cero de MindWeaver (v1 web) en Python + Qt,
con la arquitectura y la estética de MAGNETO como referencia.

## Stack
Python 3.11+ · PySide6 · pytest. Sin dependencias de red más allá de la stdlib (urllib).

## Mapa de carpetas
- `src/mindweaver2/core/`: motor sin interfaz (rutas, `logger.py`, `almacen.py` para config y sesión, `versiones.py`, `actualizador.py`).
- `src/mindweaver2/ui/`: ventana (`ventana_principal.py`), ribbon (`ribbon.py`), buscador Ctrl+K, pestañas de mapas, temas QSS, splash, marco sin bordes, diálogos.
- `src/mindweaver2/modules/<modulo>/`: módulos funcionales; hoy `mapa/` (lienzo).
- `tests/`: pytest con `QT_QPA_PLATFORM=offscreen` y una carpeta de datos temporal por test.

## Cómo arrancar
- `INICIAR_MINDWEAVER2.bat` o `.\.venv\Scripts\python -m mindweaver2` (`--sin-splash` para saltear la animación).
- Tests: `.\.venv\Scripts\python -m pytest`.

## Reglas
- Español en código, docs y textos de la interfaz; nombres explícitos.
- **Cada cambio suma su entrada en `CHANGELOG.md`** (en `[Sin publicar]`), en el mismo commit.
- Toda acción nueva se registra en `RegistroAcciones` con un id (`grupo.accion`) y, si va en la ribbon, se agrega a `DISPOSICION_RIBBON`; así aparece sola en el buscador, en favoritos y en F1.
- Colores solo desde los tokens de `ui/temas.py` (nada de colores sueltos en widgets).
- Nunca `except: pass`; registrar con `core.logger`.
- En Windows, `subprocess` lleva `creationflags=CREATE_NO_WINDOW`.
- No usar `QWebEngineView`; para texto enriquecido, `QTextBrowser` con Markdown.
- Trabajo lento (red, git, pip) va en `ui/tareas.py` (`TareaEnSegundoPlano`), nunca en el hilo de la interfaz.
- Versión única en `src/mindweaver2/__init__.py`; publicar = etiqueta `vX.Y.Z` (ver README).
