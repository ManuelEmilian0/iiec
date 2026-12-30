"""
Escala estatal: una gráfica de Chart.js que quedó sobre un canvas retirado del DOM no se actualiza.
Antes, `actualizarGraficaIsocrona` llamaba a update() sobre ella y Chart.js fallaba en getMaximumSize al cambiar de estado rápido.
"""
import pytest
from conftest import iniciar_visor

pytestmark = pytest.mark.e2e

SONDA = """() => {
  const crearCanvas = () => {
    const c = document.createElement('canvas');
    c.id = 'isocronaChart';
    document.body.appendChild(c);
    return c;
  };
  const datos = { datosPorIsocrona: { '0-15 min': { A: 1 }, '15-30 min': { A: 2 }, '30-60 min': { A: 3 } }, tiposArray: ['A'] };
  const resultado = {};
  const ejecutar = nombre => {
    try { actualizarGraficaIsocrona(); resultado[nombre] = 'ok'; } catch (e) { resultado[nombre] = String(e); }
  };
  window._isocronaChartData = datos;
  document.querySelectorAll('#isocronaChart').forEach(c => c.remove());

  // el panel se rehizo: la instancia anterior sigue sobre el canvas que salio del DOM, y hay un canvas nuevo con el mismo id
  const anterior = crearCanvas();
  isocronaChart = new Chart(anterior.getContext('2d'), { type: 'bar', data: { labels: [], datasets: [] } });
  const obsoleta = isocronaChart;
  anterior.remove();
  const vigente = crearCanvas();
  ejecutar('canvas_nuevo_sin_grafica');
  resultado.seDestruyoLaObsoleta = obsoleta.canvas === null || obsoleta.ctx === null;
  resultado.noQuedaGrafica = isocronaChart === null;

  // la grafica del canvas vigente sigue actualizandose
  isocronaChart = new Chart(vigente.getContext('2d'), { type: 'bar', data: { labels: [], datasets: [] } });
  const propia = isocronaChart;
  ejecutar('canvas_vigente');
  resultado.sigueSiendoLaPropia = isocronaChart === propia;
  resultado.etiquetas = propia.data.labels;
  return resultado;
}"""


def test_no_se_actualiza_una_grafica_de_isocronas_sobre_un_canvas_retirado(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    r = page.evaluate(SONDA)
    assert r["canvas_nuevo_sin_grafica"] == "ok", r
    assert r["seDestruyoLaObsoleta"] and r["noQuedaGrafica"], r
    assert r["canvas_vigente"] == "ok" and r["sigueSiendoLaPropia"], r
    assert r["etiquetas"] == ["0-15 min", "15-30 min", "30-60 min"], r
    assert errores == [], errores
