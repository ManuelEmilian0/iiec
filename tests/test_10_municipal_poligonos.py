import json
import pytest
from conftest import RAIZ, iniciar_visor, abrir_escala_municipal

pytestmark = pytest.mark.e2e
GJ = json.loads((RAIZ / "datos" / "geo" / "empresas" / "armadoras_poligonos.geojson").read_text(encoding="utf-8"))
CVE = {"Coahuila": "05", "Aguascalientes": "01", "Puebla": "21", "Ciudad de México": "09"}


def esperados(nombre):
    return sum(1 for f in GJ["features"] if f["properties"]["cve_ent"] == CVE[nombre])


@pytest.mark.parametrize("estado", ["Coahuila", "Aguascalientes", "Puebla"])
def test_dibuja_los_poligonos_de_la_entidad(nueva_pagina, base_url, estado):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, estado)
    n = page.locator("path.armadora-poligono").count()
    assert n == esperados(estado) > 0
    assert errores == [], errores


def test_entidad_sin_poligonos_no_dibuja_nada(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Ciudad de México")
    assert page.locator("path.armadora-poligono").count() == 0


def test_popup_muestra_datos_de_la_planta(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Coahuila")
    page.locator("path.armadora-poligono").first.dispatch_event("click")
    page.wait_for_selector(".leaflet-popup-content", timeout=5000)
    txt = page.inner_text(".leaflet-popup-content")
    assert "Superficie del polígono" in txt and ("GENERAL MOTORS" in txt or "STELLANTIS" in txt)


def test_cambiar_de_escala_limpia_los_poligonos(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Coahuila")
    assert page.locator("path.armadora-poligono").count() > 0
    page.click("#btn-estatal")
    page.wait_for_timeout(1200)
    assert page.locator("path.armadora-poligono").count() == 0


def test_casilla_de_simbologia_oculta_y_muestra(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Coahuila")
    casilla = page.locator("#legend-content input[type=checkbox]").first
    casilla.uncheck()
    page.wait_for_timeout(300)
    assert page.locator("path.armadora-poligono").count() == 0
    casilla.check()
    page.wait_for_timeout(300)
    assert page.locator("path.armadora-poligono").count() == esperados("Coahuila")


def test_no_se_rompen_los_puntos_de_armadoras_existentes(nueva_pagina, base_url):
    """Regresion: la capa de triangulos (armadoras.geojson) sigue dibujandose."""
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Coahuila")
    assert page.evaluate("armadorasLayer !== null && armadorasLayer.getLayers().length") >= 1
