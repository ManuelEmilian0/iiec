"""v0.4.0: ubicacion geografica como primer filtro, esferas de datos duros plegables y pestaña lateral que se desliza."""
import json
import re
import subprocess
import sys

import pytest
from conftest import RAIZ, iniciar_visor, abrir_escala_municipal

REALES = ("empresas/denue", "analisis/isocronas", "empresas/Vinculacion", "flujos/nacional")
UBICACIONES = RAIZ / "datos" / "tablas" / "referencia" / "ubicaciones.json"

# ------------------------------------------------------------------ datos (sin navegador)


def test_ubicaciones_trae_32_entidades_y_3_zonas_con_cajas_validas():
    d = json.loads(UBICACIONES.read_text(encoding="utf-8"))
    assert [e["cve"] for e in d["entidades"]] == [f"{i:02d}" for i in range(1, 33)]
    for e in d["entidades"] + d["zonas_metropolitanas"]:
        o, s, es, n = e["bbox"]
        assert -119 < o < es < -86 and 14 < s < n < 33.5, e
        assert s <= e["centro"][0] <= n and o <= e["centro"][1] <= es, e
    assert [z["nombre"] for z in d["zonas_metropolitanas"]] == ["ZM Valle de México", "ZM Tijuana", "ZM Monterrey"]


def test_ubicaciones_coincide_con_los_poligonos_del_repositorio():
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "etl" / "generar_ubicaciones.py"), "--raiz", str(RAIZ), "--verificar"],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr


def test_las_islas_lejanas_no_estiran_la_caja_de_colima():
    colima = next(e for e in json.loads(UBICACIONES.read_text(encoding="utf-8"))["entidades"] if e["cve"] == "06")
    assert colima["bbox"][2] - colima["bbox"][0] < 3, colima       # Revillagigedo queda a mas de 10 grados


def test_las_zonas_del_catalogo_js_son_las_de_la_tabla():
    js = (RAIZ / "visor" / "js" / "escalas" / "global" / "escala_global.js").read_text(encoding="utf-8")
    bloque = re.search(r"CATALOGO_ZONAS_METROPOLITANAS\s*=\s*\{(.*?)\n\};", js, re.S).group(1)
    en_js = re.findall(r'"([^"]+)"\s*:\s*\[', bloque)
    assert en_js == [z["nombre"] for z in json.loads(UBICACIONES.read_text(encoding="utf-8"))["zonas_metropolitanas"]]


# ------------------------------------------------------------------ pestaña lateral (BUG-06)
POS = """() => { const p = document.getElementById('left-sidebar-container'), t = document.getElementById('sidebar-toggle-tab');
  return { panel: Math.round(p.getBoundingClientRect().left), tab: Math.round(t.getBoundingClientRect().left) }; }"""


@pytest.mark.e2e
@pytest.mark.parametrize("ancho", [1280, 420])
def test_pestana_se_desliza_al_cerrar_y_al_abrir(nueva_pagina, base_url, ancho):
    """BUG-06: la animacion de entrada se quedaba congelada ('forwards') y el panel y la pestaña saltaban de golpe."""
    page, errores = nueva_pagina(ancho, 800)
    iniciar_visor(page, base_url)
    page.wait_for_timeout(700)
    ancho_panel = page.evaluate("document.getElementById('left-sidebar-container').getBoundingClientRect().width")
    for _ in range(2):                                          # cerrar y abrir, dos veces: la segunda ya no tiene animacion de entrada
        page.click("#sidebar-toggle-tab")
        page.wait_for_timeout(150)
        medio = page.evaluate(POS)
        assert -ancho_panel + 5 < medio["panel"] < -5, f"el panel no se esta deslizando: {medio}"
        assert 5 < medio["tab"] < ancho_panel - 5 or ancho < 482, f"la pestaña no se esta deslizando: {medio}"
        page.wait_for_timeout(700)
        assert page.evaluate(POS)["panel"] == -ancho_panel
        page.click("#sidebar-toggle-tab")
        page.wait_for_timeout(150)
        medio = page.evaluate(POS)
        assert -ancho_panel + 5 < medio["panel"] < -5, f"el panel no se esta deslizando al abrir: {medio}"
        page.wait_for_timeout(700)
        assert page.evaluate(POS)["panel"] == 0
    assert errores == [], errores


# ------------------------------------------------------------------ esferas de datos duros plegables
ESFERAS = """() => { const c = document.getElementById('modulos-container'), b = document.getElementById('modulos-toggle');
  const tarjeta = document.getElementById('val-mod-social').closest('.modulo-card');
  return { contenedor: getComputedStyle(c).display, plegado: c.classList.contains('modulos-plegado'),
           boton: b.getBoundingClientRect().width > 0, aria: b.getAttribute('aria-expanded'), texto: b.querySelector('.modulos-toggle-texto').textContent,
           tarjeta: getComputedStyle(tarjeta).display !== 'none' }; }"""


@pytest.mark.e2e
def test_esferas_arrancan_plegadas_y_se_expanden_y_comprimen(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    assert page.evaluate(ESFERAS)["contenedor"] == "none"         # sin ubicacion elegida no hay datos duros
    abrir_escala_municipal(page, "Coahuila")
    e = page.evaluate(ESFERAS)
    assert e["contenedor"] == "flex" and e["plegado"] and e["boton"] and e["aria"] == "false" and not e["tarjeta"], e
    page.click("#modulos-toggle")
    e = page.evaluate(ESFERAS)
    assert not e["plegado"] and e["aria"] == "true" and e["tarjeta"] and e["texto"] == "Ocultar", e
    page.click("#modulos-toggle")
    e = page.evaluate(ESFERAS)
    assert e["plegado"] and e["aria"] == "false" and not e["tarjeta"] and e["texto"] == "Datos duros", e
    assert errores == [], errores


@pytest.mark.e2e
def test_la_eleccion_de_expandir_se_recuerda_al_cambiar_de_ubicacion(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Coahuila")
    page.click("#modulos-toggle")
    page.select_option("#filter-buttons-container select >> nth=0", label="Aguascalientes")
    page.wait_for_timeout(2000)
    e = page.evaluate(ESFERAS)
    assert not e["plegado"] and e["tarjeta"], e


# ------------------------------------------------------------------ ubicacion primero
VISTA = """() => { const c = map.getCenter(); return { zoom: map.getZoom(), lat: c.lat, lng: c.lng }; }"""
MODO_VISIBLE = "sel => { const e = document.querySelector(sel); return !!e && getComputedStyle(e).display !== 'none'; }"


@pytest.mark.e2e
def test_estatal_ubicacion_primero_centra_el_mapa_y_enciende_datos_duros(nueva_pagina, base_url):
    page, errores = nueva_pagina(reales=REALES)
    iniciar_visor(page, base_url)
    page.click("#btn-estatal")
    page.wait_for_selector("#estatal-estado-select option:nth-child(3)", state="attached", timeout=20000)
    assert page.evaluate(MODO_VISIBLE, "#estatal-modo-select") is False or page.evaluate("getComputedStyle(document.getElementById('estatal-modo-select').parentElement).display") == "none"
    primero = page.evaluate("document.querySelector('#filter-buttons-container select').id")
    assert primero == "estatal-estado-select", "la ubicacion debe ser el primer filtro"
    page.select_option("#estatal-estado-select", label="NUEVO LEÓN")
    page.wait_for_timeout(2500)
    assert page.evaluate("getComputedStyle(document.getElementById('estatal-modo-select').parentElement).display") == "block"
    dentro = page.evaluate("map.getBounds().contains([25.67, -100.31]) && map.getZoom() >= 6")
    assert dentro, page.evaluate(VISTA)
    e = page.evaluate(ESFERAS)
    assert e["contenedor"] == "flex" and e["plegado"] and e["boton"], e
    # Accesibilidad a la Armadora solo aplica donde hay plantas
    page.select_option("#estatal-estado-select", label="COLIMA")
    page.wait_for_timeout(1500)
    assert page.evaluate("document.querySelector('#estatal-modo-select option[value=accesibilidad]').disabled") is True
    page.select_option("#estatal-estado-select", label="NUEVO LEÓN")
    page.wait_for_timeout(1500)
    assert page.evaluate("document.querySelector('#estatal-modo-select option[value=accesibilidad]').disabled") is False
    assert errores == [], errores


@pytest.mark.e2e
def test_metropolitana_zona_primero_centra_el_mapa_y_revela_el_tipo_de_analisis(nueva_pagina, base_url):
    page, errores = nueva_pagina(reales=REALES)
    iniciar_visor(page, base_url)
    page.click("#btn-metropolitana")
    page.wait_for_selector("#select-zm-metro", timeout=20000)
    assert page.evaluate("getComputedStyle(document.getElementById('metro-modo-box')).display") == "none"
    assert page.evaluate("document.querySelector('#metropolitana-filter-wrapper select').id") == "select-zm-metro"
    page.select_option("#select-zm-metro", label="ZM Monterrey")
    page.wait_for_timeout(2500)
    assert page.evaluate("getComputedStyle(document.getElementById('metro-modo-box')).display") == "block"
    assert page.evaluate("map.getBounds().contains([25.67, -100.31]) && map.getZoom() >= 8")
    e = page.evaluate(ESFERAS)
    assert e["contenedor"] == "flex" and e["plegado"], e
    page.evaluate("""() => { const s = document.getElementById('select-zm-metro'); s.value = ''; s.dispatchEvent(new Event('change')); }""")
    page.wait_for_timeout(500)                                   # sin zona (placeholder) se esconde el tipo de analisis
    assert page.evaluate("getComputedStyle(document.getElementById('metro-modo-box')).display") == "none"
    assert errores == [], errores


@pytest.mark.e2e
def test_nacional_ubicacion_primero_resalta_la_entidad_y_flujos_la_usa(nueva_pagina, base_url):
    page, errores = nueva_pagina(reales=REALES)
    iniciar_visor(page, base_url)
    page.click("#btn-nacional")
    page.wait_for_selector("#nacional-ubicacion-select option:nth-child(4)", state="attached", timeout=20000)
    assert page.evaluate("document.querySelector('#filter-buttons-container select').id") == "nacional-ubicacion-select"
    opciones = page.evaluate("[...document.querySelectorAll('#nacional-ubicacion-select option')].map(o => o.textContent)")
    assert opciones[0].startswith("--") and opciones[1] == "México (nacional)" and len(opciones) == 34, opciones
    assert "Estado de México" in opciones
    assert page.evaluate("getComputedStyle(document.querySelector('#filter-buttons-container > div:nth-child(2)')).display") == "none"
    page.select_option("#nacional-ubicacion-select", label="Jalisco")
    page.wait_for_timeout(2500)
    assert page.evaluate("getComputedStyle(document.querySelector('#filter-buttons-container > div:nth-child(2)')).display") == "block"
    assert page.evaluate("!!window._ubicacionResalteLayer"), "la entidad elegida debe quedar resaltada"
    assert page.evaluate("map.getBounds().contains([20.66, -103.35]) && map.getZoom() >= 6")
    assert page.evaluate(ESFERAS)["plegado"] is True
    # Intercambios con una entidad ya elegida: no vuelve a pedir la entidad
    page.select_option("#filter-buttons-container > div:nth-child(2) select", value="flujos")
    page.select_option("#filter-buttons-container > div:nth-child(3) select >> nth=0", index=1)
    page.wait_for_timeout(300)
    page.select_option("#filter-buttons-container > div:nth-child(3) select >> nth=1", index=1)
    page.wait_for_timeout(1500)
    assert page.evaluate("getComputedStyle(document.querySelector('#filter-buttons-container > div:nth-child(3) select:nth-of-type(3)')).display") == "none"
    # «México (nacional)» quita el resalte
    page.select_option("#nacional-ubicacion-select", value="__PAIS__")
    page.wait_for_timeout(1500)
    assert page.evaluate("!window._ubicacionResalteLayer")
    assert errores == [], errores
