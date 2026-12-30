"""v0.4.0: monografia en PDF de una hoja (cuestionario cerrado -> captura del visor -> PDF con fuentes APA 7).
v0.4.1: el boton «Monografia» (sobre el minimapa) genera directo con la vista actual; el cuestionario solo si falta la ubicacion."""
import base64
import io
import json
import re
import subprocess
import sys

import pytest
from conftest import RAIZ, iniciar_visor

REALES = ("empresas/denue", "analisis/isocronas", "empresas/Vinculacion", "flujos/nacional")
FUENTES = RAIZ / "datos" / "tablas" / "referencia" / "fuentes_visor.json"
ENTIDADES = RAIZ / "datos" / "geo" / "limites" / "nacional" / "Entidades_simplificadas.geojson"

# ------------------------------------------------------------------ datos (sin navegador)


def test_las_referencias_apa_se_arman_solo_con_lo_que_el_visor_ya_cita():
    cat = json.loads(FUENTES.read_text(encoding="utf-8"))
    codigo = "".join((RAIZ / "visor" / "js" / "escalas" / r).read_text(encoding="utf-8")
                     for r in ("global/escala_global.js", "metropolitana/escala_metropolitana.js"))
    assert set(cat["escalas"]) == {"nacional", "estatal", "metropolitana", "municipal"}
    for escala, refs in cat["escalas"].items():
        assert refs, escala
        for r in refs:
            assert r["cadena_visor"] in codigo, f"{escala}: la cadena del visor ya no existe en el codigo: {r['cadena_visor']}"
            assert r["apa"].count("*") % 2 == 0, r["apa"]
            assert "http" not in r["apa"], f"no se inventan URL: {r['apa']}"
            if not r["completa"]:
                assert "(s. f.)" in r["apa"] and r["pendiente"], r
    assert cat["plataforma"][0]["completa"] is True


def test_entidades_simplificadas_son_las_32_y_pesan_poco():
    d = json.loads(ENTIDADES.read_text(encoding="utf-8"))
    assert [f["properties"]["CVEGEO"] for f in d["features"]] == [f"{i:02d}" for i in range(1, 33)]
    assert ENTIDADES.stat().st_size < 80_000
    for f in d["features"]:
        for poli in f["geometry"]["coordinates"]:
            assert len(poli[0]) >= 4 and poli[0][0] == poli[0][-1]
            for lon, lat in poli[0]:
                assert -119 < lon < -86 and 14 < lat < 33.5


def test_el_contorno_y_las_entidades_simplificadas_estan_al_dia():
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "etl" / "generar_contorno_nacional.py"), "--raiz", str(RAIZ), "--verificar"],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr


# ------------------------------------------------------------------ cuestionario y PDF


def _sin_ruido(errores):
    """Avisos de rendimiento de Chromium al leer lienzos (html2canvas y jsPDF lo hacen); no son errores del visor."""
    return [e for e in errores if "ReadPixels" not in e and "willReadFrequently" not in e]


def _pdf(tmp_path, descarga):
    destino = tmp_path / descarga.suggested_filename
    descarga.save_as(destino)
    datos = destino.read_bytes()
    assert datos[:5] == b"%PDF-", datos[:20]
    info = subprocess.run(["pdfinfo", str(destino)], capture_output=True, text=True).stdout
    texto = subprocess.run(["pdftotext", "-layout", str(destino), "-"], capture_output=True, text=True).stdout
    return destino, info, texto


def _abrir_cuestionario(page):
    """Abre el cuestionario completo, desde la pregunta de escala (el boton «Monografia» del mapa genera directo; ver los tests del boton)."""
    page.evaluate("AppMonografia.abrir()")
    page.wait_for_selector("#mono-opciones")


def _responder(page, texto):
    """Elige la opcion cuyo texto contiene `texto` y pulsa Siguiente."""
    page.locator(".mono-opcion", has_text=texto).first.click()
    page.click("#mono-siguiente")


def _pregunta(page):
    return page.evaluate("(document.querySelector('.mono-pregunta') || {}).textContent || ''")


def _hasta_el_resumen(page):
    """Tras elegir el tipo de analisis, deja pasar las preguntas de parametros (con «Generar con lo elegido») hasta el resumen."""
    for _ in range(6):
        page.wait_for_function("() => document.querySelector('#mono-generar') || (document.querySelector('#mono-generar-ya') && !document.querySelector('#mono-generar-ya').disabled)", timeout=40000)
        if page.query_selector("#mono-generar"):
            return
        page.click("#mono-generar-ya")
    raise AssertionError("el cuestionario no llego al resumen")


def _esperar_pregunta(page, inicio):
    page.wait_for_function("t => { const e = document.querySelector('.mono-pregunta'); return !!e && e.textContent.startsWith(t); }", arg=inicio, timeout=30000)


@pytest.mark.e2e
def test_cuestionario_nacional_genera_un_pdf_de_una_hoja_carta(nueva_pagina, base_url, tmp_path):
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    _abrir_cuestionario(page)
    page.wait_for_selector("#mono-opciones")
    assert _pregunta(page) == "¿De qué escala quieres la monografía?"
    assert page.evaluate("document.getElementById('mono-siguiente').disabled") is True      # cuestionario cerrado: hay que elegir
    assert page.locator(".mono-opcion").count() == 4
    _responder(page, "Nacional")
    _esperar_pregunta(page, "¿Qué ubicación")
    opciones = page.evaluate("[...document.querySelectorAll('.mono-opcion')].map(o => o.textContent)")
    assert opciones[0] == "México (nacional)" and "Jalisco" in opciones and "Estado de México" in opciones and len(opciones) == 33, opciones
    _responder(page, "Jalisco")
    _esperar_pregunta(page, "¿Qué tipo")
    modos = page.evaluate("[...document.querySelectorAll('.mono-opcion')].map(o => o.textContent)")
    assert any(m.startswith("Intercambios") for m in modos) and len(modos) == 6, modos
    _responder(page, "Intercambios")
    _esperar_pregunta(page, "Elige: Grupo Industrial")
    page.click("#mono-generar-ya")
    page.wait_for_selector("#mono-generar")
    resumen = page.inner_text("#mono-resumen")
    assert "Nacional" in resumen and "Jalisco" in resumen and "Intercambios" in resumen
    with page.expect_download(timeout=120000) as d:
        page.click("#mono-generar")
    destino, info, texto = _pdf(tmp_path, d.value)
    assert re.fullmatch(r"Monografia_Nacional_Jalisco_\d{4}-\d{2}-\d{2}\.pdf", destino.name), destino.name
    assert re.search(r"Pages:\s+1\b", info) and "612 x 792" in info, info
    for esperado in ("MONOGRAFÍA · NACIONAL · ALCANCE: JALISCO", "Intercambios (Flujos Industriales)", "Jalisco (CVE 14)", "EPSG:4326",
                     "Instituto Nacional de Estadística y Geografía. (2020). Cuadros de oferta y utilización (COU)",
                     "Instituto de Investigaciones Económicas, UNAM.", "Universidad Nacional Autónoma de México (UNAM)"):
        assert esperado in texto.replace("\n", " ") or esperado in texto, f"falta en el PDF: {esperado}\n{texto}"
    assert page.evaluate("document.getElementById('mono-toast').textContent").startswith("Monografía generada")
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_el_cuestionario_se_puede_retroceder_y_cancelar(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, reales=REALES)
    iniciar_visor(page, base_url)
    _abrir_cuestionario(page)
    _responder(page, "Nacional")
    _esperar_pregunta(page, "¿Qué ubicación")
    page.click("#mono-atras")
    assert _pregunta(page) == "¿De qué escala quieres la monografía?"
    assert page.evaluate("document.querySelector('.mono-opcion input:checked') !== null"), "debe recordar la respuesta anterior"
    page.click("#mono-cancelar")
    assert page.evaluate("document.querySelector('.mono-modal').hidden") is True
    _abrir_cuestionario(page)
    page.keyboard.press("Escape")
    assert page.evaluate("document.querySelector('.mono-modal').hidden") is True
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_la_captura_trae_el_panel_lateral_completo(nueva_pagina, base_url):
    """html2canvas reinicia las animaciones en su copia: el panel, que entra deslizandose, salia cortado a medio camino."""
    PIL = pytest.importorskip("PIL.Image")
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    if page.evaluate("document.getElementById('left-sidebar-container').classList.contains('hidden-panel')"):
        page.click("#sidebar-toggle-tab")
    page.wait_for_timeout(1200)
    cap = page.evaluate("AppMonografia._capturarPantalla().then(c => c.url)")
    im = PIL.open(io.BytesIO(base64.b64decode(cap.split(",")[1]))).convert("RGB")
    ancho = im.width / 1440
    # El panel mide 450 px: sus controles (listas desplegables, botones de escala) llegan hasta cerca del borde derecho.
    zona = im.crop((int(250 * ancho), int(40 * ancho), int(445 * ancho), int(500 * ancho)))
    b = zona.tobytes()
    tinta = sum(1 for i in range(0, len(b), 3) if max(b[i:i + 3]) - min(b[i:i + 3]) > 40 or max(b[i:i + 3]) > 120)
    assert tinta > 400, f"la captura no trae el panel lateral completo (pixeles con contenido: {tinta})"
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_estatal_y_metropolitana_generan_su_pdf_con_las_fuentes_de_su_escala(nueva_pagina, base_url, tmp_path):
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    # Estatal
    _abrir_cuestionario(page)
    _responder(page, "Estatal")
    _esperar_pregunta(page, "¿Qué ubicación")
    _responder(page, "NUEVO LEÓN")
    _esperar_pregunta(page, "¿Qué tipo")
    page.locator(".mono-opcion").first.click()
    page.click("#mono-siguiente")
    _hasta_el_resumen(page)
    with page.expect_download(timeout=120000) as d:
        page.click("#mono-generar")
    _, info, texto = _pdf(tmp_path, d.value)
    assert re.search(r"Pages:\s+1\b", info)
    assert "ESTATAL" in texto and "Directorio estadístico nacional de unidades económicas (DENUE)" in texto
    # Zona metropolitana
    page.wait_for_timeout(500)
    _abrir_cuestionario(page)
    _responder(page, "Zona metropolitana")
    _esperar_pregunta(page, "¿Qué ubicación")
    _responder(page, "ZM Monterrey")
    _esperar_pregunta(page, "¿Qué tipo")
    page.locator(".mono-opcion").first.click()
    page.click("#mono-siguiente")
    _hasta_el_resumen(page)
    with page.expect_download(timeout=120000) as d:
        page.click("#mono-generar")
    _, info, texto = _pdf(tmp_path, d.value)
    plano = " ".join(texto.split())
    assert re.search(r"Pages:\s+1\b", info)
    assert "ZONA METROPOLITANA" in plano and "ZM Monterrey" in plano and "CVE 19" in plano
    assert "Delimitación de las zonas metropolitanas de México. (s. f.)." in plano
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_funciones_auxiliares_de_la_monografia(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, reales=REALES)
    iniciar_visor(page, base_url)
    nombre = page.evaluate("AppMonografia.nombreDeArchivo('Zona metropolitana', 'ZM Valle de México', new Date(2026, 11, 9))")
    assert nombre == "Monografia_Zona_metropolitana_ZM_Valle_de_Mexico_2026-12-09.pdf", nombre
    den = page.evaluate("AppMonografia.escalaDelVisor()")
    assert den and den > 1000 and re.fullmatch(r"\d{2}0*", str(int(den))), den                 # dos cifras significativas
    loc = page.evaluate("AppUbicacion.cargar().then(() => AppMonografia._resolverLocalizacion(AppMonografia.escalas[2], {valor: 'ZM Valle de México', texto: 'ZM Valle de México'}))")
    assert loc["claves"] == ["09", "15"] and loc["nombres"] == ["Ciudad de México", "Estado de México"], loc
    loc = page.evaluate("AppMonografia._resolverLocalizacion(AppMonografia.escalas[0], {valor: '__PAIS__', texto: 'México (nacional)'})")
    assert loc["pais"] is True and loc["claves"] == []
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_municipal_aplica_la_entidad_elegida_aunque_comparta_valor_con_otra(nueva_pagina, base_url, tmp_path):
    """En Municipal varias entidades tienen el mismo valor («Region Norte»): elegir por valor dejaba siempre Baja California."""
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    _abrir_cuestionario(page)
    _responder(page, "Municipal")
    _esperar_pregunta(page, "¿Qué ubicación")
    _responder(page, "Coahuila")
    _esperar_pregunta(page, "Elige: Municipio")
    assert page.evaluate("(() => { const s = document.getElementById('municipal-estado-select'); return s.options[s.selectedIndex].textContent; })()") == "Coahuila"
    page.locator(".mono-opcion").first.click()
    page.click("#mono-siguiente")
    _hasta_el_resumen(page)
    with page.expect_download(timeout=120000) as d:
        page.click("#mono-generar")
    _, info, texto = _pdf(tmp_path, d.value)
    plano = " ".join(texto.split())
    assert re.search(r"Pages:\s+1\b", info)
    assert "ALCANCE: COAHUILA" in plano and "Coahuila (CVE 05)" in plano and "Municipio: Municipio" in plano
    assert "Sistema para la consulta de información censal (SCINCE)" in plano
    assert _sin_ruido(errores) == [], errores


# ------------------------------------------------------------------ v0.4.1: botones sobre el minimapa y monografia directa

# Cuenta las veces que se llama a loadLayer (recargar la escala). En una funcion: un «const» suelto quedaria como global de la pagina.
CONTAR_CARGAS = "(() => { window.__cargas = 0; const orig = window.loadLayer; window.loadLayer = function () { window.__cargas++; return orig.apply(this, arguments); }; })()"
ELEGIR = """([sel, texto]) => {
    const s = document.querySelector(sel);
    const i = [...s.options].findIndex(o => o.textContent.trim() === texto);
    if (i < 0) throw new Error('sin opcion ' + texto + ' en ' + sel);
    s.selectedIndex = i; s.dispatchEvent(new Event('change', { bubbles: true }));
}"""


def _elegir(page, selector, texto):
    page.evaluate(ELEGIR, [selector, texto])


def _vista_nacional_intercambios(page, ubicacion="Jalisco"):
    """Lo que hace una persona en el panel: ubicacion, tipo de analisis y grupo industrial. Devuelve el grupo elegido."""
    page.wait_for_function("document.querySelectorAll('#nacional-ubicacion-select option').length > 5", timeout=30000)
    _elegir(page, "#nacional-ubicacion-select", ubicacion)
    page.wait_for_function("(() => { const s = document.getElementById('nacional-modo-select'); return !!s && s.offsetParent !== null && s.options.length > 1; })()", timeout=20000)
    _elegir(page, "#nacional-modo-select", "Intercambios (Flujos Industriales)")
    page.wait_for_function("""(() => { const c = document.getElementById('filter-buttons-container');
        return [...c.querySelectorAll('select')].some(s => s.offsetParent !== null && s.options[0] && s.options[0].textContent.includes('Grupo Industrial') && s.options.length > 1); })()""", timeout=30000)
    grupo = page.evaluate("""(() => { const s = [...document.querySelectorAll('#filter-buttons-container select')].find(x => x.options[0] && x.options[0].textContent.includes('Grupo Industrial'));
        s.selectedIndex = 1; s.dispatchEvent(new Event('change', { bubbles: true })); return s.options[1].textContent.trim(); })()""")
    page.wait_for_timeout(1500)
    return grupo


def _centros(page, ids):
    return page.evaluate("""ids => ids.map(id => { const r = document.getElementById(id).getBoundingClientRect();
        return { id, l: r.left, t: r.top, r: r.right, b: r.bottom, visible: r.width > 0 && r.height > 0 }; })""", ids)


def _se_tocan(a, b):
    return not (a["r"] <= b["l"] or b["r"] <= a["l"] or a["b"] <= b["t"] or b["b"] <= a["t"])


@pytest.mark.e2e
@pytest.mark.parametrize("ancho,alto", [(1440, 900), (1280, 720), (420, 800)])
def test_los_botones_monografia_e_infografia_estan_sobre_el_minimapa_y_no_en_la_barra(nueva_pagina, base_url, ancho, alto):
    page, errores = nueva_pagina(ancho, alto, reales=REALES)
    iniciar_visor(page, base_url)
    assert page.query_selector("#nav-monografia") is None, "«Monografía» ya no va en la barra horizontal"
    assert "Monografía" not in [t.strip() for t in page.eval_on_selector_all("#nav-bar .nav-button", "bs => bs.map(b => b.textContent)")]
    assert page.eval_on_selector("#mapa-btn-monografia", "b => b.textContent.trim()") == "Monografía"
    assert page.eval_on_selector("#mapa-btn-infografia", "b => b.textContent.trim()") == "Infografía"
    mono, info, mini = _centros(page, ["mapa-btn-monografia", "mapa-btn-infografia", "minimap-container"])
    assert mono["visible"] and info["visible"] and mini["visible"]
    # encima del mapa circular (ni encimados ni lejos) y dentro de la pantalla
    for b in (mono, info):
        assert 0 <= mini["t"] - b["b"] <= 24, (b, mini)
        assert b["l"] >= mini["l"] - 10 and b["r"] <= mini["r"] + 10 and b["l"] >= 0 and b["r"] <= ancho, (b, mini)
    assert not _se_tocan(mono, info)
    # tampoco tapan el boton «Datos duros» (que sube junto con las esferas) ni la barra de dibujo
    toggle = _centros(page, ["modulos-toggle"])[0]
    if toggle["visible"]:
        assert not _se_tocan(mono, toggle) and not _se_tocan(info, toggle), (toggle, mono, info)
    assert not any(_se_tocan(mono, p) or _se_tocan(info, p) for p in page.evaluate(
        "[...document.querySelectorAll('.leaflet-pm-toolbar')].map(e => { const r = e.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom }; }).filter(r => r.r > r.l)"))
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_sin_ubicacion_el_boton_abre_el_cuestionario_en_la_pregunta_de_ubicacion_sin_recargar_la_escala(nueva_pagina, base_url):
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    page.wait_for_function("document.querySelectorAll('#nacional-ubicacion-select option').length > 5", timeout=30000)
    page.evaluate(CONTAR_CARGAS)
    page.click("#mapa-btn-monografia")
    page.wait_for_selector(".mono-modal:not([hidden])")
    assert _pregunta(page) == "¿Qué ubicación geográfica?"
    assert page.evaluate("window.__cargas") == 0, "no debe recargar la escala que ya esta activa"
    assert page.eval_on_selector("#mono-atras", "b => !b.disabled")
    page.click("#mono-atras")                                    # y se puede volver a la pregunta de escala
    assert _pregunta(page) == "¿De qué escala quieres la monografía?"
    assert page.evaluate("document.querySelector('.mono-opcion input:checked').closest('label').textContent").startswith("Nacional")
    # en la escala Global no hay monografia: se abre desde la pregunta de escala
    page.click("#mono-cancelar")
    page.evaluate("loadLayer('mundial')")
    page.wait_for_timeout(1500)
    page.click("#mapa-btn-monografia")
    page.wait_for_selector(".mono-modal:not([hidden])")
    assert _pregunta(page) == "¿De qué escala quieres la monografía?"
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_con_la_vista_elegida_la_monografia_se_genera_directo_sin_cuestionario_ni_recargar(nueva_pagina, base_url, tmp_path):
    """Pide v0.4.1: «las monografías pueden generarse en automático sin pasar el manual nuevamente una vez ya está seleccionada la capa»."""
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    grupo = _vista_nacional_intercambios(page)
    page.evaluate(CONTAR_CARGAS)
    antes = page.evaluate("[...document.querySelectorAll('#filter-buttons-container select')].map(s => s.value)")
    with page.expect_download(timeout=120000) as d:
        page.click("#mapa-btn-monografia")
    _, info, texto = _pdf(tmp_path, d.value)
    plano = " ".join(texto.split())
    # sin cuestionario y sin tocar el visor
    assert page.evaluate("(() => { const m = document.querySelector('.mono-modal'); return !m || m.hidden; })()") is True
    assert page.evaluate("window.__cargas") == 0, "la monografia directa no debe recargar la escala"
    assert page.evaluate("[...document.querySelectorAll('#filter-buttons-container select')].map(s => s.value)") == antes, "los filtros elegidos deben quedar como estaban"
    # el PDF trae TODO lo que estaba elegido, incluido el parametro que «Generar con lo elegido» dejaba fuera
    assert re.search(r"Pages:\s+1\b", info) and "612 x 792" in info
    assert "ALCANCE: JALISCO" in plano and "Jalisco (CVE 14)" in plano and "Intercambios (Flujos Industriales)" in plano
    assert f"Grupo Industrial: {grupo}" in plano, (grupo, plano[:600])
    assert page.evaluate("document.getElementById('mono-toast').textContent").startswith("Monografía generada")
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_la_monografia_directa_devuelve_el_panel_plegado_a_como_estaba(nueva_pagina, base_url, tmp_path):
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    _vista_nacional_intercambios(page, "Nuevo León")
    plegado = "document.getElementById('left-sidebar-container').classList.contains('hidden-panel')"
    page.click("#sidebar-toggle-tab")                           # la persona pliega el panel para ver mas mapa
    page.wait_for_timeout(900)
    assert page.evaluate(plegado) is True
    with page.expect_download(timeout=120000) as d:
        page.click("#mapa-btn-monografia")
    _, info, texto = _pdf(tmp_path, d.value)
    assert "ALCANCE: NUEVO LEÓN" in " ".join(texto.split())
    page.wait_for_timeout(1200)
    assert page.evaluate(plegado) is True, "el panel que abrio la monografia para la captura debe volver a plegarse"
    # y un panel que la persona ya tenia abierto no se cierra
    page.click("#sidebar-toggle-tab")
    page.wait_for_timeout(900)
    with page.expect_download(timeout=120000):
        page.click("#mapa-btn-monografia")
    page.wait_for_timeout(1200)
    assert page.evaluate(plegado) is False
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_la_captura_trae_el_marco_normativo_y_el_mapa_con_lo_elegido(nueva_pagina, base_url):
    """La captura reiniciaba las animaciones con «animation: none» y las tarjetas del «Marco normativo», que nacen con opacidad 0 y la
    recuperan animando, salian invisibles: el PDF perdia informacion del panel."""
    pil = pytest.importorskip("PIL.Image")
    page, errores = nueva_pagina(1440, 900, reales=REALES)
    iniciar_visor(page, base_url)
    _vista_nacional_intercambios(page)
    page.wait_for_function("[...document.querySelectorAll('.legal-card')].some(e => e.getBoundingClientRect().width > 0)", timeout=15000)
    page.wait_for_timeout(1200)                                 # terminan las animaciones de entrada del panel
    tarjetas = page.evaluate("[...document.querySelectorAll('.legal-card')].map(e => { const r = e.getBoundingClientRect(); return { t: r.top, b: r.bottom, l: r.left, r: r.right, w: r.width, opacidad: getComputedStyle(e).opacity }; }).filter(t => t.w > 0)")
    assert len(tarjetas) >= 3 and all(t["opacidad"] == "1" for t in tarjetas), tarjetas
    vivo = pil.open(io.BytesIO(page.screenshot())).convert("RGB")
    cap = page.evaluate("AppMonografia._capturarPantalla().then(c => c.url)")
    im = pil.open(io.BytesIO(base64.b64decode(cap.split(",")[1]))).convert("RGB")
    k = im.width / 1440
    kv = vivo.width / 1440

    def tinta(img, escala, caja):
        z = img.crop((int(caja[0] * escala), int(caja[1] * escala), int(caja[2] * escala), int(caja[3] * escala)))
        b = z.tobytes()
        return sum(1 for i in range(0, len(b), 3) if max(b[i:i + 3]) > 150) / max(1, len(b) // 3)

    for t in tarjetas:
        # la barra de navegacion no entra en la captura: sus coordenadas bajan 40 px
        caja = (t["l"] + 10, t["t"] + 4, t["r"] - 10, t["b"] - 4)
        caja_cap = (caja[0], caja[1] - 40, caja[2], caja[3] - 40)
        assert tinta(im, k, caja_cap) > 0.4 * tinta(vivo, kv, caja) > 0, f"la tarjeta {t} sale vacia en la captura"
    # el mapa: la parte derecha de la pantalla (fuera del panel de 450 px) con sus capas, tan poblada como la pantalla en vivo
    def color(img, escala):
        z = img.crop((int(520 * escala), int(80 * escala), int(1250 * escala), int(700 * escala)))
        b = z.tobytes()
        return sum(1 for i in range(0, len(b), 3) if max(b[i:i + 3]) - min(b[i:i + 3]) > 60) / max(1, len(b) // 3)

    c_cap, c_vivo = color(im, k), color(vivo, kv)
    assert c_vivo > 0.0005, "la prueba no tiene capas que comparar"
    assert c_cap > 0.5 * c_vivo, f"el mapa de la captura trae menos informacion que la pantalla: {c_cap} frente a {c_vivo}"
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_si_html2canvas_no_llega_de_su_sitio_se_usa_el_respaldo_de_cdnjs(nueva_pagina, base_url):
    page, errores = nueva_pagina(1280, 800, reales=REALES)
    page.route("**/html2canvas.hertzen.com/**", lambda r: r.abort())
    iniciar_visor(page, base_url)
    assert page.evaluate("typeof html2canvas") == "undefined"
    cap = page.evaluate("AppMonografia._capturarPantalla().then(c => c && c.url)")
    assert cap and cap.startswith("data:image/jpeg"), "sin el sitio original, la captura debe salir con el respaldo"
    assert page.evaluate("typeof html2canvas") == "function"
    assert [e for e in _sin_ruido(errores) if "hertzen" not in e and "ERR_FAILED" not in e and "net::" not in e] == [], errores
