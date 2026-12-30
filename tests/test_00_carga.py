import pytest
from conftest import iniciar_visor

pytestmark = pytest.mark.e2e


def test_carga_inicial_sin_errores_js(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    assert page.query_selector("#map"), "no existe el contenedor del mapa"
    assert page.evaluate("typeof loadLayer === 'function' && typeof AppData.load === 'function'")
    assert errores == [], f"errores JS al iniciar: {errores}"


def test_botones_de_escala_presentes(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    for ident in ("btn-mundial", "btn-nacional", "btn-estatal", "btn-metropolitana", "btn-municipio"):
        assert page.query_selector("#" + ident), ident
