# Roadmap — MindWeaver 2

## Pendiente

### Actualizaciones automáticas estilo ERIK

Que la app avise sola cuando hay versión nueva y se actualice sin cortar el uso, como ERIK. Si algo falla, queda como estaba.

- **Ya tiene:** `src/mindweaver2/core/actualizador.py` busca la última release/tag de `elulikk/MindWeaver2`, muestra las notas del CHANGELOG y aplica con `git pull --ff-only` o el zip + `pip`, pero solo cuando se toca «Buscar actualizaciones».
- **Falta, para que sea como ERIK:**
  - Chequeo solo al abrir y cada 3 h (con `QTimer`, en segundo plano) y un botón «Actualizar MindWeaver 2» visible cuando hay versión nueva, con barra de progreso y novedades.
  - Preparar la versión nueva en una copia aparte, instalar dependencias ahí y comprobar que arranca (prueba de humo) antes de reemplazar; hoy se actualiza encima de la instalación en uso.
  - Si algo falla, volver a la versión anterior sin tocar los mapas.
  - Un `ACTUALIZAR_MINDWEAVER2.bat` de emergencia por si la app no abre.
- Referencia: ERIK (`D:\PROYECTOS\_entornos\erik\erik\actualizador.py` + `ui/dialogo_actualizar.py`).
