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
| Lista de atajos | F1 |
| Nuevo mapa / duplicar / renombrar | Ctrl+N / Ctrl+D / Ctrl+R |
| Cerrar mapa / reabrir el último cerrado | Ctrl+W (o clic del medio) / Ctrl+Shift+T |
| Pestaña siguiente / anterior | Ctrl+Tab / Ctrl+Shift+Tab |
| Agregar hijo / hermano | Tab / Ctrl+Enter |
| Editar texto del nodo | F2 o doble clic (Enter termina) |
| Eliminar nodo con su rama | Supr |
| Acercar / alejar / encuadrar | Ctrl++ / Ctrl+- / Ctrl+0 |
| Alternar tema claro / oscuro | Ctrl+Shift+L |

Clic derecho en cualquier botón de la ribbon lo suma a la pestaña PRINCIPAL.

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
  modules/mapa/       lienzo del mapa: nodos, conexiones, escena y vista
tests/                tests con pytest (Qt en modo offscreen)
```

## Publicar una versión

1. Subir `__version__` en `src/mindweaver2/__init__.py`.
2. Pasar lo de `[Sin publicar]` del CHANGELOG a la sección de la versión nueva.
3. Commit, etiqueta `vX.Y.Z` y push de las dos cosas: las instalaciones la ven al buscar actualizaciones.
