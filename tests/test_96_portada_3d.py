"""v0.4.0: portada con México en 3D (contorno nacional encendido, insumos que importa y exporta). v0.4.1: la caja compacta va abajo y no tapa la escena."""
import io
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
def test_portada_3d_muestra_las_cifras_reales_y_la_caja_va_abajo_y_compacta(nueva_pagina, base_url):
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
    assert "OCDE" in pie and "2022" in pie and "MDD" in pie and "por región" in pie
    caja = _caja(page)
    assert abs(caja["cx"] - caja["vw"] / 2) <= 2, caja                 # centrada a lo ancho...
    assert caja["top"] >= caja["vh"] * 0.4 and caja["bottom"] <= caja["vh"] - 20, caja   # ...pero en la parte inferior, sin tocar el borde
    assert caja["w"] <= 440 and caja["h"] <= caja["vh"] * 0.6, caja
    assert page.evaluate("getComputedStyle(document.getElementById('splash-canvas')).display") == "none"
    assert [e for e in errores if "ReadPixels" not in e] == [], errores


def _caja(page):
    return page.evaluate("""() => { const r = document.querySelector('.splash-content').getBoundingClientRect();
        const e = document.getElementById('splash-3d').getBoundingClientRect();
        return { cx: r.left + r.width / 2, top: r.top, bottom: r.bottom, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight, escena_bottom: e.bottom, escena_h: e.height }; }""")


@pytest.mark.e2e
@pytest.mark.parametrize("ancho,alto", [(1280, 800), (1366, 768), (1280, 720), (1920, 1080), (1024, 640), (420, 800)])
def test_la_caja_de_inicio_no_se_superpone_al_mapa_3d(nueva_pagina, base_url, ancho, alto):
    """Pide v0.4.1: «el recuadro central no debe superponerse al mapa en 3D». La escena 3D ocupa solo el espacio libre sobre la caja y,
    en pixeles, nada de lo que dibuja (contorno, arcos, rotulos, halos) llega a la caja ni se corta por arriba."""
    pil = pytest.importorskip("PIL.Image")
    page, errores = nueva_pagina(ancho, alto, args=WEBGL_ARGS)
    page.goto(base_url + "/index.html")
    page.wait_for_selector("#splash-screen.splash-3d-listo", timeout=20000)
    page.wait_for_timeout(1500)                 # termina la entrada de la caja (animacion de 1 s) y la escena se reencuadra
    caja = _caja(page)
    assert caja["escena_bottom"] <= caja["top"] + 1, caja                 # el lienzo 3D termina donde empieza la caja
    assert caja["escena_h"] >= 150, caja                                  # y le queda espacio para dibujar
    assert caja["bottom"] <= caja["vh"], caja                             # la caja cabe en la pantalla
    im = pil.open(io.BytesIO(page.screenshot())).convert("RGB")
    ancho_px = im.width
    escala = ancho_px / caja["vw"]

    def brillantes(y0, y1):
        n = 0
        for y in range(int(y0 * escala), int(y1 * escala)):
            for x in range(0, ancho_px, 2):
                r, g, b = im.getpixel((x, y))
                if max(r, g, b) > 150:
                    n += 1
        return n

    # nada del dibujo 3D en la franja inmediata sobre la caja (el borde de la caja se excluye) ni cortado en el borde superior
    assert brillantes(max(0, caja["top"] - 12), caja["top"] - 2) == 0, "la escena 3D llega hasta la caja"
    assert brillantes(0, 2) == 0, "la escena 3D se corta por arriba"
    assert brillantes(0, caja["top"] - 2) > 200, "no se ve la escena 3D sobre la caja"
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
