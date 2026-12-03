# Changelog

Todos los cambios de **MindWeaver 2** quedan anotados acá, del más nuevo al más viejo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y las versiones, [SemVer](https://semver.org/lang/es/).

## [Sin publicar]

### ✨ Agregado
- 🌳 **Agregar padre** (Shift+Tab, clic derecho en el nodo o MAPA › Agregar padre): mete un nodo nuevo entre el nodo y su padre y corre la rama para hacerle lugar; a un nodo suelto le da padre. La idea central no lleva padre. Shift+Tab también anda mientras escribís en un nodo.
- ➕ **Botones al pasar el mouse por un nodo**, como en MindWeaver 1: a los costados ➕ padre (un nodo «antes», que queda entre el nodo y su padre) y ➕ hijo (un nodo «después»; a la izquierda de la idea central se invierten); abajo ➕ hermano y, al centro y en celeste, ➕ diente; arriba a la derecha 📌 fijar y 🗑 eliminar con su rama. La idea central solo ofrece hijo, diente y fijar.
- 🦷 **Los dientes se ven como minipestañas** al pie del nodo (ícono según el tipo y nombre); un clic abre el editor en la pestaña Dientes con ese diente elegido. Si hay más de seis, la última pestaña dice «+N». Reemplazan al contador 🦷 de la fila de íconos.
- 📝 **Editor de nodo** (doble clic, Enter o MAPA › Abrir nodo), con todo lo que el nodo tenía en MindWeaver 1: título, **descripción en Markdown** con barra de formato (negrita, cursiva, tachado, subrayado, cita, enlace, listas, tareas, tabla, código, línea, título; Ctrl+B / Ctrl+I / Ctrl+U / Ctrl+K) y modos Editar / Dividir / Vista previa; color (paleta, otro color o sin color), dificultad de 1 a 10 estrellas, tiempo estimado, completado, fijado, lógica de entrada (Y / O), orden de exportación y sus conexiones. Las flechas ◀ ▶ van al padre y a los hijos guardando al pasar. Ctrl+Enter guarda y cierra; si cancelás con cambios, pregunta.
- 🦷 **Dientes** dentro del editor: archivos de texto pegados al nodo (scripts, notas, configs) que se crean, renombran (la extensión elige el ícono), editan, quitan y exportan a un archivo. Son los mismos del 1 y viajan en el archivo.
- 🖱️ **Menús de clic derecho**: en un nodo (abrir, editar texto, agregar hijo / hermano / diente, conectar con otro nodo, completado, fijado, color, dificultad, copiar texto, eliminar), en varios nodos a la vez (completado, fijado, color y dificultad para todos), en una conexión (insertar un nodo en el medio, inalámbrica / con cable, eliminar) y en el lienzo vacío (nuevo nodo ahí, hijo de la idea central, seleccionar todo, ordenar, encuadrar).
- 🔗 **Conectar nodos a mano**: desde el menú o MAPA › Conectar nodos, una línea punteada sigue al mouse hasta el nodo que cliquees (Escape cancela). Sirve también para los nodos sueltos.
- ✓ En el lienzo, cada nodo muestra abajo sus datos: ✓ completado, 📌 fijado, 📝 tiene descripción, 🦷 dientes y ⏱ minutos. Los nodos fijados no se pueden arrastrar.
- 🎀 Ribbon: botones Abrir nodo, Completado (Ctrl+Espacio), Fijar y Conectar nodos.
- 📂 **Abrir y guardar mapas** (Ctrl+O, Ctrl+S, Ctrl+Shift+S, o arrastrando el `.json` a la ventana), **compatibles con MindWeaver 1**: abre lo que exporta el 1 y guarda en su mismo formato, así el archivo sirve en las dos versiones. Nada se pierde: descripciones, colores, puertos, «dientes» y dibujos viajan intactos.
- 🖼️ Los dibujos del 1 (textos, flechas, rectángulos y elipses) se ven en el lienzo; las conexiones inalámbricas, punteadas; los nodos con color propio llevan una franja de ese color y la descripción aparece al pasar el mouse.
- 🧩 **Plantillas** (MAPA › Desde plantilla, Ctrl+Shift+N): lluvia de ideas, proyecto, FODA, semana, estudio, el ejemplo del café del 1 y un **mapa gigante** de los nodos que quieras para probar el rendimiento.
- 🪄 **Ordenar mapa** (Ctrl+Shift+O): acomoda las ramas a los dos lados de la idea central.
- ⌨️ Mientras escribís en un nodo: Tab termina y crea un hijo, Ctrl+Enter crea un hermano.
- ↘️ **Cambiar el tamaño de un nodo** arrastrando su esquina de abajo a la derecha (aparece al elegirlo o al pasar el mouse; tamaño mínimo 80×40). El texto se reacomoda al ancho nuevo, las conexiones lo siguen y los nodos fijados no cambian. Doble clic en la esquina vuelve al tamaño automático. El tamaño se guarda en el mismo campo que MindWeaver 1 (`size`), así se respeta en las dos versiones; los nodos del 1 que ya tenían otro tamaño se abren con él.

### 🔧 Cambiado
- 📰 **Novedades al estilo de MindWeaver 1**: «Ver novedades» muestra una tarjeta por versión con la fecha, la más nueva resaltada en amarillo y cada cambio con su distintivo de color (Nuevo, Cambiado, Corregido, Quitado…), paginado de a cinco versiones, y suma la pestaña «Acerca de». El aviso de «Buscar actualizaciones» muestra las notas de la versión nueva igual. Sigue al tema claro u oscuro, y los enlaces toman el color de acento.
- 🖱️ El doble clic en un nodo ahora abre su editor; para cambiar solo el texto en el lienzo, F2 (o clic derecho › Editar texto).
- 🎯 Las conexiones se pueden clickear aunque el mouse no esté justo sobre la línea.
- ⚡ Rendimiento para mapas grandes: alejados, los nodos se dibujan simplificados; se cachean como imagen; el lienzo crece solo y el zoom llega más lejos (1%). 3000 nodos se arman en ~1 s y se mueven fluidos.
- 📝 Los textos largos de los nodos se cortan en varias líneas.
- 🪟 La ventana tiene **esquinas redondeadas** y un borde fino del color del tema cuando no está maximizada (en Windows 11, con DWM: Aero Snap y el redimensionado siguen iguales). Maximizada, las esquinas van rectas. En Windows 10 queda el borde recto de antes.

### 🐛 Corregido
- 🔗 **Conectar con otro nodo** no conectaba nunca: la punta de la línea punteada quedaba bajo el cursor, encima del nodo, y el clic «caía» en la línea. Ahora se ignora la línea guía al buscar el nodo destino.
- 🖱️ El cursor de redimensionar (flechas) quedaba «pegado» en toda la ventana si el mouse entraba rápido desde el borde.
- 🖱️ Cursores claros: mano sobre los nodos (cerrada al arrastrar) y cursor de texto al editar.
- ⌨️ Mientras escribís en un nodo, Supr borra letras y no el nodo, y Tab ya no mete un tabulador.
- 📐 Barra de título alineada: el logo con «MindWeaver 2 v0.2.0», las pestañas de la ribbon, el buscador y los botones minimizar / maximizar / cerrar quedan centrados en la misma línea (el logo quedaba muy abajo y los botones, corridos).
- ✨ El halo de selección ya no deja rastros al mover un nodo.
- 🌳 Borrar ramas muy profundas o con ciclos (mapas del 1) ya no puede colgarse.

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
