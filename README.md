# MindWeaver 2

Editor de mapas mentales de **escritorio**, hecho desde cero en **Python + Qt (PySide6)**.
Es la nueva versión de [MindWeaver](https://github.com/elulikk/MindWeaver) (la v1 era web, React + Vite).

## Requisitos

- Python 3.11 o superior (probado con 3.13)

## Instalación

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Uso

```powershell
python -m mindweaver2
```

o, con el entorno activado, `mindweaver2`.

Atajos actuales:

- **Tab**: agregar un nodo hijo al nodo seleccionado (o a la idea central)
- **Rueda del mouse**: zoom
- **Arrastrar**: mover nodos
- **Doble clic en el texto**: editarlo

## Tests

```powershell
pytest
```

## Estructura

```
src/mindweaver2/   código de la app
  app.py           ventana principal, lienzo, nodos y conexiones
tests/             tests (pytest, Qt en modo offscreen)
```
