import json
import urllib.error

import pytest

from mindweaver2.core.actualizador import ErrorActualizacion, buscar_actualizacion
from mindweaver2.core.almacen import crear_configuracion
from mindweaver2.core.versiones import es_mas_nueva, extraer_seccion_changelog, leer_changelog_local, parsear_version


def test_parsear_y_comparar_versiones():
    assert parsear_version("v1.2.3") == (1, 2, 3)
    assert parsear_version("basura") == (0, 0, 0)
    assert es_mas_nueva("v0.10.0", "0.9.9")
    assert not es_mas_nueva("0.2.0", "0.2.0")


def test_extraer_seccion_del_changelog_real():
    texto = leer_changelog_local()
    assert texto
    seccion = extraer_seccion_changelog(texto, "0.1.0")
    assert "Nace MindWeaver 2" in seccion
    assert "## [" not in seccion
    assert "https://github.com" not in seccion  # no se cuelan los links del pie


def test_config_guarda_y_sobrevive_a_un_archivo_roto(tmp_path):
    ruta = tmp_path / "config.json"
    config = crear_configuracion(ruta)
    config.guardar_valor("tema", "claro")
    assert crear_configuracion(ruta).obtener("tema") == "claro"
    ruta.write_text("{esto no es json", encoding="utf-8")
    assert crear_configuracion(ruta).obtener("tema") == "oscuro"


def _falso_github(respuestas):
    def obtener(url):
        for fragmento, valor in respuestas.items():
            if fragmento in url:
                if isinstance(valor, Exception):
                    raise valor
                return valor
        raise AssertionError(f"URL inesperada: {url}")

    return obtener


def test_buscar_actualizacion_sin_releases_usa_tags_y_changelog():
    changelog = "## [0.3.0] - 2027-01-01\n\n- Algo nuevo\n\n## [0.2.0]\n\n- viejo\n"
    obtener = _falso_github({
        "/releases/latest": urllib.error.HTTPError("u", 404, "Not Found", None, None),
        "/tags": json.dumps([{"name": "v0.2.0"}, {"name": "v0.3.0"}, {"name": "beta"}]).encode(),
        "/v0.3.0/CHANGELOG.md": changelog.encode(),
    })
    info = buscar_actualizacion("0.2.0", obtener)
    assert info.hay_nueva and info.version == "0.3.0" and info.etiqueta == "v0.3.0"
    assert info.notas == "- Algo nuevo"
    assert info.url_zip.endswith("/zipball/v0.3.0")


def test_buscar_actualizacion_con_release_y_al_dia():
    obtener = _falso_github({"/releases/latest": json.dumps({"tag_name": "v0.2.0", "body": "notas"}).encode()})
    info = buscar_actualizacion("0.2.0", obtener)
    assert not info.hay_nueva and info.notas == "notas"


def test_buscar_actualizacion_sin_red_da_error_claro():
    obtener = _falso_github({"/releases/latest": urllib.error.URLError("sin conexión")})
    with pytest.raises(ErrorActualizacion, match="No se pudo consultar GitHub"):
        buscar_actualizacion("0.2.0", obtener)
