from mindweaver2.core.actualizador import InfoActualizacion
from mindweaver2.core.changelog import formatear_fecha, markdown_en_linea_a_html, parsear_changelog
from mindweaver2.core.versiones import leer_changelog_local
from mindweaver2.ui.dialogos import dialogo_actualizacion, dialogo_novedades
from mindweaver2.ui.novedades import VistaChangelog
from mindweaver2.ui.temas import TEMAS, construir_qss

EJEMPLO = """# Changelog

## [Sin publicar]

### ✨ Agregado
- 📝 **Editor** con `código`
  que sigue en otra línea

## [0.2.0] - 2026-12-01

🧲 Un resumen.

### 🔧 Cambiado
- Algo cambiado
### 🐛 Corregido
- Algo arreglado
### Rarezas
- Otra cosa

[Sin publicar]: https://github.com/x/y/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/x/y/releases/tag/v0.2.0
"""


def test_parsear_changelog_arma_versiones_categorias_y_resumen():
    versiones = parsear_changelog(EJEMPLO)
    assert [v.version for v in versiones] == ["Sin publicar", "0.2.0"]
    sin_publicar, v020 = versiones
    assert not sin_publicar.publicada and v020.publicada
    assert sin_publicar.cambios[0].categoria == "agregado"
    assert sin_publicar.cambios[0].etiqueta == "Nuevo"
    assert sin_publicar.cambios[0].texto.endswith("que sigue en otra línea")
    assert v020.fecha_legible == "1 de diciembre de 2026"
    assert v020.resumen == "🧲 Un resumen."
    assert [c.categoria for c in v020.cambios] == ["cambiado", "corregido", "otro"]


def test_changelog_real_no_pierde_items():
    texto = leer_changelog_local()
    items = sum(1 for linea in texto.splitlines() if linea.startswith("- "))
    assert sum(len(v.cambios) for v in parsear_changelog(texto)) == items


def test_markdown_en_linea_y_fechas():
    html = markdown_en_linea_a_html("**hola** `<x>` y [link](https://a.b) <b>")
    assert "<b>hola</b>" in html and "&lt;x&gt;" in html and 'href="https://a.b"' in html
    assert "&lt;b&gt;" in html
    assert formatear_fecha("2026-01-05") == "5 de enero de 2026"
    assert formatear_fecha("algo") == "algo"


def test_tokens_de_categorias_en_los_dos_temas():
    claves = {clave for clave in TEMAS["oscuro"] if clave.startswith("cat_")}
    assert claves and all(claves <= set(tema) for tema in TEMAS.values())
    for nombre in TEMAS:
        assert "insigniaCambio" in construir_qss(nombre)


def test_dialogo_novedades_muestra_tarjetas_y_pagina(app):
    dialogo = dialogo_novedades(EJEMPLO)
    assert len(dialogo.vista.tarjetas) == 2
    assert dialogo.vista.tarjetas[1].property("ultima") == "true"
    assert dialogo.vista.paginador.isHidden()

    largo = "\n".join(f"## [0.{i}.0] - 2026-01-0{i % 9 + 1}\n### Agregado\n- cosa {i}\n" for i in range(12, 0, -1))
    vista = VistaChangelog(parsear_changelog(largo))
    assert vista.total_paginas == 3 and len(vista.tarjetas) == 5
    assert not vista.boton_anterior.isEnabled()
    vista.ir_a_pagina(2)
    assert len(vista.tarjetas) == 2 and not vista.boton_siguiente.isEnabled()


def test_dialogo_actualizacion_con_notas_estructuradas_o_libres(app):
    notas = "### ✨ Agregado\n- algo nuevo\n"
    dialogo = dialogo_actualizacion(InfoActualizacion("0.3.0", "v0.3.0", notas, "", True), "0.2.0")
    assert isinstance(dialogo.vista, VistaChangelog)
    assert dialogo.vista.tarjetas[0].findChildren(type(dialogo.vista.etiqueta_pagina))
    libre = dialogo_actualizacion(InfoActualizacion("0.3.0", "v0.3.0", "Texto libre.", "", True), "0.2.0")
    assert not isinstance(libre.vista, VistaChangelog)
    assert "Texto libre." in libre.vista.toPlainText()
