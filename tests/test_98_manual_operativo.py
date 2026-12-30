"""v0.4.0: manual operativo guiado (monografia e infografia): pantalla oscurecida, un componente encendido, cada clic avanza, «Omitir manual»."""
import pytest
from conftest import iniciar_visor

REALES = ("empresas/denue", "analisis/isocronas", "empresas/Vinculacion", "flujos/nacional")
FOCO = """() => { const f = document.querySelector('.manual-foco').getBoundingClientRect();
  return { l: f.left, t: f.top, r: f.right, b: f.bottom, sombra: getComputedStyle(document.querySelector('.manual-foco')).boxShadow }; }"""
RECT = "sel => { const e = document.querySelector(sel).getBoundingClientRect(); return { l: e.left, t: e.top, r: e.right, b: e.bottom }; }"


def _sin_ruido(errores):
    return [e for e in errores if "ReadPixels" not in e and "willReadFrequently" not in e]


def _paso(page):
    return page.inner_text(".manual-n")


def _pagina(nueva_pagina, base_url, ancho=1440, alto=900):
    page, errores = nueva_pagina(ancho, alto, reales=REALES)
    iniciar_visor(page, base_url)
    return page, errores


@pytest.mark.e2e
def test_el_manual_pregunta_la_ruta_y_cada_clic_lleva_al_siguiente_paso(nueva_pagina, base_url):
    page, errores = _pagina(nueva_pagina, base_url)
    page.click("#nav-manual")
    page.wait_for_selector(".manual-ruta")
    assert [b.get_attribute("data-ruta") for b in page.query_selector_all(".manual-ruta")] == ["monografia", "infografia"]
    assert page.evaluate("document.body.classList.contains('manual-activo')")
    page.click(".manual-ruta[data-ruta=monografia]")
    page.wait_for_selector("#manual-sig", state="visible")
    assert _paso(page) == "PASO 1 DE 6"
    # 1: el foco es el boton Monografia (sobre el minimapa) y todo lo demas queda oscurecido
    foco = page.evaluate(FOCO)
    boton = page.evaluate(RECT, "#mapa-btn-monografia")
    assert foco["l"] <= boton["l"] and foco["r"] >= boton["r"] and foco["b"] >= boton["b"], (foco, boton)
    assert "rgba(2, 8, 20, 0.8)" in foco["sombra"], foco["sombra"]
    # cada clic, en cualquier parte, avanza un paso
    for esperado in range(2, 7):
        page.mouse.click(700, 450)
        page.wait_for_function("n => document.querySelector('.manual-n') && document.querySelector('.manual-n').innerText === n", arg=f"PASO {esperado} DE 6")
        page.wait_for_selector("#manual-sig", state="visible")
    assert page.inner_text("#manual-sig") == "Terminar"
    page.mouse.click(700, 450)                              # el clic del ultimo paso cierra el manual
    page.wait_for_selector(".manual-capa", state="detached")
    assert page.query_selector(".manual-omitir") is None
    assert not page.evaluate("document.body.classList.contains('manual-activo')")
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_omitir_manual_cierra_en_cualquier_paso_y_es_homologo_del_entendido(nueva_pagina, base_url):
    page, errores = _pagina(nueva_pagina, base_url)
    page.evaluate("mostrarOnboarding()")
    page.wait_for_selector("#onboarding-cta", state="visible")
    estilo = """sel => { const s = getComputedStyle(document.querySelector(sel)), r = document.querySelector(sel).getBoundingClientRect();
        return { fondo: s.backgroundColor, radio: s.borderRadius, fuente: s.fontSize, peso: s.fontWeight, mayus: s.textTransform, pad: s.padding,
                 centro: Math.round(r.left + r.width / 2), fondoY: Math.round(window.innerHeight - r.bottom) }; }"""
    page.mouse.move(5, 5)                                   # sin el puntero encima ni transiciones de color a medias
    page.wait_for_timeout(400)
    entendido = page.evaluate(estilo, "#onboarding-cta")
    page.evaluate("cerrarOnboarding()")
    page.wait_for_selector("#onboarding-overlay", state="detached")
    page.evaluate("ManualOperativo.iniciar('monografia')")
    page.wait_for_selector("#manual-omitir")
    page.mouse.move(5, 5)
    page.wait_for_timeout(400)
    omitir = page.evaluate(estilo, ".manual-omitir")
    for k in ("fondo", "radio", "fuente", "peso", "mayus", "pad", "fondoY"):
        assert omitir[k] == entendido[k], (k, omitir, entendido)
    assert abs(omitir["centro"] - entendido["centro"]) <= 2
    page.mouse.click(700, 450)
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 2 DE 6'")
    page.click("#manual-omitir")
    assert page.query_selector(".manual-capa") is None and page.query_selector(".manual-omitir") is None
    assert page.evaluate("ManualOperativo.activo()") is False
    # volver a abrirlo no duplica nada
    page.evaluate("ManualOperativo.iniciar('monografia'); ManualOperativo.iniciar('monografia')")
    page.wait_for_selector("#manual-sig", state="visible")
    assert page.locator(".manual-capa").count() == 1 and page.locator(".manual-omitir").count() == 1
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_teclado_flechas_y_escape_y_el_foco_regresa(nueva_pagina, base_url):
    page, errores = _pagina(nueva_pagina, base_url)
    page.focus("#nav-manual")
    page.keyboard.press("Enter")
    page.wait_for_selector(".manual-ruta")
    page.keyboard.press("Enter")                            # el foco ya esta en la primera ruta (monografia)
    page.wait_for_selector("#manual-sig", state="visible")
    page.keyboard.press("ArrowRight")
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 2 DE 6'")
    page.wait_for_selector("#manual-sig", state="visible")
    page.keyboard.press("ArrowLeft")
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 1 DE 6'")
    page.keyboard.press("Escape")
    assert page.query_selector(".manual-capa") is None
    assert page.evaluate("document.activeElement && document.activeElement.id") == "nav-manual"
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_ruta_de_la_monografia_enciende_el_componente_de_cada_paso_y_cierra_abriendo_el_cuestionario(nueva_pagina, base_url):
    page, errores = _pagina(nueva_pagina, base_url)
    # con el panel lateral cerrado, el manual lo abre para mostrarlo
    if not page.evaluate("document.getElementById('left-sidebar-container').classList.contains('hidden-panel')"):
        page.click("#sidebar-toggle-tab")
        page.wait_for_timeout(800)
    page.evaluate("ManualOperativo.iniciar('monografia')")
    objetivos = {2: "#scale-box", 3: "#filter-container-box"}
    for n in range(1, 7):
        page.wait_for_function("n => document.querySelector('.manual-n') && document.querySelector('.manual-n').innerText === 'PASO ' + n + ' DE 6'", arg=n)
        page.wait_for_selector("#manual-sig", state="visible")
        page.wait_for_timeout(450)                          # termina de moverse el foco
        if n in objetivos:
            foco, caja = page.evaluate(FOCO), page.evaluate(RECT, objetivos[n])
            assert foco["l"] <= caja["l"] + 1 and foco["t"] <= caja["t"] + 1 and foco["r"] >= caja["r"] - 1 and foco["b"] >= caja["b"] - 1, (n, foco, caja)
        tarjeta = page.evaluate("(() => { const t = document.querySelector('.manual-tarjeta').getBoundingClientRect(); return [t.left, t.top, t.right, t.bottom, innerWidth, innerHeight]; })()")
        assert tarjeta[0] >= 0 and tarjeta[1] >= 0 and tarjeta[2] <= tarjeta[4] and tarjeta[3] <= tarjeta[5], (n, tarjeta)
        if n < 6:
            page.click("#manual-sig")
    page.wait_for_function("document.querySelectorAll('#nacional-ubicacion-select option').length > 5", timeout=30000)
    assert page.inner_text("#manual-cta") == "Generar con la vista actual"
    page.click("#manual-cta")                               # sin ubicacion elegida, el cuestionario se abre en la pregunta que falta
    page.wait_for_selector(".mono-modal:not([hidden])")
    assert page.query_selector(".manual-capa") is None
    assert page.inner_text(".mono-pregunta") == "¿Qué ubicación geográfica?"
    # y desde el cuestionario se vuelve al manual
    page.click("#mono-manual")
    page.wait_for_selector("#manual-sig", state="visible")
    assert page.evaluate("document.querySelector('.mono-modal').hidden") is True
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_ruta_de_la_infografia_empieza_en_el_boton_abre_la_escala_municipal_y_enciende_la_entidad(nueva_pagina, base_url):
    page, errores = _pagina(nueva_pagina, base_url)
    page.evaluate("ManualOperativo.iniciar('infografia')")
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 1 DE 7'")
    page.wait_for_selector("#manual-sig", state="visible")
    page.wait_for_timeout(450)
    # 1: el foco es el boton Infografia (sobre el minimapa) y la tarjeta ofrece abrir la lista de plantas
    foco, boton = page.evaluate(FOCO), page.evaluate(RECT, "#mapa-btn-infografia")
    assert foco["l"] <= boton["l"] and foco["r"] >= boton["r"] and foco["b"] >= boton["b"] and foco["t"] <= boton["t"], (foco, boton)
    assert page.inner_text("#manual-cta") == "Abrir la lista de plantas"
    page.click("#manual-sig")
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 2 DE 7'")
    page.wait_for_selector("#manual-sig", state="visible")
    page.click("#manual-sig")
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 3 DE 7'", timeout=20000)
    page.wait_for_selector("#manual-sig", state="visible")
    page.wait_for_timeout(500)
    assert page.evaluate("currentScaleType") == "municipio"
    foco, caja = page.evaluate(FOCO), page.evaluate(RECT, "#municipal-estado-select")
    assert foco["l"] <= caja["l"] + 1 and foco["r"] >= caja["r"] - 1 and foco["t"] <= caja["t"] + 1 and foco["b"] >= caja["b"] - 1, (foco, caja)
    # sin sesion, «Institucional» esta oculto: el paso se muestra al centro, sin foco, y no se rompe
    for _ in range(3):
        page.click("#manual-sig")
        page.wait_for_selector("#manual-sig", state="visible")
        page.wait_for_timeout(300)
    assert page.inner_text(".manual-n") == "PASO 6 DE 7"
    assert page.evaluate("document.querySelector('.manual-foco').classList.contains('manual-foco-sin')") is True
    page.click("#manual-sig")
    page.wait_for_function("document.querySelector('.manual-n').innerText === 'PASO 7 DE 7'")
    page.wait_for_selector("#manual-cta", state="visible")
    page.click("#manual-cta")                               # lleva al manual de la monografia
    page.wait_for_function("document.querySelector('.manual-titulo') && document.querySelector('.manual-titulo').textContent === 'Empieza aquí'")
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
def test_la_tarjeta_del_manual_abre_la_lista_de_plantas(nueva_pagina, base_url):
    page, errores = _pagina(nueva_pagina, base_url)
    page.evaluate("ManualOperativo.iniciar('infografia')")
    page.wait_for_selector("#manual-cta", state="visible")
    page.click("#manual-cta")
    page.wait_for_selector("#infog-selector:not([hidden])")
    assert page.query_selector(".manual-capa") is None
    assert _sin_ruido(errores) == [], errores


@pytest.mark.e2e
@pytest.mark.parametrize("ancho,alto", [(390, 800), (1024, 700)])
@pytest.mark.parametrize("ruta,pasos", [("monografia", 6), ("infografia", 7)])
def test_el_manual_cabe_en_pantallas_chicas(nueva_pagina, base_url, ancho, alto, ruta, pasos):
    page, errores = _pagina(nueva_pagina, base_url, ancho, alto)
    page.evaluate(f"ManualOperativo.iniciar('{ruta}')")
    for n in range(1, pasos + 1):
        page.wait_for_function("([n, p]) => document.querySelector('.manual-n') && document.querySelector('.manual-n').innerText === 'PASO ' + n + ' DE ' + p", arg=[n, pasos])
        page.wait_for_selector("#manual-sig", state="visible")
        page.wait_for_timeout(300)
        t = page.evaluate("(() => { const t = document.querySelector('.manual-tarjeta').getBoundingClientRect(), o = document.querySelector('.manual-omitir').getBoundingClientRect(); return { l: t.left, t: t.top, r: t.right, b: t.bottom, ob: o.top, w: innerWidth, h: innerHeight }; })()")
        assert t["l"] >= 0 and t["r"] <= t["w"] and t["t"] >= 0 and t["b"] <= t["h"], (n, t)
        if n < pasos:
            page.click("#manual-sig")
    page.click("#manual-omitir")
    assert _sin_ruido(errores) == [], errores
