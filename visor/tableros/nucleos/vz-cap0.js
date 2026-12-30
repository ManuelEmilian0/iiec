/* Capítulo 1 · Articulación productiva de los núcleos, 2018 (MIP) */
Object.assign(VZ.DEF, { ar_vista: 'bloques', ar_mod: 'pct', ar_nuc: 'Automotriz' });
window.VZA = {
  otro: (n) => n === 'SEIT' ? 'Automotriz' : 'SEIT',
  nom: (n) => n === 'SEIT' ? 'SEIT' : 'Industria automotriz',
  BLOQ: ['Misma clase (diagonal)', 'Mismo núcleo', 'Otro núcleo', 'Resto de la economía'],
  colBloq: (j, n) => [`color-mix(in oklab, ${VZ.col(n)} 62%, var(--color-fg))`, VZ.col(n), VZ.col(VZA.otro(n)), 'var(--cds-chart-muted)'][j],
  DEST: ['Intermedias al mismo núcleo', 'Intermedias al otro núcleo', 'Intermedias al resto de la economía', 'Demanda final interna', 'Exportaciones'],
  colDest: (j, n) => [VZ.col(n), VZ.col(VZA.otro(n)), 'var(--cds-chart-muted)', `color-mix(in oklab, ${dash.colors[2]} 55%, var(--color-panel))`, dash.colors[2]][j]
};

dash.calc('articulacion', {
  title: 'Indicadores de articulación de los núcleos, MIP 2018',
  description: 'Sin diagonal. Por núcleo: compras intermedias nacionales e importadas, parte nacional de las compras, reparto de las compras nacionales e importadas por bloque de proveedor y destino de las ventas.',
  inputs: ['mip_bloques', 'mip_destino', 'mip_ramas'],
  fn: (mip_bloques, mip_destino, mip_ramas) => ['Automotriz', 'SEIT'].map((n) => {
    const b = (f, k) => (mip_bloques.find((r) => r.nucleo === n && r.flujo === f && r.bloque === k) || {}).mdp || 0;
    const tot = (f) => VZA.BLOQ.reduce((s, k) => s + b(f, k), 0);
    const cn = tot('Compras nacionales'), ci = tot('Compras importadas');
    const d = (k) => (mip_destino.find((r) => r.nucleo === n && r.destino === k) || {}).pct;
    const r1 = (x) => Math.round(x * 10) / 10;
    return {
      nucleo: n, comp_nac: Math.round(cn), comp_imp: Math.round(ci), abast_nac_pct: r1(100 * cn / (cn + ci)),
      nac_mismo_pct: r1(100 * (b('Compras nacionales', VZA.BLOQ[0]) + b('Compras nacionales', VZA.BLOQ[1])) / cn),
      nac_otro_pct: r1(100 * b('Compras nacionales', 'Otro núcleo') / cn), nac_resto_pct: r1(100 * b('Compras nacionales', 'Resto de la economía') / cn),
      imp_mismo_pct: r1(100 * (b('Compras importadas', VZA.BLOQ[0]) + b('Compras importadas', VZA.BLOQ[1])) / ci),
      imp_sobre_nac: Math.round(100 * ci / cn) / 100,
      vent_resto_pct: d('Intermedias al resto de la economía'), vent_otro_pct: d('Intermedias al otro núcleo'),
      export_pct: d('Exportaciones'), dfi_pct: d('Demanda final interna'),
      orient_pct: (mip_ramas.find((r) => r.rama === 'TOTAL' && r.nucleo === n) || {}).orientacion
    };
  })
});

/* a. Compras y ventas intermedias por bloque */
dash.draw('ar-bloques', (el) => {
  VZ.clear(el);
  if (VZ.failed('mip_bloques')) { VZ.msg(el, 'No se pudo cargar la MIP.'); return; }
  if (!VZ.ok('mip_bloques')) return;
  const p = VZ.p(); const abs = p.ar_mod === 'abs';
  const rows = dash.data('mip_bloques').data;
  const flujos = ['Compras nacionales', 'Compras importadas', 'Ventas nacionales'];
  const etiq = { 'Compras nacionales': 'Compras intermedias nacionales', 'Compras importadas': 'Compras intermedias importadas', 'Ventas nacionales': 'Ventas intermedias nacionales' };
  const tot = (n, f) => d3.sum(rows.filter((r) => r.nucleo === n && r.flujo === f), (r) => r.mdp);
  const maxT = d3.max(['Automotriz', 'SEIT'].flatMap((n) => flujos.map((f) => tot(n, f))));
  const W = Math.max(280, el.clientWidth - 22), bh = 24, gapF = 30, gapN = 26;
  const H = 2 * (16 + flujos.length * (bh + gapF)) + gapN;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', 'Compras y ventas intermedias de los núcleos por bloque de contraparte, MIP 2018' + (abs ? ', en millones de pesos' : ', en porcentaje'));
  const tip = VZ.tip(el);
  let y = 0;
  ['Automotriz', 'SEIT'].forEach((n) => {
    svg.append('text').attr('x', 0).attr('y', y + 12).style('font-weight', 600).style('fill', 'var(--color-fg)').text(VZA.nom(n));
    y += 18;
    flujos.forEach((f) => {
      const T = tot(n, f);
      const x = d3.scaleLinear().domain([0, abs ? maxT : T]).range([0, W]);
      svg.append('text').attr('x', 0).attr('y', y + 10).text(etiq[f] + ' · ' + VZ.num(T / 1000, 0) + ' mil millones de pesos');
      let acc = 0;
      VZA.BLOQ.forEach((k, j) => {
        const r = rows.find((q) => q.nucleo === n && q.flujo === f && q.bloque === k); if (!r) return;
        const w = x(acc + r.mdp) - x(acc);
        svg.append('rect').attr('x', x(acc)).attr('y', y + 14).attr('height', bh).attr('width', Math.max(0, w - 1)).attr('rx', 2).style('fill', VZA.colBloq(j, n))
          .on('mousemove', (ev) => tip.show(ev, [[VZA.nom(n) + ' · ' + etiq[f], null], [k, VZ.num(r.mdp, 0) + ' millones de pesos (' + VZ.num(100 * r.mdp / T, 1) + ' %)']]))
          .on('mouseleave', () => tip.hide());
        if (w > 38) svg.append('text').attr('x', x(acc) + 5).attr('y', y + 14 + bh / 2).attr('dy', '0.35em').attr('pointer-events', 'none')
          .style('fill', j === 3 ? 'var(--color-fg)' : 'var(--color-panel)').style('font-weight', 600).text(VZ.num(100 * r.mdp / T, 0) + '%');
        acc += r.mdp;
      });
      y += bh + gapF;
    });
    y += gapN - gapF + 16;
  });
});

/* b. Destino de las ventas totales */
dash.draw('ar-destino', (el) => {
  VZ.clear(el);
  if (VZ.failed('mip_destino')) { VZ.msg(el, 'No se pudo cargar la MIP.'); return; }
  if (!VZ.ok('mip_destino')) return;
  const rows = dash.data('mip_destino').data;
  const W = Math.max(280, el.clientWidth - 22), bh = 34, H = 2 * (bh + 44);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Destino de las ventas de los núcleos, MIP 2018');
  const tip = VZ.tip(el);
  ['Automotriz', 'SEIT'].forEach((n, k) => {
    const rs = VZA.DEST.map((d) => rows.find((r) => r.nucleo === n && r.destino === d)).filter(Boolean);
    const T = d3.sum(rs, (r) => r.mdp); const x = d3.scaleLinear().domain([0, T]).range([0, W]);
    const y0 = k * (bh + 44);
    svg.append('text').attr('x', 0).attr('y', y0 + 13).style('font-weight', 600).style('fill', 'var(--color-fg)').text(VZA.nom(n) + ' · ventas totales ' + VZ.num(T / 1000, 0) + ' mil millones de pesos');
    let acc = 0;
    rs.forEach((r, j) => {
      const w = x(acc + r.mdp) - x(acc);
      svg.append('rect').attr('x', x(acc)).attr('y', y0 + 20).attr('height', bh).attr('width', Math.max(0, w - 1)).attr('rx', 2).style('fill', VZA.colDest(j, n))
        .on('mousemove', (ev) => tip.show(ev, [[VZA.nom(n), null], [r.destino, VZ.num(r.mdp, 0) + ' millones de pesos (' + VZ.num(r.pct, 1) + ' %)']])).on('mouseleave', () => tip.hide());
      if (w > 36) svg.append('text').attr('x', x(acc) + 5).attr('y', y0 + 20 + bh / 2).attr('dy', '0.35em').attr('pointer-events', 'none')
        .style('fill', j === 2 || j === 3 ? 'var(--color-fg)' : 'var(--color-panel)').style('font-weight', 600).text(VZ.num(r.pct, 0) + '%');
      acc += r.mdp;
    });
  });
});

/* c. Espejo de proveedores: compras importadas (izquierda) y nacionales (derecha) por actividad */
dash.draw('ar-prov', (el) => {
  VZ.clear(el);
  if (VZ.failed('mip_actividad')) { VZ.msg(el, 'No se pudo cargar la MIP.'); return; }
  if (!VZ.ok('mip_actividad')) return;
  const n = VZ.p().ar_nuc;
  const rows = dash.data('mip_actividad').data.filter((r) => r.nucleo === n);
  const acts = [...new Set(rows.map((r) => r.actividad))];
  const v = (a, o) => (rows.find((r) => r.actividad === a && r.origen === o) || {}).mdp || 0;
  const fijo = ['Mismo núcleo', 'Otro núcleo'];
  acts.sort((a, b) => (fijo.indexOf(b) - fijo.indexOf(a)) || (a === 'Otras actividades') - (b === 'Otras actividades') || (v(b, 'Nacional') - v(a, 'Nacional')));
  const W = Math.max(300, el.clientWidth - 22), rh = 26, top = 22;
  const narrow = W < 560;
  const lw = narrow ? 0 : Math.min(250, W * 0.3);
  const H = top + acts.length * (narrow ? rh + 16 : rh) + 6;
  const half = (W - lw) / 2;
  const mx = d3.max(acts.flatMap((a) => [v(a, 'Nacional'), v(a, 'Importado')])) || 1;
  const xs = d3.scaleLinear().domain([0, mx]).range([0, half - 46]);
  const cx = lw + half;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', 'Compras intermedias importadas y nacionales de ' + VZA.nom(n) + ' por actividad proveedora, MIP 2018');
  svg.append('text').attr('x', cx - 6).attr('y', 12).attr('text-anchor', 'end').style('font-weight', 600).style('fill', 'var(--color-fg)').text('← Importadas');
  svg.append('text').attr('x', cx + 6).attr('y', 12).style('font-weight', 600).style('fill', 'var(--color-fg)').text('Nacionales →');
  svg.append('line').attr('x1', cx).attr('x2', cx).attr('y1', top - 4).attr('y2', H).style('stroke', 'var(--color-fg-muted)');
  const tip = VZ.tip(el);
  const col = (a) => a === 'Mismo núcleo' ? VZ.col(n) : a === 'Otro núcleo' ? VZ.col(VZA.otro(n)) : 'var(--cds-chart-muted)';
  acts.forEach((a, i) => {
    const y0 = top + i * (narrow ? rh + 16 : rh);
    const yb = narrow ? y0 + 14 : y0;
    if (narrow) svg.append('text').attr('x', 0).attr('y', y0 + 10).style('font-size', '11px').text(a);
    else svg.append('text').attr('x', lw - 8).attr('y', yb + rh / 2).attr('dy', '0.35em').attr('text-anchor', 'end').text(a.length > 40 ? a.slice(0, 39) + '…' : a);
    [['Importado', -1], ['Nacional', 1]].forEach(([o, s]) => {
      const val = v(a, o); const w = xs(val);
      svg.append('rect').attr('x', s < 0 ? cx - w : cx).attr('y', yb + 3).attr('width', Math.max(0, w)).attr('height', rh - 8).attr('rx', 2).style('fill', col(a))
        .attr('opacity', o === 'Importado' ? 0.7 : 1)
        .on('mousemove', (ev) => tip.show(ev, [[a, null], ['Compras ' + (o === 'Nacional' ? 'nacionales' : 'importadas'), VZ.num(val, 0) + ' millones de pesos']])).on('mouseleave', () => tip.hide());
      svg.append('text').attr('x', s < 0 ? cx - w - 4 : cx + w + 4).attr('y', yb + rh / 2).attr('dy', '0.35em').attr('text-anchor', s < 0 ? 'end' : 'start')
        .style('font-size', '11px').text(VZ.num(val / 1000, val < 10000 ? 1 : 0));
    });
  });
});

/* d. Por rama: intensidad importadora directa frente a orientación exportadora */
dash.draw('ar-ramas', (el) => {
  VZ.clear(el);
  if (VZ.failed('mip_ramas')) { VZ.msg(el, 'No se pudo cargar la MIP por rama.'); return; }
  if (!VZ.ok('mip_ramas')) return;
  const all = dash.data('mip_ramas').data;
  const rs = all.filter((r) => r.rama !== 'TOTAL' && (r.nucleo === 'Automotriz' || r.nucleo === 'SEIT'));
  const tots = all.filter((r) => r.rama === 'TOTAL');
  const W = Math.max(280, el.clientWidth - 22), H = Math.min(480, Math.max(320, W * 0.55)), m = { t: 16, r: 18, b: 40, l: 48 };
  const x = d3.scaleLinear().domain([0, 75]).range([m.l, W - m.r]);
  const y = d3.scaleLinear().domain([0, 100]).range([H - m.b, m.t]);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img')
    .attr('aria-label', 'Orientación exportadora frente a intensidad importadora directa por rama, MIP 2018');
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(W < 480 ? 4 : 8).tickFormat((v) => v + '%').tickSize(-(H - m.t - m.b))).call((g) => g.select('.domain').remove());
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => v + '%').tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove());
  svg.append('text').attr('x', W - m.r).attr('y', H - 6).attr('text-anchor', 'end').text('Insumos importados, % de la producción →');
  svg.append('text').attr('x', m.l + 4).attr('y', m.t + 10).text('↑ Exportaciones, % de la producción');
  const rsz = d3.scaleSqrt().domain([0, d3.max(rs, (r) => r.produccion) || 1]).range([2.5, Math.max(8, W / 34)]);
  const tip = VZ.tip(el);
  const show = (r) => (ev) => tip.show(ev, [[r.rama === 'TOTAL' ? r.nucleo + ' (total)' : r.rama + ' ' + r.nombre, null], ['Orientación exportadora', VZ.num(r.orientacion, 1) + ' %'],
    ['Intensidad importadora directa', VZ.num(r.intensidad_imp, 1) + ' %'], ['Penetración de importaciones', VZ.num(r.penetracion, 1) + ' %'], ['Producción', VZ.num(r.produccion, 0) + ' millones de pesos']]);
  rs.slice().sort((a, b) => b.produccion - a.produccion).forEach((r) => {
    svg.append('circle').attr('cx', x(r.intensidad_imp)).attr('cy', y(r.orientacion)).attr('r', rsz(r.produccion)).style('fill', VZ.col(r.nucleo)).attr('fill-opacity', 0.75)
      .style('stroke', 'var(--color-bg)').attr('stroke-width', 1).on('mousemove', show(r)).on('mouseleave', () => tip.hide());
  });
  tots.forEach((r) => {
    const col = r.nucleo === 'Automotriz' || r.nucleo === 'SEIT' ? VZ.col(r.nucleo) : 'var(--color-fg)';
    svg.append('path').attr('d', d3.symbol(d3.symbolDiamond, 90)()).attr('transform', `translate(${x(r.intensidad_imp)},${y(r.orientacion)})`)
      .style('fill', 'var(--color-bg)').style('stroke', col).attr('stroke-width', 2).on('mousemove', show(r)).on('mouseleave', () => tip.hide());
    const izq = r.nucleo === 'Automotriz', abajo = r.nucleo === 'Resto de la economía';
    svg.append('text').attr('x', x(r.intensidad_imp) + (izq ? -9 : 9)).attr('y', y(r.orientacion) + (abajo ? 16 : -9)).attr('text-anchor', izq ? 'end' : 'start').style('font-weight', 600).style('fill', 'var(--color-fg)')
      .text(r.nucleo === 'Automotriz' ? 'Automotriz (total)' : r.nucleo === 'SEIT' ? 'SEIT (total)' : r.nucleo);
  });
  const placed = [];
  rs.filter((r) => r.produccion > 40000).sort((a, b) => b.produccion - a.produccion).forEach((r) => {
    const lx = x(r.intensidad_imp) + rsz(r.produccion) + 3, ly = y(r.orientacion), box = [lx, ly - 7, lx + 30, ly + 7];
    if (placed.some((b) => b[0] < box[2] && box[0] < b[2] && b[1] < box[3] && box[1] < b[3])) return;
    placed.push(box); svg.append('text').attr('x', lx).attr('y', ly).attr('dy', '0.35em').style('font-size', '11px').text(r.rama);
  });
});
