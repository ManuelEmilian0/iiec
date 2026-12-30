"""v0.5.0: boton «Indicadores» del login institucional -> visor de los nucleos dinamicos (automotriz y SEIT) dentro de un marco.

Las cifras de control salen del documento de traslado (docs/nucleos/TRASLADO_visor_nucleos.md, seccion 10) y se recalculan aqui
desde los JSON, sin pasar por el codigo del visor; asi el dato y la pagina se comprueban por separado.
"""
import json
import math
import re
from collections import defaultdict

import pytest
from conftest import RAIZ, iniciar_visor

DATOS = RAIZ / "datos" / "tablas" / "nucleos"
PAGINA = RAIZ / "visor" / "tableros" / "nucleos" / "index.html"
MARCADORES = re.compile(r"\bN/D\b|\bN/A\b|\bundefined\b|\bNaN\b|\bnull\b")

# Seccion 5.1 del documento de traslado: conjunto -> filas
FILAS = {"valores": 4452, "indicadores": 27, "ramas": 30, "socios": 6383, "socios_grupos": 3864, "cadenas": 960,
         "mip_bloques": 18, "fuentes": 7, "referencias": 90, "mip_destino": 10, "mip_actividad": 40, "mip_ramas": 29}


def leer(nombre):
    return json.loads((DATOS / f"{nombre}.json").read_text(encoding="utf-8"))["rows"]


# ------------------------------------------------------------------ datos (sin navegador)


def test_los_12_conjuntos_tienen_las_filas_y_el_formato_del_documento():
    assert {p.stem for p in DATOS.glob("*.json")} == set(FILAS)
    for nombre, filas in FILAS.items():
        crudo = json.loads((DATOS / f"{nombre}.json").read_text(encoding="utf-8"))
        assert set(crudo) == {"rows", "meta"}, nombre
        assert len(crudo["rows"]) == filas, f"{nombre}: {len(crudo['rows'])} filas, el documento dice {filas}"
        assert crudo["meta"], f"{nombre}: sin meta (el texto del script que lo genero)"
        campos = set(crudo["rows"][0])
        assert all(set(r) == campos for r in crudo["rows"]), f"{nombre}: filas con campos distintos"


def test_los_datos_no_traen_marcadores_de_ausencia_ni_rutas_locales():
    for p in DATOS.glob("*.json"):
        texto = p.read_text(encoding="utf-8")
        assert not re.search(r"\bN/D\b|\bN/A\b|\bNaN\b|Infinity", texto), p.name
        assert not re.search(r"[A-Za-z]:\\\\|/Users/|/home/", texto), f"{p.name}: ruta local del equipo de origen"


def test_la_pagina_apunta_a_los_datos_del_repositorio():
    """El unico ajuste que se le hizo a index.html del paquete: las 12 rutas de window.DASH_DATASETS."""
    html = PAGINA.read_text(encoding="utf-8")
    bloque = re.search(r"window\.DASH_DATASETS = \{(.*?)\};", html, re.S).group(1)
    rutas = dict(re.findall(r"(\w+): '([^']+)'", bloque))
    assert set(rutas) == set(FILAS)
    for conjunto, ruta in rutas.items():
        destino = (PAGINA.parent / ruta).resolve()
        assert destino == (DATOS / f"{conjunto}.json").resolve(), f"{conjunto}: {ruta} no llega a datos/tablas/nucleos/"
    assert not re.search(r"https?://", html + (PAGINA.parent / "dash-runtime.js").read_text(encoding="utf-8")), "el visor debe correr sin red"


def test_las_cifras_de_control_del_documento_se_reproducen_desde_los_datos():
    ramas = {r["rama"]: r for r in leer("ramas")}
    valores = leer("valores")
    en_balanza = {k for k, r in ramas.items() if r["en_balanza"] and not r["solo_perimetro_icio"]}      # sin 3352 (regla 4 del documento)
    X, S = defaultdict(float), defaultdict(float)
    for v in valores:
        if v["rama"] in en_balanza and v["indicador"] == "bc_X":
            X[v["anio"]] += v["valor"]
        if v["rama"] in en_balanza and v["indicador"] == "bc_saldo":
            S[(ramas[v["rama"]]["nucleo"], v["anio"])] += v["valor"]
    def mmd(x):                                                                                         # millones -> miles de millones de dolares
        return round(x / 1000, 1)

    assert (mmd(X[2003]), mmd(X[2025])) == (90.5, 403.2)
    assert [mmd(S[("Automotriz", a)]) for a in (2003, 2018, 2024, 2025)] == [13.0, 79.8, 108.3, 103.2]
    assert [mmd(S[("SEIT", a)]) for a in (2003, 2018, 2024, 2025)] == [0.8, -7.2, -16.8, -2.4]
    assert sum(S[("SEIT", a)] < 0 for a in range(2010, 2026)) == 16
    def saldo(rama, anio):
        return next(v["valor"] for v in valores if v["rama"] == rama and v["anio"] == anio and v["indicador"] == "bc_saldo")

    assert mmd(saldo("3361", 2024)) == 87.9 and mmd(saldo("3344", 2025)) == -64.6

    PMG, VAEMG = defaultdict(float), defaultdict(float)
    for v in valores:
        r = ramas[v["rama"]]
        if r["solo_perimetro_icio"]:
            continue
        if v["indicador"] == "vg_PMG":
            PMG[(r["nucleo"], v["anio"])] += v["valor"]
        if v["indicador"] == "vg_VAEMG":
            VAEMG[(r["nucleo"], v["anio"])] += v["valor"]
    def pct(n, a):
        return round(100 * VAEMG[(n, a)] / PMG[(n, a)], 1)

    assert (pct("Automotriz", 2003), pct("Automotriz", 2024)) == (44.4, 43.4)
    assert (pct("SEIT", 2003), pct("SEIT", 2024)) == (25.2, 35.0)

    pares = defaultdict(dict)
    for v in valores:
        if v["rama"] in en_balanza and 2003 <= v["anio"] <= 2024:
            pares[(v["rama"], v["anio"])][v["indicador"]] = v["valor"]
    xs, ys = zip(*[(o["bc_saldo_n"], o["vg_pct_ci_imp"]) for o in pares.values() if "bc_saldo_n" in o and "vg_pct_ci_imp" in o])
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    r = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    assert (len(xs), round(r, 3)) == (286, -0.143)


# ------------------------------------------------------------------ navegador


def _marco(page):
    """El marco del visor (el objeto Frame es el mismo antes y despues de que cargue la pagina)."""
    return page.query_selector("#indicadores-marco").content_frame()


def _iniciar_sesion(page):
    """Entra por el formulario real con el usuario de prueba que declara auth.js (MOCK_USERS); no se escribe aqui ninguna credencial."""
    correo, clave = page.evaluate("(() => { const e = Object.keys(MOCK_USERS)[0]; return [e, MOCK_USERS[e].password]; })()")
    page.click("#top-login-btn")
    page.fill("#login-email", correo)
    page.fill("#login-password", clave)
    page.click("#login-modal button[type=submit]")


def _esperar_visor(page, minimo_svg=10):
    marco = _marco(page)
    marco.wait_for_function(f"document.querySelectorAll('.dash-skeleton').length === 0 && document.querySelectorAll('svg').length >= {minimo_svg}",
                            timeout=30000)
    return marco


def test_el_boton_indicadores_solo_aparece_con_sesion_y_se_va_al_cerrarla(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    assert not page.is_visible("#nav-indicadores")
    # llamada directa sin sesion: pide iniciar sesion y no muestra la seccion
    page.evaluate("showSection('indicadores')")
    assert page.is_visible("#login-modal") and not page.is_visible("#indicadores")
    page.evaluate("closeLoginModal()")

    _iniciar_sesion(page)
    page.wait_for_selector("#nav-indicadores", state="visible", timeout=5000)
    assert page.is_visible("#institucional") and page.is_visible("#nav-indicadores")       # al entrar se llega a Institucional, como antes
    assert page.text_content("#nav-indicadores").strip() == "Indicadores"      # el CSS de los botones los pone en mayusculas

    page.click("#nav-indicadores")
    assert page.is_visible("#indicadores") and not page.is_visible("#institucional")
    assert "active" in page.get_attribute("#nav-indicadores", "class") and "active" not in page.get_attribute("[onclick=\"showSection('institucional')\"]", "class")

    page.click("#top-login-btn")                                                            # con sesion, el icono cierra la sesion
    assert not page.is_visible("#nav-indicadores") and not page.is_visible("#indicadores") and page.is_visible("#map")
    page.evaluate("showSection('indicadores')")                                             # y ya no se puede entrar a la seccion
    assert not page.is_visible("#indicadores")
    assert errores == [], errores


def test_el_visor_no_se_descarga_hasta_abrir_la_seccion(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    pedidas = []
    page.on("request", lambda r: pedidas.append(r.url))
    iniciar_visor(page, base_url)
    _iniciar_sesion(page)
    page.wait_for_selector("#nav-indicadores", state="visible")
    page.wait_for_timeout(1500)
    assert not [u for u in pedidas if "tableros/nucleos" in u or "tablas/nucleos" in u], "el visor se pidio sin abrir la seccion"
    assert not page.get_attribute("#indicadores-marco", "src")

    page.click("#nav-indicadores")
    _esperar_visor(page)
    datos = {u.rsplit("/", 1)[1].removesuffix(".json") for u in pedidas if "tablas/nucleos" in u}
    # el visor pide cada conjunto cuando una vista lo necesita (socios_grupos y mip_actividad esperan a su capitulo o pestana)
    assert datos <= set(FILAS) and {"valores", "indicadores", "ramas", "referencias", "mip_bloques", "mip_destino", "mip_ramas"} <= datos, datos
    assert errores == [], errores


def test_el_visor_dibuja_con_las_cifras_de_control_y_sin_errores(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    respuestas = []
    page.on("response", lambda r: respuestas.append((r.status, r.url)))
    iniciar_visor(page, base_url)
    _iniciar_sesion(page)
    page.click("#nav-indicadores")
    marco = _esperar_visor(page)

    assert not [(s, u) for s, u in respuestas if s >= 400 and base_url in u], [(s, u) for s, u in respuestas if s >= 400]
    assert marco.evaluate("document.querySelectorAll('[data-draw=num]').length") == 101           # las 101 cifras vivas del texto
    assert marco.evaluate("document.querySelectorAll('[data-draw=num] .dash-skeleton').length") == 0
    cap1 = marco.locator("#cap-articulacion").inner_text()
    for cifra in ("48.7", "36.3", "1.9", "1.0", "76.2", "72.6", "61.5", "64.1"):               # seccion 10: MIP 2018 sin diagonal y orientacion exportadora
        assert cifra in cap1, f"capitulo 1: falta {cifra}"
    texto = marco.evaluate("document.body.innerText")
    assert not MARCADORES.search(texto), MARCADORES.search(texto).group(0)
    for capitulo in ("cap-articulacion", "cap-saldo", "cap-ramas", "cap-contenido", "cap-dependencia", "cap-socios", "cap-conclusiones", "explorar", "diccionario"):
        assert marco.locator(f"#{capitulo}").count() == 1, capitulo
    assert errores == [], errores


def test_las_pestanas_del_visor_cambian_la_vista_sin_tocar_la_url_del_visor_principal(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    _iniciar_sesion(page)
    page.click("#nav-indicadores")
    marco = _esperar_visor(page)
    hash_antes = page.evaluate("location.hash")
    marco.locator("button[data-param='ar_vista'][data-value='destino']").click()
    marco.wait_for_function("!document.querySelector(\"[data-vista-of='ar_vista'][data-vista='destino']\").hidden"
                            " && document.querySelector(\"[data-vista-of='ar_vista'][data-vista='destino'] svg\") !== null", timeout=10000)
    assert marco.evaluate("document.querySelector(\"[data-vista-of='ar_vista'][data-vista='bloques']\").hidden")
    assert "ar_vista" in marco.evaluate("location.hash")                      # el estado vive en el hash del marco...
    assert page.evaluate("location.hash") == hash_antes                      # ...no en el de la pagina principal
    assert errores == [], errores


def test_al_salir_y_volver_las_graficas_se_redibujan_con_ancho(nueva_pagina, base_url):
    """Con la seccion oculta el marco mide 0 de ancho; al volver, el visor tiene que redibujar y no dejar graficas de ancho cero."""
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    _iniciar_sesion(page)
    page.click("#nav-indicadores")
    marco = _esperar_visor(page)
    page.evaluate("showSection('inicio')")
    page.wait_for_timeout(600)
    page.evaluate("showSection('indicadores')")
    marco.wait_for_function("""() => { const s = [...document.querySelectorAll('#cap-articulacion svg')].filter(e => e.getBoundingClientRect().height > 0);
                                      return s.length > 0 && s.every(e => e.getBoundingClientRect().width > 200); }""", timeout=10000)
    assert errores == [], errores


@pytest.mark.parametrize("ancho", [420, 1280])
def test_el_visor_cabe_en_el_marco(nueva_pagina, base_url, ancho):
    page, errores = nueva_pagina(ancho=ancho)
    iniciar_visor(page, base_url)
    _iniciar_sesion(page)
    page.click("#nav-indicadores")
    marco = _esperar_visor(page)
    caja = page.evaluate("(() => { const r = document.getElementById('indicadores-marco').getBoundingClientRect(); const p = document.getElementById('indicadores').getBoundingClientRect();"
                         " return {w: r.width, h: r.height, pw: p.width, ph: p.height}; })()")
    assert abs(caja["w"] - caja["pw"]) <= 1 and abs(caja["h"] - caja["ph"]) <= 1 and caja["w"] >= ancho - 1
    assert marco.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "el visor se desborda a lo ancho"
    assert errores == [], errores
