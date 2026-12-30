import pytest
from conftest import iniciar_visor

pytestmark = pytest.mark.e2e

ESTADO = """() => {
  const p = document.getElementById('left-sidebar-container'), t = document.getElementById('sidebar-toggle-tab');
  const r = t.getBoundingClientRect();
  return { panelCerrado: p.classList.contains('hidden-panel'), tabCerrada: t.classList.contains('hidden-btn'),
           aria: t.getAttribute('aria-expanded'), left: Math.round(r.left), right: Math.round(r.right), vw: innerWidth,
           vis: getComputedStyle(p).visibility, panelW: Math.round(p.getBoundingClientRect().width) };
}"""


@pytest.mark.parametrize("ancho,alto", [(1280, 800), (480, 800), (420, 800), (360, 640)])
def test_pestana_siempre_visible_y_alterna(nueva_pagina, base_url, ancho, alto):
    page, errores = nueva_pagina(ancho, alto)
    iniciar_visor(page, base_url)
    page.wait_for_timeout(700)                                  # termina la animacion de entrada
    ab = page.evaluate(ESTADO)                                  # el manual guiado abre el panel al iniciar
    assert ab["panelCerrado"] is False and ab["aria"] == "true"
    assert ab["left"] >= 0 and ab["right"] <= ab["vw"], f"BUG-01: pestaña fuera de pantalla {ab}"
    if ancho >= 482:
        assert ab["panelW"] == 450
    page.click("#sidebar-toggle-tab")                           # cerrar
    page.wait_for_timeout(700)
    ce = page.evaluate(ESTADO)
    assert ce["panelCerrado"] and ce["tabCerrada"] and ce["aria"] == "false" and ce["vis"] == "hidden"
    assert ce["left"] >= 0 and ce["right"] <= ce["vw"]
    page.click("#sidebar-toggle-tab")                           # volver a abrir
    page.wait_for_timeout(700)
    ab2 = page.evaluate(ESTADO)
    assert ab2["panelCerrado"] is False and ab2["tabCerrada"] is False and ab2["aria"] == "true"
    assert ab2["right"] <= ab2["vw"]
    assert errores == [], errores


def test_pestana_operable_con_teclado(nueva_pagina, base_url):
    page, _ = nueva_pagina(420, 800)
    iniciar_visor(page, base_url)
    page.wait_for_timeout(700)
    page.focus("#sidebar-toggle-tab")
    page.keyboard.press("Enter")
    page.wait_for_timeout(700)
    assert page.evaluate(ESTADO)["panelCerrado"] is True
    page.keyboard.press("Space")
    page.wait_for_timeout(700)
    assert page.evaluate(ESTADO)["panelCerrado"] is False
