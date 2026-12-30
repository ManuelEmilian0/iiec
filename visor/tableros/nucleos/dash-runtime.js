/*
 * dash-runtime.js — implementación mínima y autónoma de la API `dash` que usa el visor.
 *
 * El visor se escribió para el entorno de tableros de Claude, que provee el objeto global `dash`.
 * Este archivo reproduce solo la parte de esa API que el visor usa, para que corra en cualquier
 * servidor web estático o dentro de un portal (iframe, portlet o componente):
 *
 *   dash.data(id)            → { status: 'loading' | 'ok' | 'error' | 'missing', data, columns }
 *   dash.calc(id, {inputs, fn, title, description})   cálculo derivado, perezoso y en caché
 *   dash.draw(name, fn)      dibuja cada elemento [data-draw="name"]
 *   dash.onData(fn)          se ejecuta antes de los dibujos en cada actualización
 *   dash.params() / dash.setParams(obj) / dash.resetParams()   filtros; se guardan en el hash de la URL
 *   dash.colors              paleta de series
 *   dash.setLink(), dash.refresh()   no operativos aquí
 *
 * Los conjuntos de datos se declaran en window.DASH_DATASETS = { id: 'ruta/al/archivo.json' }.
 * Cada archivo es { rows: [...], meta: [...] } o un arreglo de filas.
 */
(function () {
  const fuentes = window.DASH_DATASETS || {};
  const estado = {};          // id → { status, data, columns, meta }
  const calcs = {};           // id → { inputs, fn, ... }
  const cacheCalc = {};       // id → { status, data }
  const dibujos = [];         // [name, fn]
  const alCambiar = [];
  let params = {};
  try { params = JSON.parse(decodeURIComponent((location.hash.match(/p=([^&]*)/) || [])[1] || '%7B%7D')); } catch (e) { params = {}; }

  const dash = window.dash = {
    colors: window.DASH_COLORS || ['#2a6fdb', '#d9822b', '#3a9d6a', '#8e5bd0', '#c2477a', '#5c8f9e', '#a2873a', '#6b6b6b'],
    params: () => Object.assign({}, params),
    setParams: (o) => {
      Object.keys(o).forEach((k) => { if (o[k] == null) delete params[k]; else params[k] = o[k]; });
      try { history.replaceState(null, '', '#p=' + encodeURIComponent(JSON.stringify(params))); } catch (e) { /* sin historial */ }
      invalidar(); programar();
    },
    resetParams: () => { params = {}; invalidar(); programar(); },
    data: (id) => {
      if (fuentes[id]) { cargar(id); return estado[id]; }
      if (calcs[id]) return calcular(id);
      return { status: 'missing', data: [], message: 'Conjunto no declarado: ' + id };
    },
    calc: (id, o) => { calcs[id] = o; },
    loader: () => {},
    onData: (fn) => { alCambiar.push(fn); try { fn(); } catch (e) { console.error('onData', e); } },
    draw: (name, fn) => {
      if (typeof fn === 'function') dibujos.push([name, fn]);
      else if (fn && fn.update) dibujos.push([name, (el) => { if (!el.__m) el.__m = fn.mount ? fn.mount(el) : null; fn.update(el, el.__m); }]);
      else if (!fn) programar();
    },
    setLink: () => {}, refresh: () => {}
  };

  function cargar(id) {
    if (estado[id]) return;
    estado[id] = { status: 'loading', data: [] };
    fetch(fuentes[id]).then((r) => { if (!r.ok) throw new Error(r.status + ' ' + r.statusText); return r.json(); })
      .then((j) => {
        const rows = Array.isArray(j) ? j : (j.rows || j.data || []);
        estado[id] = { status: 'ok', data: rows, columns: rows.length ? Object.keys(rows[0]) : [], meta: j.meta || null };
        invalidar(); programar();
      })
      .catch((e) => { estado[id] = { status: 'error', data: [], message: String(e) }; console.error('Datos ' + id, e); programar(); });
  }

  function calcular(id) {
    if (cacheCalc[id]) return cacheCalc[id];
    const c = calcs[id];
    const ins = c.inputs.map((i) => dash.data(i));
    if (ins.some((d) => d.status === 'error' || d.status === 'missing')) return (cacheCalc[id] = { status: 'error', data: null });
    if (ins.some((d) => d.status !== 'ok')) return { status: 'loading', data: null };
    try { cacheCalc[id] = { status: 'ok', data: c.fn(...ins.map((d) => d.data)) }; }
    catch (e) { console.error('calc ' + id, e); cacheCalc[id] = { status: 'error', data: null, message: String(e) }; }
    return cacheCalc[id];
  }
  function invalidar() { Object.keys(cacheCalc).forEach((k) => delete cacheCalc[k]); }

  let pendiente = false;
  function programar() { if (pendiente) return; pendiente = true; requestAnimationFrame(() => { pendiente = false; ejecutar(); }); }
  function ejecutar() {
    alCambiar.forEach((f) => { try { f(); } catch (e) { console.error('onData', e); } });
    dibujos.forEach(([n, f]) => document.querySelectorAll('[data-draw="' + n + '"]').forEach((el) => {
      if (el.closest('[hidden]')) return;            // como en el entorno original: lo oculto no se dibuja
      try { f(el); } catch (e) { console.error('draw ' + n, e); }
    }));
  }
  window.addEventListener('DOMContentLoaded', programar);
  let ancho = window.innerWidth;
  window.addEventListener('resize', () => { if (Math.abs(window.innerWidth - ancho) > 4) { ancho = window.innerWidth; programar(); } });
  window.addEventListener('hashchange', () => {
    try { params = JSON.parse(decodeURIComponent((location.hash.match(/p=([^&]*)/) || [])[1] || '%7B%7D')); } catch (e) { /* hash ajeno */ }
    invalidar(); programar();
  });
})();
