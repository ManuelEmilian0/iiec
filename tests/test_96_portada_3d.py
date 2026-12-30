"""v0.4.0: portada con México en 3D (caja compacta al centro, contorno nacional encendido, insumos que importa y exporta)."""
import json
import re
import subprocess
import sys

import pytest
from conftest import RAIZ, WEBGL_ARGS, iniciar_visor

CONTORNO = RAIZ / "datos" / "geo" / "limites" / "nacional" / "Contorno_nacional_simplificado.geojson"
FLUJOS = RAIZ / "datos" / "geo" / "flujos" / "mundial.geojson"


def _sin_acentos(t):
    return t.upper().replace("Ó", "O").replace("É", "E").replace("Á", "A")


def _totales_mexico():
    """Suma de MDD con México como destino (importa) y como origen (exporta), y su numero de socios, directo del GeoJSON."""
    imp, exp = {}, {}
    for f in json.loads(FLUJOS.read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        o, d = _sin_acentos(p["Pais_Orige"]), _sin_acentos(p["Pais_Desti"])
        if o == "MEXICO" and d != "MEXICO":
            exp[d] = exp.get(d, 0) + p["Valor"]
        elif d == "MEXICO" and o != "MEXICO":
            imp[o] = imp.get(o, 0) + p["Valor"]
    return imp, exp


def _miles(v):
    return f"{round(v):,}"


# ------------------------------------------------------------------ datos
def test_contorno_nacional_es_un_multipoligono_ligero_dentro_de_mexico():
    g = json.loads(CONTORNO.read_text(encoding="utf-8"))
    geom = g["features"][0]["geometry"]
    assert geom["type"] == "MultiPolygon"
    xs = [c[0] for poli in geom["coordinates"] for c in poli[0]]
    ys = [c[1] for poli in geom["coordinates"] for c in poli[0]]
    assert min(xs) > -119 and max(xs) < -86 and min(ys) > 14 and max(ys) < 33
    assert CONTORNO.stat().st_size < 60_000, "el contorno es un dibujo esquematico: debe seguir siendo ligero"


def test_contorno_nacional_coincide_con_las_entidades():
    pytest.importorskip("shapely")
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "etl" / "generar_contorno_nacional.py"), "--raiz", str(RAIZ), "--verificar"],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr


def test_los_flujos_de_mexico_son_los_esperados():
    imp, exp = _totales_mexico()
    assert len(imp) == 14 and len(exp) == 14
    assert round(sum(imp.values())) == 17274 and round(sum(exp.values())) == 3884


def test_todo_socio_de_los_flujos_tiene_region_y_nombre_en_la_portada():
    js = (RAIZ / "visor" / "js" / "nucleo" / "portada3d.js").read_text(encoding="utf-8")
    region = set(re.findall(r"(\w+): '[NEA]'", re.search(r"var REGION = \{(.*?)\};", js, re.S).group(1)))
    nombres = set(re.findall(r"(\w+): '", re.search(r"var NOMBRES = \{(.*?)\};", js, re.S).group(1)))
    imp, exp = _totales_mexico()
    socios = set(imp) | set(exp)
    assert socios <= region, socios - region
    assert socios <= nombres, socios - nombres


# ------------------------------------------------------------------ navegador
@pytest.mark.e2e
def test_portada_3d_muestra_las_cifras_reales_y_ubica_las_cajas_en_las_esquinas(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, args=WEBGL_ARGS)
    page.goto(base_url + "/index.html")
    page.wait_for_selector("#splash-screen.splash-3d-listo", timeout=20000)
    assert page.evaluate("Portada3D.activa()") is True
    imp, exp = _totales_mexico()
    hud_i = page.inner_text("#splash-hud-importa")
    hud_e = page.inner_text("#splash-hud-exporta")
    assert f"{_miles(sum(imp.values()))} MDD de 14 socios" in hud_i, hud_i
    assert f"{_miles(sum(exp.values()))} MDD de 14 socios" in hud_e, hud_e
    top_imp = max(imp, key=imp.get)
    assert top_imp == "CHINA" and f"China\n{_miles(imp[top_imp])}" in hud_i
    pie = page.inner_text("#splash-fuente")
    assert "OCDE" in pie and "2022" in pie and "MDD" in pie
    assert "Los socios se ubican por región, no por distancia" not in pie
    cajas = page.evaluate("""() => {
        const rect = (selector) => {
            const r = document.querySelector(selector).getBoundingClientRect();
            return { left: r.left, right: r.right, top: r.top, bottom: innerHeight - r.bottom, width: r.width, height: r.height };
        };
        return { atlas: rect('.splash-content'), flujos: rect('.splash-flujos'), importa: rect('#splash-hud-importa'), exporta: rect('#splash-hud-exporta'), vw: innerWidth, vh: innerHeight };
    }""")
    assert abs(cajas["atlas"]["right"] - (cajas["vw"] - 24)) <= 2, cajas
    assert cajas["atlas"]["width"] <= 440 and cajas["atlas"]["height"] <= cajas["vh"] * 0.6, cajas
    assert abs(cajas["importa"]["bottom"] - 44) <= 2 and abs(cajas["exporta"]["bottom"] - 44) <= 2, cajas
    assert abs(cajas["flujos"]["right"] - (cajas["vw"] - 24)) <= 2, cajas
    assert abs((cajas["vh"] - cajas["atlas"]["bottom"]) - (cajas["flujos"]["top"] - 14)) <= 2, cajas
    assert cajas["importa"]["right"] < cajas["exporta"]["left"], cajas
    assert page.evaluate("getComputedStyle(document.getElementById('splash-canvas')).display") == "none"
    assert [e for e in errores if "ReadPixels" not in e] == [], errores


@pytest.mark.e2e
def test_al_iniciar_se_libera_la_escena_y_el_ciclo_de_particulas(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, args=WEBGL_ARGS)
    page.goto(base_url + "/index.html")
    page.wait_for_selector("#splash-screen.splash-3d-listo", timeout=20000)
    page.click("#btn-iniciar")
    page.wait_for_function("!document.getElementById('splash-screen')", timeout=5000)
    assert page.evaluate("Portada3D.activa()") is False
    assert page.evaluate("document.querySelectorAll('#splash-3d canvas').length") == 0
    page.wait_for_selector("#sidebar-toggle-tab", timeout=15000)
    assert [e for e in errores if "ReadPixels" not in e] == [], errores


@pytest.mark.e2e
def test_sin_three_js_la_portada_cae_a_las_particulas(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, args=WEBGL_ARGS)
    page.route("**/three.min.js", lambda r: r.abort())
    page.goto(base_url + "/index.html")
    page.wait_for_selector("#splash-screen.splash-sin-3d", timeout=15000)
    assert page.evaluate("getComputedStyle(document.getElementById('splash-canvas')).display") == "block"
    page.wait_for_selector("#btn-iniciar")
    page.click("#btn-iniciar")
    page.wait_for_function("!document.getElementById('splash-screen')", timeout=5000)
    # BUG-07: el ciclo de particulas debe cancelarse al cerrar la portada
    id1 = page.evaluate("window.splashAnimId")
    page.wait_for_timeout(300)
    assert page.evaluate("window.splashAnimId") == id1, "el ciclo de partículas sigue corriendo tras cerrar la portada"
    assert [e for e in errores if "three" not in e.lower() and "ERR_FAILED" not in e and "net::" not in e] == [], errores


@pytest.mark.e2e
def test_el_visor_arranca_igual_con_la_portada_3d(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, args=WEBGL_ARGS)
    iniciar_visor(page, base_url)
    assert page.evaluate("typeof map !== 'undefined' && !!map.getCenter()") is True
    assert [e for e in errores if "ReadPixels" not in e] == [], errores
