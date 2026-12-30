"""v0.4.0: monografia en PDF de una hoja (cuestionario cerrado -> captura del visor -> PDF con fuentes APA 7)."""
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
    page.click("#nav-monografia")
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
    page.click("#nav-monografia")
    _responder(page, "Nacional")
    _esperar_pregunta(page, "¿Qué ubicación")
    page.click("#mono-atras")
    assert _pregunta(page) == "¿De qué escala quieres la monografía?"
    assert page.evaluate("document.querySelector('.mono-opcion input:checked') !== null"), "debe recordar la respuesta anterior"
    page.click("#mono-cancelar")
    assert page.evaluate("document.querySelector('.mono-modal').hidden") is True
    page.click("#nav-monografia")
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
    page.click("#nav-monografia")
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
    page.click("#nav-monografia")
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
    page.click("#nav-monografia")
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
