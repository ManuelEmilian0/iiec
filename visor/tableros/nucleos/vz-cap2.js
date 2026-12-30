/* Capítulo 2 · Comparador de series por rama: medida alternable, hasta dos series, rango de años con selector y cepillo */
Object.assign(VZ.DEF, { cap2: 'series', c2_med: 'saldo_mmd', c2_a: '3344', c2_b: '3361', c2_ini: 2003, c2_fin: 2025, c2_esc: 'valor', c2_hm: 'comun' });
window.VZC2 = {
  MED: {
    saldo_mmd: { n: 'Saldo comercial', u: 'mil millones de dólares', div: true, suma: true },
    X_mmd: { n: 'Exportaciones', u: 'mil millones de dólares', suma: true },
    M_mmd: { n: 'Importaciones', u: 'mil millones de dólares', suma: true },
    saldo_n: { n: 'Saldo normalizado', u: '% del comercio de la serie', div: true }
  },
  COL: (s) => s === 'B' ? dash.colors[3] : dash.colors[2],
  rango: (p) => [Math.min(p.c2_ini, p.c2_fin), Math.max(p.c2_ini, p.c2_fin)],
  fmt: (v, med, d) => v == null || isNaN(v) ? '—' : (VZC2.MED[med] && VZC2.MED[med].div ? VZ.signed(v, d == null ? 1 : d) : VZ.num(v, d == null ? 1 : d)),
  corto: (nombre, n) => { const k = n || 34; return nombre.length > k ? nombre.slice(0, Math.max(4, k - 1)) + '…' : nombre; }
};

dash.calc('c2_base', {
  title: 'Comercio por rama y por núcleo, con saldo normalizado',
  description: 'Exportaciones, importaciones y saldo de cada rama y de cada núcleo (sin 3352), en miles de millones de dólares FOB corrientes; saldo normalizado = 100 · (X − M)/(X + M).',
  inputs: ['saldo_ramas', 'comercio_nucleos'],
  fn: (saldo_ramas, comercio_nucleos) => {
    const sn = (x, m) => (x + m) > 0 ? Math.round(1000 * (x - m) / (x + m)) / 10 : null;
    const nomN = { Ambos: 'Ambos núcleos', Automotriz: 'Industria automotriz (núcleo)', SEIT: 'SEIT (núcleo, mercancías)' };
    const n = comercio_nucleos.map((d) => ({ clave: 'N:' + d.nucleo, nombre: nomN[d.nucleo] || d.nucleo, nucleo: d.nucleo, tipo: 'Núcleo', anio: d.anio,
      X_mmd: d.X_mmd, M_mmd: d.M_mmd, saldo_mmd: d.saldo_mmd, saldo_n: sn(d.X_mmd, d.M_mmd) }));
    const r = saldo_ramas.map((d) => ({ clave: d.rama, nombre: d.rama + ' ' + d.nombre, nucleo: d.nucleo, tipo: 'Rama', anio: d.anio,
      X_mmd: d.X_mmd, M_mmd: d.M_mmd, saldo_mmd: d.saldo_mmd, saldo_n: sn(d.X_mmd || 0, d.M_mmd || 0) }));
    return n.concat(r);
  }
});

dash.calc('c2_resumen', {
  title: 'Resumen de las series comparadas en el periodo elegido',
  description: 'Para la serie A y la serie B: valor al inicio y al final del periodo, cambio, tasa de crecimiento media anual (exportaciones e importaciones), suma del periodo (montos) y promedio.',
  inputs: ['c2_base'],
  fn: (c2_base) => {
    const p = VZ.p(); const [ini, fin] = VZC2.rango(p); const med = p.c2_med;
    return [['A', p.c2_a], ['B', p.c2_b]].filter(([, c]) => c).map(([serie, clave]) => {
      const rs = c2_base.filter((d) => d.clave === clave && d.anio >= ini && d.anio <= fin && d[med] != null).sort((a, b) => a.anio - b.anio);
      if (!rs.length) return { serie, clave, nombre: clave };
      const r1 = (x) => x == null ? null : Math.round(x * 10) / 10;
      const a = rs[0], z = rs[rs.length - 1], n = z.anio - a.anio;
      const crece = !VZC2.MED[med].div && a[med] > 0 && n > 0;
      return {
        serie, clave, nombre: a.nombre, anio_ini: a.anio, anio_fin: z.anio, v_ini: a[med], v_fin: z[med],
        cambio: Math.round((z[med] - a[med]) * 1000) / 1000,
        cambio_pct: crece ? r1(100 * (z[med] / a[med] - 1)) : null,
        tcma: crece ? r1(100 * (Math.pow(z[med] / a[med], 1 / n) - 1)) : null,
        acum: VZC2.MED[med].suma ? Math.round(d3.sum(rs, (d) => d[med]) * 10) / 10 : null,
        prom: r1(d3.mean(rs, (d) => d[med]))
      };
    });
  }
});

/* Selectores de serie */
function vzC2Opciones(sel, conNinguna, clave) {
  const d = dash.data('c2_base');
  const rows = d.status === 'ok' && d.data ? d.data : [];
  const vistas = new Map(); rows.forEach((r) => { if (!vistas.has(r.clave)) vistas.set(r.clave, r); });
  const grupos = [['Núcleos', (r) => r.tipo === 'Núcleo'], ['Ramas de la industria automotriz', (r) => r.tipo === 'Rama' && r.nucleo === 'Automotriz'], ['Ramas del SEIT', (r) => r.tipo === 'Rama' && r.nucleo === 'SEIT']];
  const hijos = conNinguna ? [new Option('Ninguna (una sola serie)', '')] : [];
  grupos.forEach(([t, f]) => {
    const g = document.createElement('optgroup'); g.label = t;
    [...vistas.values()].filter(f).forEach((r) => g.appendChild(new Option(r.nombre, r.clave)));
    if (g.children.length) hijos.push(g);
  });
  sel.replaceChildren(...hijos);
  sel.value = clave;
}
dash.draw('sel-c2-a', (sel) => { const p = VZ.p(); vzC2Opciones(sel, false, p.c2_a); sel.onchange = () => dash.setParams({ c2_a: sel.value }); });
dash.draw('sel-c2-b', (sel) => { const p = VZ.p(); vzC2Opciones(sel, true, p.c2_b); sel.onchange = () => dash.setParams({ c2_b: sel.value }); });

/* Tarjetas del periodo */
dash.draw('c2-kpis', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar la balanza comercial.'); return; }
  if (!VZ.ok('c2_resumen')) return;
  const p = VZ.p(); const med = VZC2.MED[p.c2_med];
  dash.data('c2_resumen').data.forEach((r) => {
    const card = document.createElement('div'); card.className = 'vz-c2-kpi';
    const h = document.createElement('p'); h.className = 'h';
    const sw = document.createElement('i'); sw.style.background = VZC2.COL(r.serie); h.appendChild(sw);
    h.appendChild(document.createTextNode('Serie ' + r.serie + ' · ' + r.nombre)); card.appendChild(h);
    if (r.v_ini == null) { const e = document.createElement('p'); e.className = 'vz-empty'; e.textContent = 'Sin datos de esta medida en el periodo.'; card.appendChild(e); el.appendChild(card); return; }
    const g = document.createElement('div'); g.className = 'g';
    const item = (label, campo, txt, sub) => {
      const d = document.createElement('div');
      const l = document.createElement('p'); l.className = 'l'; l.textContent = label; d.appendChild(l);
      const v = document.createElement('p'); v.className = 'v'; v.textContent = txt;
      v.setAttribute('data-source', 'c2_resumen'); v.setAttribute('data-field', campo); v.setAttribute('data-where', 'serie=' + r.serie); d.appendChild(v);
      if (sub) { const s = document.createElement('p'); s.className = 's'; s.textContent = sub; d.appendChild(s); }
      g.appendChild(d);
    };
    item(String(r.anio_ini), 'v_ini', VZC2.fmt(r.v_ini, p.c2_med), med.u);
    item(String(r.anio_fin), 'v_fin', VZC2.fmt(r.v_fin, p.c2_med), med.u);
    item('Cambio ' + r.anio_ini + '–' + r.anio_fin, 'cambio', VZ.signed(r.cambio, 1), med.div && p.c2_med === 'saldo_n' ? 'puntos' : med.u);
    if (r.tcma != null) item('Crecimiento medio anual', 'tcma', VZ.signed(r.tcma, 1) + ' %', 'tasa compuesta');
    if (r.acum != null) item('Suma del periodo', 'acum', VZC2.fmt(r.acum, p.c2_med), med.u);
    else item('Promedio del periodo', 'prom', VZC2.fmt(r.prom, p.c2_med), med.u);
    card.appendChild(g); el.appendChild(card);
  });
});

/* Gráfica principal: una o dos series en el rango elegido */
dash.draw('c2-series', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar la balanza comercial.'); return; }
  if (!VZ.ok('c2_base')) return;
  const p = VZ.p(); const [ini, fin] = VZC2.rango(p); const mk = p.c2_med; const med = VZC2.MED[mk];
  const indice = p.c2_esc === 'indice' && !med.div;
  const base = dash.data('c2_base').data;
  const series = [['A', p.c2_a], ['B', p.c2_b]].filter(([, c]) => c).map(([s, c]) => {
    const rs = base.filter((d) => d.clave === c && d.anio >= ini && d.anio <= fin && d[mk] != null).sort((a, b) => a.anio - b.anio);
    const b0 = rs.length ? rs[0][mk] : null;
    return { s, c, nombre: rs.length ? rs[0].nombre : c, pts: rs.map((d) => ({ x: d.anio, y: indice ? (b0 > 0 ? 100 * d[mk] / b0 : null) : d[mk] })).filter((d) => d.y != null) };
  });
  const all = series.flatMap((s) => s.pts);
  if (!all.length) { VZ.msg(el, 'Sin datos de esta medida para las series y el periodo elegidos.'); return; }
  const leg = document.createElement('div'); leg.className = 'vz-legend';
  series.forEach((s) => { const sp = document.createElement('span'); const i = document.createElement('i'); i.style.background = VZC2.COL(s.s); sp.appendChild(i); sp.appendChild(document.createTextNode(s.s + ' · ' + s.nombre)); leg.appendChild(sp); });
  el.appendChild(leg);
  const W = Math.max(280, el.clientWidth - 22), H = 330;
  const ext = d3.extent(all, (d) => d.y);
  const y = d3.scaleLinear().domain(indice ? [Math.min(ext[0], 100), Math.max(ext[1], 100)] : [Math.min(0, ext[0]), Math.max(0, ext[1])]).nice(6);
  const fy = (v) => indice ? VZ.num(v, 0) : (med.div ? VZ.signed(v, Math.abs(y.domain()[1] - y.domain()[0]) < 10 ? 1 : 0) : VZ.num(v, Math.abs(y.domain()[1] - y.domain()[0]) < 10 ? 1 : 0));
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', med.n + (indice ? ' (índice, ' + ini + ' = 100)' : '') + ' de ' + series.map((s) => s.nombre).join(' y ') + ', ' + ini + ' a ' + fin);
  const probe = svg.append('g'); let wl = 0, we = 0;
  probe.selectAll('text.t').data(y.ticks(6).map(fy)).join('text').attr('class', 't').text((d) => d).each(function () { wl = Math.max(wl, this.getComputedTextLength()); });
  series.forEach((s) => { if (s.pts.length) probe.append('text').text(s.c.replace('N:', '') + ' ' + fy(s.pts[s.pts.length - 1].y)).each(function () { we = Math.max(we, this.getComputedTextLength()); }); });
  probe.remove();
  const m = { t: 14, r: Math.ceil(we) + 14, b: 26, l: Math.ceil(wl) + 12 };
  const x = d3.scaleLinear().domain(ini === fin ? [ini - 0.5, fin + 0.5] : [ini, fin]).range([m.l, W - m.r]);
  y.range([H - m.b, m.t]);
  const span = fin - ini, maxT = Math.max(2, Math.floor((W - m.l - m.r) / 46));
  const paso = Math.max(1, Math.ceil((span + 1) / maxT));
  const ticks = d3.range(ini, fin + 1).filter((v) => (v - ini) % paso === 0);
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues(ticks).tickFormat(d3.format('d')).tickSizeOuter(0));
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(6).tickFormat(fy).tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove());
  const ref = indice ? 100 : 0;
  if (y.domain()[0] <= ref && y.domain()[1] >= ref) svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(ref)).attr('y2', y(ref)).style('stroke', 'var(--color-fg-muted)').attr('stroke-width', 1);
  if (ini < 2018 && fin > 2018) svg.append('line').attr('x1', x(2018)).attr('x2', x(2018)).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '4 3');
  if (series.length === 2 && !indice) {
    const a = new Map(series[0].pts.map((d) => [d.x, d.y])), b = new Map(series[1].pts.map((d) => [d.x, d.y]));
    const both = [...a.keys()].filter((k) => b.has(k)).sort((u, v) => u - v).map((k) => ({ x: k, a: a.get(k), b: b.get(k) }));
    svg.append('path').datum(both).attr('d', d3.area().x((d) => x(d.x)).y0((d) => y(d.a)).y1((d) => y(d.b))).style('fill', 'var(--color-fg-muted)').attr('opacity', 0.1);
  }
  const placed = [];
  series.forEach((s) => {
    const col = VZC2.COL(s.s);
    svg.append('path').datum(s.pts).attr('fill', 'none').style('stroke', col).attr('stroke-width', 2.25).attr('d', d3.line().x((d) => x(d.x)).y((d) => y(d.y)));
    svg.append('g').selectAll('circle').data(s.pts).join('circle').attr('cx', (d) => x(d.x)).attr('cy', (d) => y(d.y)).attr('r', s.pts.length > 14 ? 2.6 : 3.6)
      .style('fill', col).style('stroke', 'var(--color-bg)').attr('stroke-width', 1.5);
    const z = s.pts[s.pts.length - 1]; if (!z) return;
    let ly = y(z.y); placed.forEach((q) => { if (Math.abs(q - ly) < 13) ly = q + (ly >= q ? 13 : -13); }); placed.push(ly);
    svg.append('text').attr('x', x(z.x) + 7).attr('y', ly).attr('dy', '0.35em').style('fill', 'var(--color-fg)').style('font-weight', 600).text(s.c.replace('N:', '') + ' ' + fy(z.y));
  });
  const tip = VZ.tip(el);
  const years = [...new Set(all.map((d) => d.x))].sort((u, v) => u - v);
  const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--color-fg-muted)').attr('opacity', 0);
  svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', Math.max(1, W - m.l - m.r)).attr('height', H - m.t - m.b).attr('fill', 'transparent')
    .on('mousemove', (ev) => {
      const [px] = d3.pointer(ev);
      const yr = years.reduce((u, v) => (Math.abs(x(v) - px) < Math.abs(x(u) - px) ? v : u));
      guide.attr('x1', x(yr)).attr('x2', x(yr)).attr('opacity', 0.6);
      const lines = [[med.n + (indice ? ' · índice ' + ini + ' = 100' : '') + ' · ' + yr, null]];
      const vals = series.map((s) => { const q = s.pts.find((d) => d.x === yr); if (q) lines.push([s.s + ' · ' + VZC2.corto(s.nombre), indice ? VZ.num(q.y, 1) : VZC2.fmt(q.y, mk, 2) + (mk === 'saldo_n' ? ' %' : '')]); return q ? q.y : null; });
      if (vals.length === 2 && vals[0] != null && vals[1] != null && !indice) lines.push(['Diferencia A − B', VZ.signed(vals[0] - vals[1], 2) + (mk === 'saldo_n' ? ' puntos' : '')]);
      tip.show(ev, lines);
    })
    .on('mouseleave', () => { guide.attr('opacity', 0); tip.hide(); });
});

/* Cepillo de periodo: arrastra sobre la serie completa para elegir de tal año a tal año */
dash.draw('c2-brush', (el) => {
  VZ.clear(el);
  if (!VZ.ok('c2_base')) return;
  const p = VZ.p(); const [ini, fin] = VZC2.rango(p); const mk = p.c2_med;
  const base = dash.data('c2_base').data;
  const yrs = d3.extent(base, (d) => d.anio);
  const W = Math.max(280, el.clientWidth - 22), H = 64, m = { l: 16, r: 18, t: 6, b: 18 };
  const x = d3.scaleLinear().domain(yrs).range([m.l, W - m.r]);
  const series = [p.c2_a, p.c2_b].filter(Boolean).map((c, k) => ({ k, pts: base.filter((d) => d.clave === c && d[mk] != null).sort((a, b) => a.anio - b.anio) }));
  const all = series.flatMap((s) => s.pts.map((d) => d[mk]));
  const y = d3.scaleLinear().domain([Math.min(0, d3.min(all) || 0), Math.max(0, d3.max(all) || 1)]).range([H - m.b, m.t]);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Selector del periodo: ' + ini + ' a ' + fin + ' dentro de ' + yrs[0] + '–' + yrs[1]);
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues(d3.range(yrs[0], yrs[1] + 1).filter((v) => (v - yrs[0]) % (W < 520 ? 5 : 2) === 0)).tickFormat(d3.format('d')).tickSizeOuter(0));
  series.forEach((s) => svg.append('path').datum(s.pts).attr('fill', 'none').style('stroke', VZC2.COL(s.k ? 'B' : 'A')).attr('stroke-width', 1.4).attr('opacity', 0.8)
    .attr('d', d3.line().x((d) => x(d.anio)).y((d) => y(d[mk]))));
  const br = d3.brushX().extent([[m.l, m.t], [W - m.r, H - m.b]])
    .on('end', (ev) => {
      if (!ev.sourceEvent) return;
      if (!ev.selection) { dash.setParams({ c2_ini: yrs[0], c2_fin: yrs[1] }); return; }
      let [a, b] = ev.selection.map((v) => Math.round(x.invert(v)));
      if (a === b) b = Math.min(yrs[1], a + 1);
      dash.setParams({ c2_ini: a, c2_fin: b });
    });
  const g = svg.append('g').attr('class', 'vz-brush').call(br);
  g.call(br.move, [x(ini), x(fin)]);
});

/* Mapa de calor rama × año */
dash.draw('c2-calor', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar la balanza comercial.'); return; }
  if (!VZ.ok('c2_base')) return;
  const p = VZ.p(); const [ini, fin] = VZC2.rango(p); const mk = p.c2_med; const med = VZC2.MED[mk];
  const base = dash.data('c2_base').data.filter((d) => d.anio >= ini && d.anio <= fin);
  const anios = d3.range(ini, fin + 1);
  const filas = [];
  [['Automotriz', 'Industria automotriz'], ['SEIT', 'SEIT']].forEach(([n, t]) => {
    filas.push({ cab: t + ' · núcleo', clave: 'N:' + n, nucleo: n, tot: true });
    const rs = [...new Set(base.filter((d) => d.tipo === 'Rama' && d.nucleo === n).map((d) => d.clave))];
    const ult = (c) => { const q = base.filter((d) => d.clave === c && d[mk] != null).sort((a, b) => b.anio - a.anio)[0]; return q ? q[mk] : 0; };
    rs.sort((a, b) => ult(b) - ult(a)).forEach((c) => filas.push({ clave: c, nucleo: n, nombre: base.find((d) => d.clave === c).nombre }));
  });
  const val = new Map(base.map((d) => [d.clave + '|' + d.anio, d[mk]]));
  const W = Math.max(300, el.clientWidth - 22), rh = 22;
  const svg0 = d3.select(el).append('svg').attr('height', 0);
  let wl = 0; filas.forEach((f) => svg0.append('text').text(VZC2.corto(f.cab || f.nombre)).each(function () { wl = Math.max(wl, this.getComputedTextLength()); }));
  svg0.remove();
  const l = Math.min(Math.ceil(wl) + 12, W * 0.42), top = 20;
  const nc = wl + 12 > l ? Math.floor(34 * (l - 14) / wl) : 34;
  const cw = (W - l) / anios.length, H = top + filas.length * rh + 4;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Mapa de calor de ' + med.n + ' por rama y año, ' + ini + ' a ' + fin);
  const paso = cw < 26 ? (cw < 14 ? 5 : 2) : 1;
  anios.forEach((a, j) => { if ((a - ini) % paso === 0) svg.append('text').attr('x', l + j * cw + cw / 2).attr('y', 12).attr('text-anchor', 'middle').style('font-size', '11px').text(String(a)); });
  const maxFila = new Map(filas.map((f) => [f.clave, d3.max(anios, (a) => Math.abs(val.get(f.clave + '|' + a) || 0)) || 1]));
  const maxRamas = d3.max(filas.filter((f) => !f.tot), (f) => maxFila.get(f.clave)) || 1;
  const maxTot = d3.max(filas.filter((f) => f.tot), (f) => maxFila.get(f.clave)) || 1;
  const pos = med.div ? 'var(--color-ok)' : dash.colors[2], neg = 'var(--color-bad)';
  const fill = (v, f) => {
    if (v == null) return 'transparent';
    const mx = p.c2_hm === 'fila' ? maxFila.get(f.clave) : (f.tot ? maxTot : maxRamas);
    const t = Math.min(1, Math.sqrt(Math.abs(v) / mx));
    return `color-mix(in oklab, ${v >= 0 ? pos : neg} ${Math.round(8 + 82 * t)}%, var(--color-panel))`;
  };
  const tip = VZ.tip(el);
  filas.forEach((f, i) => {
    const y0 = top + i * rh;
    const sel = f.clave === p.c2_a ? 'A' : f.clave === p.c2_b ? 'B' : null;
    const g = svg.append('g').style('cursor', 'pointer').attr('tabindex', 0).attr('role', 'button').attr('aria-label', 'Usar ' + (f.cab || f.nombre) + ' como serie A')
      .on('click', (ev) => dash.setParams(ev.shiftKey || ev.metaKey || ev.ctrlKey ? { c2_b: f.clave } : { c2_a: f.clave }))
      .on('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); dash.setParams({ c2_a: f.clave }); } });
    if (f.tot && i) svg.append('line').attr('x1', 0).attr('x2', W).attr('y1', y0 - 1).attr('y2', y0 - 1).style('stroke', 'var(--color-border-line)');
    g.append('text').attr('x', l - 8).attr('y', y0 + rh / 2).attr('dy', '0.35em').attr('text-anchor', 'end')
      .style('font-weight', f.tot || sel ? 600 : 400).style('fill', sel ? VZC2.COL(sel) : 'var(--color-fg)').text((sel ? sel + ' · ' : '') + VZC2.corto(f.cab || f.nombre, sel ? nc - 5 : nc));
    anios.forEach((a, j) => {
      const v = val.get(f.clave + '|' + a);
      const t = v == null ? 0 : Math.sqrt(Math.abs(v) / (p.c2_hm === 'fila' ? maxFila.get(f.clave) : (f.tot ? maxTot : maxRamas)));
      g.append('rect').attr('x', l + j * cw + 0.5).attr('y', y0 + 1).attr('width', Math.max(1, cw - 1)).attr('height', rh - 2).attr('rx', 2).style('fill', fill(v, f))
        .on('mousemove', (ev) => tip.show(ev, [[(f.cab || f.nombre) + ' · ' + a, null], [med.n, v == null ? 'sin dato' : VZC2.fmt(v, mk, 2) + ' ' + (mk === 'saldo_n' ? '%' : 'mil millones')], ['Clic: serie A · Mayús+clic: serie B', null]]))
        .on('mouseleave', () => tip.hide());
      if (cw >= 34 && v != null) g.append('text').attr('x', l + j * cw + cw / 2).attr('y', y0 + rh / 2).attr('dy', '0.35em').attr('text-anchor', 'middle').attr('pointer-events', 'none')
        .style('font-size', '10px').style('fill', t > 0.62 ? 'var(--color-panel)' : 'var(--color-fg)').text(VZ.num(v, Math.abs(v) < 10 ? 1 : 0));
    });
    if (sel) svg.append('rect').attr('x', l).attr('y', y0 + 0.5).attr('width', W - l).attr('height', rh - 1).attr('fill', 'none').style('stroke', VZC2.COL(sel)).attr('stroke-width', 1.5).attr('rx', 3);
  });
});

/* Ranking del periodo: valor al inicio y al final de cada rama */
dash.draw('c2-rank', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar la balanza comercial.'); return; }
  if (!VZ.ok('c2_base')) return;
  const p = VZ.p(); const [ini, fin] = VZC2.rango(p); const mk = p.c2_med; const med = VZC2.MED[mk];
  const base = dash.data('c2_base').data.filter((d) => d.tipo === 'Rama');
  const v = (c, a) => { const q = base.find((d) => d.clave === c && d.anio === a); return q ? q[mk] : null; };
  const rows = [...new Set(base.map((d) => d.clave))].map((c) => { const r0 = base.find((d) => d.clave === c); return { c, nombre: r0.nombre, nucleo: r0.nucleo, a: v(c, ini), z: v(c, fin) }; })
    .filter((r) => r.z != null).sort((u, w) => w.z - u.z);
  if (!rows.length) { VZ.msg(el, 'Sin datos para el periodo.'); return; }
  const W = Math.max(300, el.clientWidth - 22), rh = 24;
  const svg0 = d3.select(el).append('svg').attr('height', 0); let wl = 0;
  rows.forEach((r) => svg0.append('text').text(VZC2.corto(r.nombre)).each(function () { wl = Math.max(wl, this.getComputedTextLength()); })); svg0.remove();
  const l = Math.min(Math.ceil(wl) + 12, W * 0.42), H = rows.length * rh + 30;
  const nc = wl + 12 > l ? Math.floor(34 * (l - 14) / wl) : 34;
  const ext = d3.extent(rows.flatMap((r) => [r.a, r.z]).filter((d) => d != null));
  const x = d3.scaleLinear().domain([Math.min(0, ext[0]), Math.max(0, ext[1])]).nice().range([l + 6, W - 52]);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', med.n + ' de cada rama en ' + ini + ' y ' + fin);
  svg.append('g').attr('transform', `translate(0,${H - 22})`).call(d3.axisBottom(x).ticks(W < 480 ? 4 : 7).tickFormat((t) => VZC2.fmt(t, mk, 0)).tickSize(-(H - 26))).call((g) => g.select('.domain').remove());
  if (x.domain()[0] < 0) svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 0).attr('y2', H - 22).style('stroke', 'var(--color-fg-muted)');
  const tip = VZ.tip(el);
  rows.forEach((r, i) => {
    const yc = i * rh + rh / 2; const col = VZ.col(r.nucleo);
    const sel = r.c === p.c2_a ? 'A' : r.c === p.c2_b ? 'B' : null;
    const g = svg.append('g').style('cursor', 'pointer').attr('tabindex', 0).attr('role', 'button').attr('aria-label', 'Usar ' + r.nombre + ' como serie A')
      .on('click', (ev) => dash.setParams(ev.shiftKey || ev.metaKey || ev.ctrlKey ? { c2_b: r.c } : { c2_a: r.c }))
      .on('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); dash.setParams({ c2_a: r.c }); } })
      .on('mousemove', (ev) => tip.show(ev, [[r.nombre, null], [String(ini), VZC2.fmt(r.a, mk, 2)], [String(fin), VZC2.fmt(r.z, mk, 2)], ['Cambio', r.a == null ? '—' : VZ.signed(r.z - r.a, 2)], ['Clic: serie A · Mayús+clic: serie B', null]]))
      .on('mouseleave', () => tip.hide());
    g.append('rect').attr('x', 0).attr('y', i * rh).attr('width', W).attr('height', rh).attr('fill', 'transparent');
    g.append('text').attr('x', l - 8).attr('y', yc).attr('dy', '0.35em').attr('text-anchor', 'end').style('font-weight', sel ? 600 : 400)
      .style('fill', sel ? VZC2.COL(sel) : 'var(--color-fg)').text((sel ? sel + ' · ' : '') + VZC2.corto(r.nombre, sel ? nc - 5 : nc));
    if (r.a != null) {
      g.append('line').attr('x1', x(r.a)).attr('x2', x(r.z)).attr('y1', yc).attr('y2', yc).style('stroke', col).attr('stroke-width', 2).attr('opacity', 0.55);
      g.append('circle').attr('cx', x(r.a)).attr('cy', yc).attr('r', 4).style('fill', 'var(--color-bg)').style('stroke', col).attr('stroke-width', 1.6);
    }
    g.append('circle').attr('cx', x(r.z)).attr('cy', yc).attr('r', 5).style('fill', col).style('stroke', 'var(--color-bg)').attr('stroke-width', 1.5);
    const vx = Math.max(x(r.z), r.a != null ? x(r.a) : 0) + 9;
    g.append('text').attr('x', vx).attr('y', yc).attr('dy', '0.35em').style('font-size', '11px').text(VZC2.fmt(r.z, mk, Math.abs(r.z) < 10 ? 1 : 0));
  });
});

dash.onData(() => {
  const p = VZ.p(); const med = VZC2.MED[p.c2_med] || {};
  document.querySelectorAll('#c2-nota-indice').forEach((n) => { n.hidden = !(p.c2_esc === 'indice' && med.div); });
  document.querySelectorAll('[data-c2-rango]').forEach((b) => { const [a, z] = b.getAttribute('data-c2-rango').split('-').map(Number); b.setAttribute('aria-pressed', String(a === Math.min(p.c2_ini, p.c2_fin) && z === Math.max(p.c2_ini, p.c2_fin))); });
});
document.querySelectorAll('[data-c2-rango]').forEach((b) => b.addEventListener('click', () => {
  const [a, z] = b.getAttribute('data-c2-rango').split('-').map(Number); dash.setParams({ c2_ini: a, c2_fin: z });
}));
document.querySelectorAll('[data-c2-swap]').forEach((b) => b.addEventListener('click', () => {
  const p = VZ.p(); if (p.c2_b) dash.setParams({ c2_a: p.c2_b, c2_b: p.c2_a });
}));
