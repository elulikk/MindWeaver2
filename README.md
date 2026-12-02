# MindWeaver 2

Editor de mapas mentales de **escritorio**, hecho desde cero en **Python + Qt (PySide6)**.
Es la nueva versión de [MindWeaver](https://github.com/elulikk/MindWeaver) (la v1 era web, React + Vite).
Toma la arquitectura y la estética de MAGNETO: ribbon con pestañas de colores y favoritos, ventana sin marco,
temas claro y oscuro, splash animada y actualizaciones desde GitHub.

Las novedades de cada versión están en el [CHANGELOG](CHANGELOG.md).

## Requisitos

- Python 3.11 o superior (probado con 3.13)

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Uso

Doble clic en `INICIAR_MINDWEAVER2.bat`, o:

```powershell
.\.venv\Scripts\python -m mindweaver2
```

`--sin-splash` la abre sin la animación de inicio.

### Atajos principales

| Acción | Atajo |
|---|---|
| Buscar cualquier acción | Ctrl+K |
| Abrir / guardar / guardar como | Ctrl+O / Ctrl+S / Ctrl+Shift+S |
| Nuevo mapa desde plantilla | Ctrl+Shift+N |
| Ordenar el mapa (ramas a los dos lados) | Ctrl+Shift+O |
| Lista de atajos | F1 |
| Nuevo mapa / duplicar / renombrar | Ctrl+N / Ctrl+D / Ctrl+R |
| Cerrar mapa / reabrir el último cerrado | Ctrl+W (o clic del medio) / Ctrl+Shift+T |
| Pestaña siguiente / anterior | Ctrl+Tab / Ctrl+Shift+Tab |
| Agregar hijo / hermano / padre | Tab / Ctrl+Enter / Shift+Tab (también mientras se escribe) |
| Abrir el editor del nodo (descripción, color, dificultad, dientes…) | Doble clic o Enter |
| Editar solo el texto del nodo | F2 (Enter termina) |
| Marcar como completado | Ctrl+Espacio |
| Eliminar nodo con su rama | Supr |
| Acercar / alejar / encuadrar | Ctrl++ / Ctrl+- / Ctrl+0 |
| Alternar tema claro / oscuro | Ctrl+Shift+L |

Clic derecho en un nodo, una conexión o el lienzo vacío abre su menú (con varios nodos elegidos, lo que cambies se aplica a todos).
«Agregar padre» mete un nodo nuevo entre el nodo y su padre (a un nodo suelto le da padre; la idea central no lleva).
«Conectar con otro nodo» (o MAPA › Conectar nodos) tira una línea punteada que sigue al mouse: clic en otro nodo para conectarlo, Escape o clic en el vacío para cancelar.
Clic derecho en cualquier botón de la ribbon lo suma a la pestaña PRINCIPAL.

### Archivos (compatibles con MindWeaver 1)

**Abrir** (Ctrl+O, o arrastrar el `.json` a la ventana) acepta los archivos que exporta MindWeaver 1.
**Guardar** escribe en ese mismo formato, así el archivo sigue abriéndose en el 1:
descripciones, colores, puertos, «dientes», dibujos del lienzo y todo lo que el 2 todavía no usa
viaja intacto. Los dibujos del 1 (textos, flechas, rectángulos y elipses) se ven, de solo lectura.
La idea central del 2 se anota en una clave propia (`mindweaver2`) que el 1 ignora.

### Plantillas

MAPA › **Desde plantilla**: lluvia de ideas, proyecto, FODA, semana, estudio, el ejemplo del café del 1 y
un **mapa gigante** (por defecto 3000 nodos) para probar el rendimiento.

### Actualizaciones

AYUDA › **Buscar actualizaciones** compara la versión instalada con la última de GitHub
(release o, si no hay, la etiqueta `vX.Y.Z` más alta), muestra sus novedades y la instala:
`git pull` si la carpeta es un clon, o el zip de esa versión si no. Después reinicia la app.

### Datos del usuario

Configuración, sesión (mapas abiertos) y log van en `%APPDATA%\MindWeaver2`
(se puede cambiar con la variable `MINDWEAVER2_HOME`).

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

## Estructura

```
src/mindweaver2/
  app.py              arranque: splash + ventana
  core/               motor: rutas, log, configuración/sesión, versiones, actualizador
  ui/                 ventana sin marco, ribbon, buscador, pestañas, temas, splash, diálogos
  modules/mapa/       lienzo (nodos, conexiones, escena, vista), archivos del 1, dibujos del 1 y plantillas
tests/                tests con pytest (Qt en modo offscreen)
```

## Publicar una versión

1. Subir `__version__` en `src/mindweaver2/__init__.py`.
2. Pasar lo de `[Sin publicar]` del CHANGELOG a la sección de la versión nueva.
3. Commit, etiqueta `vX.Y.Z` y push de las dos cosas: las instalaciones la ven al buscar actualizaciones.
