# Changelog

Todos los cambios de **MindWeaver 2** quedan anotados acá, del más nuevo al más viejo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones, [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

### ✨ Agregado
- 📝 Este `CHANGELOG.md`, para ir anotando cada cambio.

## [0.1.0] - 2026-12-01

🎉 Nace MindWeaver 2: reescrito desde cero como app de **escritorio** en **Python + Qt (PySide6)**.

### ✨ Agregado
- 🪟 Ventana principal con lienzo de mapa mental (fondo oscuro, antialiasing).
- 🧠 Nodo central "Idea central" al abrir.
- ➕ **Tab** agrega un nodo hijo al nodo seleccionado (o a la idea central).
- 🔗 Conexiones entre nodos que se actualizan al moverlos.
- 🖱️ Nodos arrastrables, selección con recuadro y zoom con la rueda del mouse.
- ✏️ Texto de los nodos editable; el nodo se ajusta al tamaño del texto.
- 🧪 Primer test con `pytest` (Qt en modo offscreen).
- 📦 `pyproject.toml`, README, `.gitignore` y repo público en GitHub.

[Sin publicar]: https://github.com/elulikk/MindWeaver2/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/elulikk/MindWeaver2/releases/tag/v0.1.0
