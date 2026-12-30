/* 3b. Tendencias con filtros */
const VZ_COMP = { ci_nac: 'Insumos nacionales', ci_imp: 'Insumos importados', vab: 'Valor agregado bruto', vaemg: 'VAEMG (contenido doméstico)' };
dash.draw('sel-c3-rama', (sel) => {
  const d = dash.data('ramas'); const p = VZ.p();
  const rs = d.status === 'ok' ? d.data.filter((r) => r.en_balanza && !r.solo_perimetro_icio) : [];
  sel.replaceChildren(...rs.map((r) => new Option(r.rama + ' ' + r.nombre, String(r.rama))));
  sel.value = p.c3_rama;
  sel.onchange = () => dash.setParams({ c3_rama: sel.value });
});
dash.draw('chart-tend', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas', 'referencias')) { VZ.msg(el, 'No se pudieron cargar los datos.'); return; }
  if (!VZ.ok('vaemg_largo', 'tendencias_vaemg')) return;
  const p = VZ.p(); const pct = p.c3_med === 'pct'; const campo = (pct ? 'pct_' : '') + p.c3_comp;
  const L = dash.data('vaemg_largo').data, T = dash.data('tendencias_vaemg').data;
  let series;
  if (p.c3_nivel === 'rama') {
    const r = VZ.rama(p.c3_rama); series = [[p.c3_rama, VZ.col(r ? r.nucleo : 'SEIT'), p.c3_rama + ' ' + (VZ.CORTO[p.c3_rama] || '')], [r ? r.nucleo : 'SEIT', 'var(--color-fg-muted)', 'Núcleo ' + (r ? r.nucleo : '')]];
  } else series = [['Automotriz', VZ.col('Automotriz'), 'Automotriz'], ['SEIT', VZ.col('SEIT'), 'SEIT']];
  const lines = series.map(([s, c, n]) => ({ name: n, color: c, pts: L.filter((r) => r.serie === s && r[campo] != null).map((r) => ({ x: r.anio, y: Number(r[campo]) })) }));
  if (pct) lines.push({ name: 'Manufactura global (total)', color: 'var(--cds-chart-muted)', dash: true, ancho: 1.5, pts: L.filter((r) => r.serie === 'Manufactura global' && r[campo] != null).map((r) => ({ x: r.anio, y: Number(r[campo]) })) });
  const segs = [];
  series.forEach(([s, c]) => ['p1', 'p2'].forEach((per) => {
    const t = T.find((r) => r.serie === s && r.comp === p.c3_comp && r.medida === p.c3_med && r.periodo === per); if (!t) return;
    const lab = per === 'p2' ? (pct ? VZ.signed(t.pendiente, 2) + ' pp/año' : VZ.signed(t.cambio_pct, 0) + ' % 2018–24') : null;
    segs.push({ x1: t.desde, y1: t.ajuste_ini, x2: t.hasta, y2: t.ajuste_fin, color: c, label: lab });
  }));
  vzLine(el, lines, { xdom: [2003, 2024], zeroFree: pct, h: 320, r: 104, segs, label: VZ_COMP[p.c3_comp] + ' en la producción global, con tendencias 2003–2018 y 2018–2024',
    fmt: (v) => pct ? VZ.num(v, 1) + ' % de la PMG' : VZ.num(v, 0) + ' millones de pesos' });
});
dash.draw('tend-titulo', (el) => {
  const p = VZ.p(); el.textContent = VZ_COMP[p.c3_comp] + (p.c3_med === 'pct' ? ', % de la producción de la manufactura global' : ', millones de pesos corrientes') + ' · líneas punteadas: tendencia lineal 2003–2018 y 2018–2024';
});

/* 4. Saldo normalizado frente a insumos importados, por cuadrantes */
dash.draw('chart-dep', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas', 'referencias')) { VZ.msg(el, 'No se pudieron cargar los datos.'); return; }
  if (!VZ.ok('dependencia', 'referencias')) return;
  const p = VZ.p(); const rows = dash.data('dependencia').data.filter((r) => p.dep_nuc === 'Ambos' || r.nucleo === p.dep_nuc);
  const fin = rows.filter((r) => r.anio === p.anio_dep), ini = p.dep_cmp ? rows.filter((r) => r.anio === p.dep_cmp) : [];
  const refr = dash.data('referencias').data.find((r) => r.referencia === 'Manufactura global' && r.indicador === 'pct_ci_imp' && Number(r.anio) === p.anio_dep);
  const ref = refr ? Number(refr.valor) : null;
  const W = Math.max(300, el.clientWidth - 20), H = Math.min(560, Math.max(380, W * 0.6)), m = { t: 16, r: 16, b: 44, l: 52 };
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', 'Saldo normalizado frente a insumos importados por rama en ' + p.anio_dep + (p.dep_cmp ? ', comparado con ' + p.dep_cmp : ''));
  svg.append('defs').selectAll('marker').data(VZ.NUC).join('marker').attr('id', (n) => 'vzflecha-' + n).attr('viewBox', '0 0 10 10').attr('refX', 9).attr('refY', 5)
    .attr('markerWidth', 7).attr('markerHeight', 7).attr('orient', 'auto-start-reverse').append('path').attr('d', 'M0,0L10,5L0,10z').style('fill', (n) => VZ.col(n));
  const x = d3.scaleLinear().domain([15, 95]).range([m.l, W - m.r]);
  const y = d3.scaleLinear().domain([-100, 100]).range([H - m.b, m.t]);
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 500 ? 4 : 8).tickFormat((v) => v + '%').tickSize(-(H - m.t - m.b))).call((g) => g.select('.domain').remove());
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(8).tickFormat((v) => (v > 0 ? '+' : '') + VZ.num(v, 0)).tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove());
  svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--color-fg-muted)').attr('stroke-width', 1.2);
  const qx = ref != null ? ref : 55;
  svg.append('line').attr('x1', x(qx)).attr('x2', x(qx)).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--color-fg-muted)').attr('stroke-width', 1.2).attr('stroke-dasharray', '5 4');
  if (ref != null) svg.append('text').attr('x', x(qx) + (W < 560 ? -5 : 5)).attr('y', y(-100) - 6).attr('text-anchor', W < 560 ? 'end' : 'start').style('fill', 'var(--color-fg)').style('font-size', '11px').text((W < 560 ? 'Manuf. global ' : 'Manufactura global ' + p.anio_dep + ': ') + VZ.num(ref, 1) + ' %');
  const qs = [[x(15) + 6, y(100) + 14, 'start', 'Superávit con más contenido nacional'], [x(95) - 6, y(100) + 14, 'end', 'Superávit con alta dependencia de insumos importados'],
    [x(15) + 6, y(-100) - 22, 'start', 'Déficit con más contenido nacional'], [x(95) - 6, y(-100) - 22, 'end', 'Déficit con alta dependencia de insumos importados']];
  if (W >= 560) qs.forEach(([qx_, qy, an, t]) => svg.append('text').attr('x', qx_).attr('y', qy).attr('text-anchor', an).style('fill', 'var(--color-fg-muted)').style('font-style', 'italic').style('font-size', '12px').text(W < 760 ? t.replace(' de insumos importados', '') : t));
  svg.append('text').attr('x', W - m.r).attr('y', H - 6).attr('text-anchor', 'end').style('fill', 'var(--color-fg)').text('Insumos importados, % de la producción global →');
  svg.append('text').attr('transform', `translate(14,${(m.t + H - m.b) / 2}) rotate(-90)`).attr('text-anchor', 'middle').style('fill', 'var(--color-fg)').text('Saldo normalizado, %');
  const xmax = d3.max(rows.filter((r) => r.anio === p.anio_dep || r.anio === p.dep_cmp), (d) => d.X_mmd) || 1;
  const rs = d3.scaleSqrt().domain([0, xmax]).range([3, Math.max(8, W / 34)]);
  const tip = VZ.tip(el);
  const show = (ev, f, i) => tip.show(ev, [[f.rama + ' ' + f.nombre, null],
    ['Saldo normalizado', (i ? VZ.signed(i.saldo_n, 1) + ' (' + p.dep_cmp + ') → ' : '') + VZ.signed(f.saldo_n, 1) + ' (' + p.anio_dep + ')'],
    ['Insumos importados', (i ? VZ.num(i.pct_ci_imp, 1) + ' % → ' : '') + VZ.num(f.pct_ci_imp, 1) + ' %'],
    ['Exportaciones ' + p.anio_dep, VZ.num(f.X_mmd, 1) + ' mil millones de dólares']]);
  ini.forEach((i) => {
    const f = fin.find((d) => d.rama === i.rama); const col = VZ.col(i.nucleo);
    svg.append('circle').attr('cx', x(i.pct_ci_imp)).attr('cy', y(i.saldo_n)).attr('r', rs(i.X_mmd)).style('fill', col).attr('fill-opacity', 0.16).style('stroke', col).attr('stroke-dasharray', '3 2').attr('stroke-width', 1.2);
    if (f) {
      const dx = x(f.pct_ci_imp) - x(i.pct_ci_imp), dy = y(f.saldo_n) - y(i.saldo_n), len = Math.hypot(dx, dy), rr = rs(f.X_mmd) + 2;
      if (len > rr + 6) svg.append('line').attr('x1', x(i.pct_ci_imp)).attr('y1', y(i.saldo_n)).attr('x2', x(f.pct_ci_imp) - dx / len * rr).attr('y2', y(f.saldo_n) - dy / len * rr)
        .style('stroke', col).attr('stroke-width', 1.2).attr('opacity', 0.7).attr('marker-end', 'url(#vzflecha-' + i.nucleo + ')');
    }
  });
  const placed = [[m.l, y(-58) - 70, m.l + 140, y(-58) + 40]];
  fin.slice().sort((a, b) => b.X_mmd - a.X_mmd).forEach((f) => {
    const i = ini.find((d) => d.rama === f.rama); const col = VZ.col(f.nucleo);
    svg.append('circle').attr('cx', x(f.pct_ci_imp)).attr('cy', y(f.saldo_n)).attr('r', rs(f.X_mmd)).style('fill', col).attr('fill-opacity', 0.85).style('stroke', 'var(--color-panel)').attr('stroke-width', 1.2)
      .on('mousemove', (ev) => show(ev, f, i)).on('mouseleave', () => tip.hide());
    const t = f.rama + ' ' + (VZ.CORTO[f.rama] || ''); const tw = t.length * 6.2; const cx = x(f.pct_ci_imp), cy = y(f.saldo_n), r0 = rs(f.X_mmd);
    const cands = [[cx + r0 + 4, cy, 'start'], [cx - r0 - 4, cy, 'end'], [cx, cy - r0 - 9, 'middle'], [cx, cy + r0 + 11, 'middle']];
    const boxOf = ([lx, ly, an]) => an === 'start' ? [lx, ly - 7, lx + tw, ly + 7] : an === 'end' ? [lx - tw, ly - 7, lx, ly + 7] : [lx - tw / 2, ly - 7, lx + tw / 2, ly + 7];
    const ok = cands.find((c) => { const bx = boxOf(c); return bx[0] >= m.l && bx[2] <= W - m.r && !placed.some((b) => b[0] < bx[2] && bx[0] < b[2] && b[1] < bx[3] && bx[1] < b[3]); });
    if (ok) {
      placed.push(boxOf(ok));
      svg.append('text').attr('x', ok[0]).attr('y', ok[1]).attr('dy', '0.35em').attr('text-anchor', ok[2]).style('fill', 'var(--color-fg)').style('font-size', '11px').text(t);
    }
  });
  const lg = svg.append('g').attr('transform', `translate(${m.l + 12},${y(-58)})`);
  const lv = [Math.round(xmax / 4), Math.round(xmax)], lx = [rs(lv[0]) + 2, 2 * rs(lv[0]) + rs(lv[1]) + 14];
  lv.forEach((v, k) => {
    lg.append('circle').attr('cx', lx[k]).attr('cy', 0).attr('r', rs(v)).style('fill', 'none').style('stroke', 'var(--color-fg-muted)');
    lg.append('text').attr('x', lx[k]).attr('y', rs(xmax) + 14).attr('text-anchor', 'middle').style('font-size', '10px').text(VZ.num(v, 0));
  });
  lg.append('text').attr('x', 0).attr('y', -rs(xmax) - 6).style('font-size', '10px').text('Exportaciones, miles de millones de dólares');
});
