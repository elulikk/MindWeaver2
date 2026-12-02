# Changelog

Todos los cambios de **MindWeaver 2** quedan anotados acá, del más nuevo al más viejo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones, [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

## [0.2.0] - 2026-12-01

🧲 La arquitectura y la estética de MAGNETO llegan a MindWeaver 2: ribbon con colores, ventana sin marco, temas, actualizaciones y un montón de atajos.

### ✨ Agregado
- 🔄 **Buscar actualizaciones** (pestaña AYUDA): se fija en GitHub si hay una versión nueva, muestra sus novedades y con un clic la instala (git pull si es un clon, o el zip de la versión) y reinicia la app.
- 📰 **Ver novedades**: este changelog dentro de la app.
- 🎀 **Ribbon** al estilo Magneto: pestañas PRINCIPAL, MAPA, VISTA y AYUDA, cada una con su color (línea arriba, más fuerte al pasar el mouse y en la activa), grupos de botones con título y divisor.
- ⭐ **Favoritos**: clic derecho en cualquier botón → «Agregar a PRINCIPAL». Se guardan en la configuración.
- 🔍 **Buscador de acciones** (Ctrl+K): encuentra cualquier acción sin importar tildes, muestra dónde está y su atajo, y la ejecuta.
- 🗂️ **Pestañas de mapas**: varios mapas abiertos a la vez. Ctrl+N nuevo, Ctrl+D duplicar, Ctrl+R renombrar, Ctrl+W o clic del medio para cerrar, Ctrl+Shift+T reabre el último cerrado (guarda hasta 20), Ctrl+Tab / Ctrl+Shift+Tab para moverse, se arrastran para reordenar y tienen menú de clic derecho (cerrar las otras, cerrar las de la derecha…).
- 💾 **Sesión y autoguardado**: al cerrar (y cada 30 s) se guardan los mapas abiertos; al abrir vuelven igual, con la pestaña activa.
- 🪟 **Ventana sin marco**: la barra de título va en la línea de pestañas, con logo, buscador y botones propios; se arrastra desde la zona vacía (con Aero Snap), doble clic maximiza y los bordes redimensionan.
- ✨ **Splash animada**: el nodo central aparece, las ramas salen disparadas y se arma el mapa.
- 🌓 **Temas claro y oscuro** (pestaña VISTA o Ctrl+Shift+L), recordados entre sesiones.
- 🌿 Nodos: agregar hermano (Ctrl+Enter), editar texto (F2 o doble clic; Enter termina), eliminar con su rama (Supr).
- 🧭 Vista: acercar / alejar (Ctrl++ / Ctrl+-), encuadrar todo (Ctrl+0), mover el lienzo con el botón del medio y grilla de puntos de fondo.
- ⌨️ **Atajos** (F1): lista de todos los atajos de teclado.
- 📊 Barra de estado con la cantidad de nodos y el zoom.
- 🧠 La app recuerda el tamaño y la posición de la ventana y la última pestaña de la ribbon.
- 🚀 `INICIAR_MINDWEAVER2.bat` para abrirla con doble clic, y `CLAUDE.md` con las reglas del proyecto.

### 🔧 Cambiado
- 🏗️ Código reorganizado como Magneto: `core/` (rutas, log, configuración, versiones, actualizador), `ui/` (ventana, ribbon, pestañas, temas, splash, diálogos) y `modules/mapa/` (lienzo).
- 🎨 Nodos redondeados con halo al seleccionarlos y conexiones curvas.
- 🌗 Más contraste entre zonas: barra de título, ribbon, línea de acento, pestañas de mapas, lienzo y barra de estado tienen cada una su tono.
- 🔢 La versión sale de un solo lugar (`mindweaver2.__version__`).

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
- 📝 `CHANGELOG.md`, para ir anotando cada cambio.

[Sin publicar]: https://github.com/elulikk/MindWeaver2/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/elulikk/MindWeaver2/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/elulikk/MindWeaver2/releases/tag/v0.1.0
