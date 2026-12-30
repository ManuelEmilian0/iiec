dash.draw('sel-rama', (sel) => {
  const d = dash.data('ramas'); const p = VZ.p();
  const rs = d.status === 'ok' ? d.data.filter((r) => r.nucleo === p.nucleo && !r.solo_perimetro_icio) : [];
  sel.replaceChildren(...rs.map((r) => new Option(r.rama + ' ' + r.nombre, String(r.rama))));
  sel.value = p.rama;
  sel.onchange = () => dash.setParams({ rama: sel.value });
});

dash.draw('ficha-cab', (el) => {
  VZ.clear(el);
  if (dash.data('ramas').status !== 'ok') return;
  const r = VZ.rama(VZ.p().rama); if (!r) return;
  const box = document.createElement('div'); box.className = 'vz-fh';
  const t = document.createElement('strong'); t.textContent = r.rama + ' · ' + r.nombre; box.appendChild(t);
  [['Balanza', r.en_balanza], ['MIP 2018', r.en_mip], ['Censos', r.en_censos], ['Perímetro ICIO', r.en_icio]].forEach(([n, on]) => {
    const b = document.createElement('span'); b.className = 'vz-badge' + (on ? ' on' : ''); b.textContent = (on ? '✓ ' : '✕ ') + n; box.appendChild(b);
  });
  el.appendChild(box);
});

const VZ_FUENTES = [
  ['Balanza comercial', 'Dólares FOB · comercio de mercancías asignado a la rama'],
  ['MIP 2018', 'Pesos de 2018 a precios básicos · suma de las clases de la rama'],
  ['VAEMG', 'Pesos corrientes a precios básicos · solo empresas de la manufactura global'],
  ['Censos Económicos', 'Censo 2019, datos de 2018 · total nacional de la rama']
];
dash.draw('ficha', (el) => {
  VZ.clear(el);
  if (VZ.failed('valores', 'indicadores')) { VZ.msg(el, 'No se pudieron cargar los valores.'); return; }
  if (!VZ.ok('valores', 'indicadores', 'ramas')) return;
  const p = VZ.p(); const dic = dash.data('indicadores').data;
  const vals = dash.data('valores').data.filter((v) => String(v.rama) === p.rama && Number(v.anio) === 2018);
  VZ_FUENTES.forEach(([f, sub]) => {
    const card = document.createElement('div'); card.className = 'vz-card'; card.style.background = 'var(--color-bg)';
    const h = document.createElement('p'); h.className = 'vz-fuente'; h.textContent = f; card.appendChild(h);
    const s = document.createElement('p'); s.className = 'vz-fmeta'; s.textContent = sub; card.appendChild(s);
    const inds = dic.filter((i) => i.fuente === f && vals.some((v) => v.indicador === i.id));
    if (!inds.length) { const e = document.createElement('p'); e.className = 'vz-empty'; e.textContent = f === 'Balanza comercial' || f === 'VAEMG' ? 'Sin dato: la rama no es de mercancías o no está en esta fuente.' : 'Sin dato para esta rama en 2018 (fuera del perímetro de esta fuente o con otro código SCIAN).'; card.appendChild(e); }
    inds.forEach((i) => {
      const v = vals.find((x) => x.indicador === i.id);
      const row = document.createElement('div'); row.className = 'vz-row';
      const n = document.createElement('span'); n.className = 'n'; n.textContent = i.nombre; row.appendChild(n);
      const val = document.createElement('span'); val.className = 'v';
      val.textContent = (i.id.endsWith('saldo') || i.id.endsWith('saldo_n')) ? VZ.signed(Number(v.valor)) : VZ.num(Number(v.valor), /^(unidades|personas)$/.test(i.unidad) ? 0 : undefined);
      val.setAttribute('data-source', 'valores'); val.setAttribute('data-field', 'valor');
      val.setAttribute('data-where', 'rama=' + p.rama + '&anio=2018&indicador=' + i.id);
      row.appendChild(val);
      const u = document.createElement('span'); u.className = 'u';
      [i.tipo_dato, i.expresion, i.etapa].forEach((t) => { const g = document.createElement('span'); g.className = 'vz-tag'; g.textContent = t; u.appendChild(g); });
      u.appendChild(document.createTextNode(i.unidad)); row.appendChild(u);
      const det = document.createElement('details'); const sm = document.createElement('summary'); sm.textContent = 'Cálculo'; det.appendChild(sm);
      const dl = document.createElement('dl');
      [['Fórmula', i.formula], ['Nivel', i.nivel], ['Años', i.anios], ['Script', i.script], ['Figuras', i.figuras], ['Regla', i.regla]].forEach(([a, b]) => {
        const dt = document.createElement('dt'); dt.textContent = a; const dd = document.createElement('dd'); dd.textContent = b; dl.appendChild(dt); dl.appendChild(dd);
      });
      det.appendChild(dl); row.appendChild(det); card.appendChild(row);
    });
    el.appendChild(card);
  });
});

const VZ_SERIES = ['bc_saldo_n', 'bc_X', 'bc_M', 'bc_saldo', 'vg_pct_vaemg', 'vg_pct_ci_nac', 'vg_pct_ci_imp', 'vg_PMG', 'vg_VAEMG', 'ce_PO', 'ce_UE', 'ce_VACB', 'ce_PBT'];
dash.draw('sel-ind', (sel) => {
  const d = dash.data('indicadores'); const p = VZ.p();
  const m = d.status === 'ok' ? VZ.dic() : new Map();
  sel.replaceChildren(...VZ_SERIES.filter((k) => m.has(k)).map((k) => new Option(m.get(k).nombre + ' · ' + m.get(k).fuente, k)));
  sel.value = p.ind;
  sel.onchange = () => dash.setParams({ ind: sel.value });
});
dash.draw('tray-titulo', (el) => {
  if (!VZ.ok('indicadores', 'ramas')) { el.textContent = ''; return; }
  const p = VZ.p(); const i = VZ.dic().get(p.ind); const r = VZ.rama(p.rama);
  el.textContent = (r ? r.rama + ' ' + r.nombre : p.rama) + ' · ' + (i ? i.nombre + ', ' + i.unidad : '');
});
dash.draw('chart-tray', (el) => {
  if (VZ.failed('valores')) { VZ.msg(el, 'No se pudieron cargar los valores.'); return; }
  if (!VZ.ok('valores', 'indicadores', 'ramas')) { VZ.clear(el); return; }
  const p = VZ.p(); const i = VZ.dic().get(p.ind);
  const pts = dash.data('valores').data.filter((v) => String(v.rama) === p.rama && v.indicador === p.ind).map((v) => ({ x: Number(v.anio), y: Number(v.valor) }));
  const r = VZ.rama(p.rama);
  vzLine(el, [{ name: r ? r.rama : p.rama, color: VZ.col(p.nucleo), pts, dots: p.ind.startsWith('ce_') }], {
    xdom: [2003, 2025], zeroFree: !(p.ind.startsWith('bc_saldo')),
    label: 'Trayectoria de ' + (i ? i.nombre : p.ind) + ' para la rama ' + p.rama,
    empty: 'Esta rama no tiene datos de este indicador: las ramas de servicios solo están en la MIP 2018 y en los Censos.',
    fmt: (v) => (p.ind.startsWith('bc_saldo') ? VZ.signed(v) : VZ.num(v, i && /^(unidades|personas)$/.test(i.unidad) ? 0 : undefined)) + ' ' + (i ? i.unidad : '')
  });
});
dash.draw('tray-ficha', (el) => {
  VZ.clear(el);
  if (dash.data('indicadores').status !== 'ok') return;
  const i = VZ.dic().get(VZ.p().ind); if (!i) return;
  const p1 = document.createElement('p'); p1.style.margin = '8px 0 0';
  [i.tipo_dato, i.expresion, i.etapa].forEach((t) => { const g = document.createElement('span'); g.className = 'vz-tag'; g.textContent = t; p1.appendChild(g); });
  p1.appendChild(document.createTextNode(' Fórmula: ' + i.formula + ' · Años: ' + i.anios + ' · Script: ' + i.script));
  const p2 = document.createElement('p'); p2.style.margin = '4px 0 0'; p2.textContent = i.regla + ' La línea punteada marca 2018.';
  el.appendChild(p1); el.appendChild(p2);
});

dash.draw('chart-socios', (el) => {
  VZ.clear(el);
  if (VZ.failed('socios')) { VZ.msg(el, 'No se pudo cargar el comercio por país.'); return; }
  if (!VZ.ok('socios', 'ramas')) return;
  const p = VZ.p();
  const rows = dash.data('socios').data.filter((r) => String(r.rama) === p.rama && Number(r.anio) === p.anio);
  if (!rows.length) { VZ.msg(el, 'La balanza comercial no cubre esta rama (servicios) o no hay datos para el año.'); return; }
  const boxes = ['Exportaciones', 'Importaciones'].map((f) => {
    const box = document.createElement('div'); box.className = 'vz-chart'; box.style.minHeight = '240px';
    box.setAttribute('data-source', 'socios'); box.setAttribute('id', 'socios-' + f.toLowerCase());
    const t = document.createElement('p'); t.className = 'vz-fuente'; t.textContent = f; box.appendChild(t);
    el.appendChild(box);
    return box;
  });
  ['Exportaciones', 'Importaciones'].forEach((f, k) => {
    const box = boxes[k];
    const rs = rows.filter((r) => r.flujo === f && r.socio !== 'Sin país asignado');
    const resto = rs.filter((r) => r.socio === 'Resto de países y códigos');
    const top = rs.filter((r) => r.socio !== 'Resto de países y códigos').sort((a, b) => b.musd - a.musd).concat(resto);
    const W = Math.max(260, box.clientWidth), bh = 20, gap = 6, H = top.length * (bh + gap) + 6;
    const svg = d3.select(box).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', f + ' de la rama ' + p.rama + ' por país en ' + p.anio);
    const probe = svg.append('g'); let wl = 0, wv = 0;
    probe.selectAll('text').data(top).join('text').text((d) => d.socio).each(function () { wl = Math.max(wl, this.getComputedTextLength()); });
    probe.selectAll('text.v').data(top).join('text').attr('class', 'v').text((d) => VZ.num(d.musd)).each(function () { wv = Math.max(wv, this.getComputedTextLength()); });
    probe.remove();
    const l = Math.min(Math.ceil(wl) + 10, W * 0.45), x = d3.scaleLinear().domain([0, d3.max(top, (d) => d.musd) || 1]).range([l, W - wv - 10]);
    const tip = VZ.tip(box);
    const g = svg.selectAll('g.b').data(top).join('g').attr('transform', (d, j) => `translate(0,${j * (bh + gap)})`);
    g.append('text').attr('x', l - 8).attr('y', bh / 2).attr('dy', '0.35em').attr('text-anchor', 'end').text((d) => d.socio);
    g.append('rect').attr('x', l).attr('height', bh).attr('rx', 3).attr('width', (d) => Math.max(1, x(d.musd) - l))
      .style('fill', (d) => d.socio.startsWith('Resto') ? 'var(--cds-chart-muted)' : dash.colors[k])
      .on('mousemove', (ev, d) => tip.show(ev, [[d.socio, null], [f, VZ.num(d.musd) + ' millones de dólares']])).on('mouseleave', () => tip.hide());
    g.append('text').attr('x', (d) => x(d.musd) + 5).attr('y', bh / 2).attr('dy', '0.35em').text((d) => VZ.num(d.musd));
  });
});
dash.draw('socios-nota', (el) => {
  if (!VZ.ok('socios')) { el.textContent = ''; return; }
  const p = VZ.p();
  const sp = dash.data('socios').data.filter((r) => String(r.rama) === p.rama && Number(r.anio) === p.anio && r.socio === 'Sin país asignado');
  const tx = sp.map((r) => r.flujo.toLowerCase() + ': ' + VZ.signed(r.musd) + ' millones').join('; ');
  el.textContent = 'Fuente: INEGI, Balanza Comercial de Mercancías de México, valores asignados a la rama por país. ' +
    (tx ? 'Sin país asignado (total de la rama menos la suma de países) — ' + tx + '. ' : '') +
    '«Resto» incluye los demás países y los códigos que no son país (ZYA, ZZZ, EMU).';
});

dash.draw('nucleo-titulo', (el) => { const n = VZ.p().nucleo; el.textContent = 'Núcleo ' + n + ' en la MIP 2018' + (n === 'SEIT' ? ': incluye 12 ramas de servicios de información, telecomunicaciones y cómputo' : ': cuatro ramas manufactureras'); });
const VZ_BLOQ = ['Mismo núcleo', 'Otro núcleo', 'Resto de la economía'];
const vzBloqCol = (j) => j < 2 ? dash.colors[j] : 'var(--cds-chart-muted)';
dash.draw('bloques-leyenda', (el) => {
  VZ.clear(el);
  VZ_BLOQ.forEach((b, j) => { const s = document.createElement('span'); const i = document.createElement('i'); i.style.background = vzBloqCol(j); s.appendChild(i); s.appendChild(document.createTextNode(b)); el.appendChild(s); });
});
dash.draw('chart-bloques', (el) => {
  VZ.clear(el);
  if (VZ.failed('mip_bloques')) { VZ.msg(el, 'No se pudo cargar la MIP.'); return; }
  if (!VZ.ok('mip_bloques')) return;
  const n = VZ.p().nucleo;
  const rows = dash.data('mip_bloques').data.filter((r) => r.nucleo === n);
  const flujos = ['Compras nacionales', 'Compras importadas', 'Ventas nacionales'];
  const W = Math.max(260, el.clientWidth), bh = 26, gap = 22, H = flujos.length * (bh + gap);
  const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('height', H).attr('role', 'img').attr('aria-label', 'Compras y ventas intermedias del núcleo ' + n + ' por bloque, MIP 2018');
  const tip = VZ.tip(el);
  flujos.forEach((f, k) => {
    const rs = VZ_BLOQ.map((b) => rows.find((r) => r.flujo === f && r.bloque === b)).filter(Boolean);
    const tot = d3.sum(rs, (r) => r.mdp);
    const y0 = k * (bh + gap);
    svg.append('text').attr('x', 0).attr('y', y0 + 11).text(f + ' · ' + VZ.num(tot) + ' millones de pesos');
    let acc = 0; const x = d3.scaleLinear().domain([0, tot || 1]).range([0, W]);
    rs.forEach((r) => {
      const j = VZ_BLOQ.indexOf(r.bloque);
      svg.append('rect').attr('x', x(acc)).attr('y', y0 + 16).attr('height', bh - 8).attr('width', Math.max(0, x(r.mdp) - 1)).style('fill', vzBloqCol(j))
        .on('mousemove', (ev) => tip.show(ev, [[f, null], [r.bloque, VZ.num(r.mdp) + ' millones de pesos (' + d3.format('.1f')(100 * r.mdp / tot) + ' %)']])).on('mouseleave', () => tip.hide());
      if (x(r.mdp) > 34) svg.append('text').attr('x', x(acc) + 4).attr('y', y0 + 16 + (bh - 8) / 2).attr('dy', '0.35em').style('fill', 'var(--color-panel)').text(d3.format('.0f')(100 * r.mdp / tot) + '%');
      acc += r.mdp;
    });
  });
});

function vzTabla(id, cols) {
  return (tb) => {
    VZ.clear(tb);
    const d = dash.data(id); if (d.status !== 'ok') return;
    d.data.forEach((r) => {
      const tr = document.createElement('tr');
      cols.forEach((c) => { const td = document.createElement('td'); td.textContent = r[c] == null ? '' : String(r[c]); tr.appendChild(td); });
      tb.appendChild(tr);
    });
  };
}
dash.draw('tabla-dic', vzTabla('indicadores', ['id', 'nombre', 'fuente', 'unidad', 'tipo_dato', 'expresion', 'etapa', 'formula', 'anios', 'script', 'regla']));
dash.draw('tabla-fuentes', vzTabla('fuentes', ['fuente', 'archivo', 'sha256', 'anios', 'unidad', 'pasos']));
