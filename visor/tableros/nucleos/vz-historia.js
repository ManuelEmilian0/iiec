/* 1. Exportaciones, importaciones y saldo por núcleo */
dash.draw('chart-flujos', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar la balanza comercial.'); return; }
  if (!VZ.ok('comercio_nucleos')) return;
  const rows = dash.data('comercio_nucleos').data;
  const sub = rows.filter((r) => r.nucleo !== 'Ambos');
  const ydom = [d3.min(sub, (r) => Math.min(r.saldo_mmd, 0)), d3.max(sub, (r) => Math.max(r.X_mmd, r.M_mmd))];
  const boxes = VZ.NUC.map((n) => {
    const w = document.createElement('div');
    const t = document.createElement('p'); t.className = 'vz-panel-t'; t.textContent = n === 'SEIT' ? 'SEIT' : 'Industria automotriz'; w.appendChild(t);
    const b = document.createElement('div'); b.className = 'vz-chart'; b.style.minHeight = '260px'; w.appendChild(b);
    el.appendChild(w); return b;
  });
  VZ.NUC.forEach((n, k) => {
    const r = rows.filter((x) => x.nucleo === n);
    vzLine(boxes[k], [
      { name: 'Exportaciones', color: dash.colors[0], pts: r.map((x) => ({ x: x.anio, y: x.X_mmd })) },
      { name: 'Importaciones', color: dash.colors[1], pts: r.map((x) => ({ x: x.anio, y: x.M_mmd })) },
      { name: 'Saldo', color: 'var(--color-fg)', pts: r.map((x) => ({ x: x.anio, y: x.saldo_mmd })) }
    ], { xdom: [2003, 2025], ydom, h: 260, titulo: n, label: 'Exportaciones, importaciones y saldo de ' + n + ', 2003 a 2025', fmt: (v) => VZ.signed(v, 1) + ' mil millones' });
  });
});

/* 1b. Desempeño industrial por núcleo */
const VZ_DES = {
  saldo_n: ['Saldo normalizado', '% del comercio', 'Balanza comercial; 100 · (X − M)/(X + M) del núcleo.', true],
  X_mmd: ['Exportaciones', 'miles de millones de dólares', 'Balanza comercial.', false],
  pct_vaemg: ['Contenido doméstico (VAEMG/PMG)', '% de la producción global', 'VAEMG: insumos nacionales + VAB, solo empresas de la manufactura global.', false],
  pct_ci_nac: ['Insumos nacionales/PMG', '% de la producción global', 'VAEMG: consumo intermedio nacional entre producción de la manufactura global.', false],
  vab: ['Valor agregado bruto de la manufactura global', 'millones de pesos corrientes', 'VAEMG, tabulado VAEMG_4.', false],
  vaemg: ['VAEMG', 'millones de pesos corrientes', 'VAEMG: insumos nacionales + VAB.', false],
  po: ['Personal ocupado', 'personas', 'Censos Económicos, años de referencia 2003–2023; en el SEIT incluye las ramas de servicios.', false],
  vacb: ['Valor agregado censal bruto', 'millones de pesos corrientes', 'Censos Económicos; en el SEIT incluye las ramas de servicios.', false]
};
dash.draw('chart-desemp', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudieron cargar los datos.'); return; }
  if (!VZ.ok('desempeno_nucleos')) return;
  const p = VZ.p(); const d = VZ_DES[p.cap1_ind] || VZ_DES.saldo_n;
  const rows = dash.data('desempeno_nucleos').data.filter((r) => r.indicador === p.cap1_ind);
  const cens = ['po', 'vacb'].includes(p.cap1_ind);
  const fmt = (v) => (d[3] ? VZ.signed(v, 1) : VZ.num(v, /^(personas)$/.test(d[1]) ? 0 : undefined)) + ' ' + d[1];
  vzLine(el, VZ.NUC.map((n) => ({ name: n, color: VZ.col(n), dots: cens, pts: rows.filter((r) => r.nucleo === n).map((r) => ({ x: r.anio, y: r.valor })) })),
    { xdom: [2003, 2025], zeroFree: !d[3], h: 280, label: d[0] + ' por núcleo', fmt });
});
dash.draw('desemp-nota', (el) => { const d = VZ_DES[VZ.p().cap1_ind] || VZ_DES.saldo_n; el.textContent = d[0] + ', ' + d[1] + '. Fuente: ' + d[2] + ' La línea punteada marca 2018.'; });

/* 1c. Composición del contenido de la producción exportadora */
dash.draw('chart-comp1', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'referencias')) { VZ.msg(el, 'No se pudieron cargar los datos.'); return; }
  if (!VZ.ok('vaemg_largo')) return;
  const p = VZ.p();
  const rows = ['Automotriz', 'SEIT', 'Manufactura global'].map((s) => dash.data('vaemg_largo').data.find((r) => r.serie === s && r.anio === p.cap1_anio)).filter(Boolean);
  const segs = [['pct_ci_imp', 'Insumos importados', dash.colors[1]], ['pct_ci_nac', 'Insumos nacionales', dash.colors[2]], ['pct_vab', 'Valor agregado bruto', dash.colors[0]]];
  const W = Math.max(260, el.clientWidth - 20), l = Math.min(150, W * 0.32), bh = 30, gap = 18, H = rows.length * (bh + gap) + 8;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Composición de la producción de la manufactura global por núcleo en ' + p.cap1_anio);
  const x = d3.scaleLinear().domain([0, 100]).range([l, W - 46]);
  const tip = VZ.tip(el);
  rows.forEach((r, j) => {
    const y0 = j * (bh + gap) + 4; let acc = 0;
    svg.append('text').attr('x', l - 8).attr('y', y0 + bh / 2).attr('dy', '0.35em').attr('text-anchor', 'end').style('fill', 'var(--color-fg)').text(r.serie === 'Manufactura global' ? 'Manufactura global (total)' : r.serie);
    segs.forEach(([f, nom, col]) => {
      const v = r[f] || 0;
      svg.append('rect').attr('x', x(acc)).attr('y', y0).attr('height', bh).attr('width', Math.max(0, x(acc + v) - x(acc) - 1)).style('fill', col)
        .on('mousemove', (ev) => tip.show(ev, [[r.serie + ' · ' + p.cap1_anio, null], [nom, VZ.num(v, 1) + ' %']])).on('mouseleave', () => tip.hide());
      if (x(acc + v) - x(acc) > 36) svg.append('text').attr('x', x(acc) + 5).attr('y', y0 + bh / 2).attr('dy', '0.35em').style('fill', '#fff').style('font-weight', 500).text(VZ.num(v, 1) + '%');
      acc += v;
    });
    svg.append('text').attr('x', W - 42).attr('y', y0 + bh / 2).attr('dy', '0.35em').style('fill', 'var(--color-fg)').text(VZ.num(r.pct_vaemg, 0) + '%');
  });
});

/* 2. Saldo por rama: pequeños múltiplos */
dash.draw('sm-ramas', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar la balanza comercial.'); return; }
  if (!VZ.ok('saldo_ramas')) return;
  const rows = dash.data('saldo_ramas').data;
  VZ.NUC.forEach((n) => {
    const g = document.createElement('div'); g.className = 'vz-sm-g';
    const h = document.createElement('p'); h.className = 'vz-panel-t'; h.textContent = (n === 'SEIT' ? 'SEIT' : 'Industria automotriz') + ' · escala común dentro del núcleo'; g.appendChild(h);
    const grid = document.createElement('div'); grid.className = 'vz-sm'; g.appendChild(grid); el.appendChild(g);
    const rs = rows.filter((r) => r.nucleo === n);
    const ramas = [...new Set(rs.map((r) => r.rama))];
    const fin = (ra) => (rs.find((r) => r.rama === ra && r.anio === 2025) || {}).saldo_mmd || 0;
    ramas.sort((a, b) => fin(b) - fin(a));
    const cards = ramas.map((ra) => {
      const c = document.createElement('div'); c.className = 'vz-sm-c'; c.tabIndex = 0; c.setAttribute('role', 'button');
      const r0 = rs.find((r) => r.rama === ra);
      c.setAttribute('aria-label', 'Explorar la rama ' + ra + ' ' + r0.nombre);
      const t = document.createElement('p'); t.className = 't'; t.textContent = ra + ' ' + r0.nombre; c.appendChild(t);
      const go = () => { dash.setParams({ nucleo: n, rama: ra }); VZ.ir('explorar'); };
      c.addEventListener('click', go); c.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
      grid.appendChild(c); return [ra, c];
    });
    const ext = d3.extent(rs, (r) => r.saldo_mmd);
    cards.forEach(([ra, c]) => {
      const pts = rs.filter((r) => r.rama === ra).sort((a, b) => a.anio - b.anio);
      const W = Math.max(160, c.clientWidth - 24), H = 84;
      const x = d3.scaleLinear().domain([2003, 2025]).range([2, W - 2]);
      const y = d3.scaleLinear().domain([Math.min(0, ext[0]), Math.max(0, ext[1])]).range([H - 4, 4]);
      const svg = d3.select(c).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Saldo de la rama ' + ra + ', 2003 a 2025');
      svg.append('line').attr('x1', 0).attr('x2', W).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-reference)');
      svg.append('line').attr('x1', x(2018)).attr('x2', x(2018)).attr('y1', 0).attr('y2', H).style('stroke', 'var(--cds-chart-grid)').attr('stroke-dasharray', '3 3');
      svg.append('path').datum(pts).attr('fill', 'none').style('stroke', VZ.col(n)).attr('stroke-width', 2).attr('d', d3.line().x((d) => x(d.anio)).y((d) => y(d.saldo_mmd)));
      const tip = VZ.tip(c);
      svg.append('rect').attr('width', W).attr('height', H).attr('fill', 'transparent').on('mousemove', (ev) => {
        const [px] = d3.pointer(ev); const yr = Math.round(x.invert(px)); const p = pts.find((d) => d.anio === yr);
        if (p) tip.show(ev, [[ra + ' · ' + yr, null], ['Saldo', VZ.signed(p.saldo_mmd, 1) + ' mil millones']]);
      }).on('mouseleave', () => tip.hide());
      const k = document.createElement('p'); k.className = 'k';
      [2003, 2018, 2025].forEach((a, i) => {
        const p = pts.find((d) => d.anio === a); if (!p) return;
        if (i) k.appendChild(document.createTextNode(' · '));
        k.appendChild(document.createTextNode(a + ': '));
        const b = document.createElement('span'); b.textContent = VZ.signed(p.saldo_mmd, 1);
        b.setAttribute('data-source', 'saldo_ramas'); b.setAttribute('data-field', 'saldo_mmd'); b.setAttribute('data-where', 'rama=' + ra + '&anio=' + a);
        k.appendChild(b);
      });
      c.appendChild(k);
    });
  });
});

/* 3. Contenido importado y doméstico de la producción global */
dash.draw('chart-vaemg', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'ramas')) { VZ.msg(el, 'No se pudo cargar el VAEMG.'); return; }
  if (!VZ.ok('vaemg_nucleos')) return;
  const rows = dash.data('vaemg_nucleos').data;
  const segs = [['pct_ci_imp', 'Insumos importados', dash.colors[1]], ['pct_ci_nac', 'Insumos nacionales', dash.colors[2]], ['pct_vab', 'Valor agregado bruto', dash.colors[0]]];
  const boxes = VZ.NUC.map((n) => {
    const w = document.createElement('div');
    const t = document.createElement('p'); t.className = 'vz-panel-t'; t.textContent = n === 'SEIT' ? 'SEIT' : 'Industria automotriz'; w.appendChild(t);
    const b = document.createElement('div'); b.className = 'vz-chart'; b.style.minHeight = '250px'; w.appendChild(b);
    el.appendChild(w); return b;
  });
  VZ.NUC.forEach((n, k) => {
    const box = boxes[k]; const r = rows.filter((x) => x.nucleo === n).sort((a, b) => a.anio - b.anio);
    const W = Math.max(260, box.clientWidth), H = 250, m = { t: 22, r: 6, b: 24, l: 34 };
    const svg = d3.select(box).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Composición de la producción de la manufactura global de ' + n + ', 2003 a 2024');
    const x = d3.scaleBand().domain(r.map((d) => d.anio)).range([m.l, W - m.r]).padding(0.18);
    const y = d3.scaleLinear().domain([0, 100]).range([H - m.b, m.t]);
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => v + '%').tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove());
    const tv = r.map((d) => d.anio).filter((a) => W < 560 ? [2003, 2008, 2013, 2018, 2023].includes(a) : (a - 2003) % 3 === 0 || a === 2024);
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues(tv).tickSizeOuter(0));
    const tip = VZ.tip(box);
    r.forEach((d) => {
      let acc = 0;
      segs.forEach(([f, nom, col]) => {
        const v = d[f] || 0;
        svg.append('rect').attr('x', x(d.anio)).attr('width', x.bandwidth()).attr('y', y(acc + v)).attr('height', Math.max(0, y(acc) - y(acc + v) - 1)).style('fill', col)
          .on('mousemove', (ev) => tip.show(ev, [[n + ' · ' + d.anio, null], ['Insumos importados', VZ.num(d.pct_ci_imp, 1) + ' %'], ['Insumos nacionales', VZ.num(d.pct_ci_nac, 1) + ' %'], ['Valor agregado bruto', VZ.num(d.pct_vab, 1) + ' %'], ['VAEMG', VZ.num(d.pct_vaemg, 1) + ' %']]))
          .on('mouseleave', () => tip.hide());
        acc += v;
      });
      if ([2003, 2018, 2024].includes(d.anio)) svg.append('text').attr('x', x(d.anio) + x.bandwidth() / 2).attr('y', y(100) - 6).attr('text-anchor', 'middle').style('fill', 'var(--color-fg)').text(VZ.num(d.pct_vaemg, 0) + '%');
    });
  });
});

/* 5b. Por rama: saldo bruto con cada grupo de socios */
dash.draw('sel-rama-soc', (sel) => {
  const d = dash.data('ramas'); const p = VZ.p();
  const rs = d.status === 'ok' ? d.data.filter((r) => r.nucleo === p.nuc_soc && r.en_balanza && !r.solo_perimetro_icio) : [];
  sel.replaceChildren(...rs.map((r) => new Option(r.rama + ' ' + r.nombre, String(r.rama))));
  sel.value = p.rama_soc;
  sel.onchange = () => dash.setParams({ rama_soc: sel.value });
});
window.vzSocRama = function (el, p) {
  if (VZ.failed('socios_grupos')) { VZ.msg(el, 'No se pudo cargar el comercio por socio.'); return; }
  if (!VZ.ok('socios_grupos')) return;
  const rows = dash.data('socios_grupos').data.filter((r) => String(r.rama) === p.rama_soc && Number(r.anio) === p.anio_soc).sort((a, b) => b.saldo - a.saldo);
  if (!rows.length) { VZ.msg(el, 'Sin datos para esta rama y año.'); return; }
  const W = Math.max(260, el.clientWidth), bh = 16, gap = 10, H = rows.length * (bh + gap) + 24;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Saldo bruto de la rama ' + p.rama_soc + ' con cada grupo de socios en ' + p.anio_soc);
  const probe = svg.append('g'); let wl = 0;
  probe.selectAll('text').data(rows).join('text').text((d) => d.socio).each(function () { wl = Math.max(wl, this.getComputedTextLength()); });
  probe.remove();
  const l = Math.min(Math.ceil(wl) + 10, W * 0.42);
  const ext = d3.extent(rows, (r) => r.saldo); const x = d3.scaleLinear().domain([Math.min(0, ext[0]), Math.max(0, ext[1])]).nice().range([l + 34, W - 40]);
  svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 0).attr('y2', H - 20).style('stroke', 'var(--cds-chart-reference)');
  svg.append('g').attr('transform', `translate(0,${H - 20})`).call(d3.axisBottom(x).ticks(W < 420 ? 3 : 6).tickFormat((v) => VZ.num(v, 1)).tickSizeOuter(0));
  const tip = VZ.tip(el);
  rows.forEach((r, j) => {
    const y0 = j * (bh + gap);
    svg.append('text').attr('x', l - 6).attr('y', y0 + bh / 2).attr('dy', '0.35em').attr('text-anchor', 'end').text(r.socio);
    svg.append('rect').attr('x', Math.min(x(0), x(r.saldo))).attr('y', y0).attr('height', bh).attr('width', Math.max(1, Math.abs(x(r.saldo) - x(0)))).style('fill', dash.colors[0])
      .on('mousemove', (ev) => tip.show(ev, [[r.socio + ' · ' + p.anio_soc, null], ['Exportaciones', VZ.num(r.X, 2) + ' mil millones'], ['Importaciones', VZ.num(r.M, 2) + ' mil millones'], ['Saldo', VZ.signed(r.saldo, 2) + ' mil millones'], ['Saldo normalizado', VZ.signed(r.saldo_n, 1) + ' %']]))
      .on('mouseleave', () => tip.hide());
    svg.append('text').attr('x', r.saldo >= 0 ? x(r.saldo) + 4 : x(r.saldo) - 4).attr('y', y0 + bh / 2).attr('dy', '0.35em').attr('text-anchor', r.saldo >= 0 ? 'start' : 'end').style('font-size', '11px').text(VZ.signed(r.saldo, Math.abs(r.saldo) < 1 ? 2 : 1));
  });
};
dash.draw('soc-nota', (el) => {
  const p = VZ.p();
  el.textContent = p.soc_modo === 'rama'
    ? 'Por rama: saldo bruto de la balanza con los mismos doce grupos de socios, en miles de millones de dólares. La base «cadenas S+C» distingue seis sectores, no ramas, así que no hay saldo en valor agregado por rama; la suma de las ramas del SEIT (con 3352) o de la automotriz (sin 3336) reproduce el saldo bruto del núcleo.'
    : 'Por núcleo: saldo bruto (balanza por país) y saldo en valor agregado en bienes intermedios (base «cadenas S+C»).';
});

/* 5. Saldo bruto y en valor agregado por socio */
dash.draw('chart-cadenas', (el) => {
  VZ.clear(el);
  if (VZ.failed('cadenas')) { VZ.msg(el, 'No se pudo cargar la base de cadenas.'); return; }
  if (!VZ.ok('cadenas')) return;
  const p = VZ.p(); const a = p.anio_soc;
  if (p.soc_modo === 'rama') { vzSocRama(el, p); return; }
  const rows = dash.data('cadenas').data.filter((r) => r.nucleo === p.nuc_soc && Number(r.anio) === a);
  const socios = [...new Set(rows.map((r) => r.socio))];
  const b = (s, m) => (rows.find((r) => r.socio === s && r.medida === m) || {}).saldo;
  socios.sort((s1, s2) => (b(s2, 'Bruto') || 0) - (b(s1, 'Bruto') || 0));
  if (!socios.length) { VZ.msg(el, 'Sin datos.'); return; }
  const W = Math.max(260, el.clientWidth), bh = 14, gap = 12, H = socios.length * (2 * bh + gap) + 24;
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Saldo bruto y en valor agregado de ' + p.nuc_soc + ' por socio en ' + a);
  const probe = svg.append('g'); let wl = 0;
  probe.selectAll('text').data(socios).join('text').text((d) => d).each(function () { wl = Math.max(wl, this.getComputedTextLength()); });
  probe.remove();
  const l = Math.min(Math.ceil(wl) + 10, W * 0.42);
  const ext = d3.extent(rows, (r) => r.saldo); const x = d3.scaleLinear().domain([Math.min(0, ext[0]), Math.max(0, ext[1])]).nice().range([l + 34, W - 40]);
  svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 0).attr('y2', H - 20).style('stroke', 'var(--cds-chart-reference)');
  svg.append('g').attr('transform', `translate(0,${H - 20})`).call(d3.axisBottom(x).ticks(W < 420 ? 3 : 6).tickFormat((v) => VZ.num(v, 0)).tickSizeOuter(0));
  const tip = VZ.tip(el);
  socios.forEach((s, j) => {
    const y0 = j * (2 * bh + gap);
    svg.append('text').attr('x', l - 6).attr('y', y0 + bh).attr('dy', '0.35em').attr('text-anchor', 'end').text(s);
    ['Bruto', 'Valor agregado'].forEach((m, k) => {
      const v = b(s, m); if (v == null) return;
      svg.append('rect').attr('x', Math.min(x(0), x(v))).attr('y', y0 + k * bh).attr('height', bh - 1).attr('width', Math.max(1, Math.abs(x(v) - x(0)))).style('fill', dash.colors[k])
        .on('mousemove', (ev) => tip.show(ev, [[s + ' · ' + a, null], ['Saldo ' + (k ? 'en valor agregado' : 'bruto'), VZ.signed(v, 1) + ' mil millones']])).on('mouseleave', () => tip.hide());
      svg.append('text').attr('x', v >= 0 ? x(v) + 4 : x(v) - 4).attr('y', y0 + k * bh + bh / 2).attr('dy', '0.35em').attr('text-anchor', v >= 0 ? 'start' : 'end').style('font-size', '11px').text(VZ.signed(v, 1));
    });
  });
});
