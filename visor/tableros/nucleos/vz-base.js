(function () {
  const V = window.VZ = {};
  V.NUC = ['Automotriz', 'SEIT'];
  V.col = (n) => n === 'SEIT' ? dash.colors[1] : dash.colors[0];
  V.DEF = { nucleo: 'Automotriz', rama: '3363', ind: 'bc_saldo_n', anio: 2018, anio_dep: 2024, nuc_soc: 'SEIT', anio_soc: 2022, soc_modo: 'nucleo', rama_soc: '3344',
    cap1: 'balanza', cap1_ind: 'saldo_n', cap1_anio: 2024, cap3: 'composicion', c3_comp: 'ci_nac', c3_med: 'pct', c3_nivel: 'nucleo', c3_rama: '3344', dep_nuc: 'Ambos', dep_cmp: 2003 };
  V.p = () => {
    const p = dash.params(); const o = {};
    Object.keys(V.DEF).forEach((k) => { const v = p[k] == null || p[k] === '' ? V.DEF[k] : p[k]; o[k] = typeof V.DEF[k] === 'number' ? Number(v) : String(v); });
    return o;
  };
  V.ok = (...ids) => ids.every((i) => dash.data(i).status === 'ok' && dash.data(i).data);
  V.failed = (...ids) => ids.some((i) => ['error', 'missing'].includes(dash.data(i).status));
  V.num = (v, d) => {
    if (v == null || isNaN(v)) return '—';
    const a = Math.abs(v);
    const dd = d != null ? d : (a >= 1000 ? 0 : 1);
    return (v < 0 ? '−' : '') + d3.format(',.' + dd + 'f')(a);
  };
  V.signed = (v, d) => (v > 0 ? '+' : '') + V.num(v, d);
  V.dic = () => { const m = new Map(); dash.data('indicadores').data.forEach((r) => m.set(r.id, r)); return m; };
  V.rama = (r) => dash.data('ramas').data.find((x) => String(x.rama) === String(r));
  V.clear = (el) => { while (el.firstChild) el.removeChild(el.firstChild); };
  V.msg = (el, t) => { V.clear(el); const p = document.createElement('p'); p.className = 'vz-empty'; p.textContent = t; el.appendChild(p); };
  V.where = (s) => {
    const o = {};
    (s || '').split('&').filter(Boolean).forEach((kv) => { const [k, v] = kv.split('='); o[decodeURIComponent(k)] = decodeURIComponent(v || ''); });
    return o;
  };
  V.find = (rows, w) => rows.find((r) => Object.keys(w).every((k) => String(r[k]) === w[k]));
  V.tip = (el) => {
    let t = el.querySelector(':scope > .vz-tip');
    if (!t) { t = document.createElement('div'); t.className = 'vz-tip'; t.hidden = true; el.appendChild(t); }
    return {
      show(ev, lines) {
        V.clear(t);
        lines.forEach(([a, b]) => { const d = document.createElement('div'); if (b != null) { const s = document.createElement('span'); s.textContent = a + ' '; d.appendChild(s); d.appendChild(document.createTextNode(b)); } else d.textContent = a; t.appendChild(d); });
        t.hidden = false;
        const r = el.getBoundingClientRect();
        let x = ev.clientX - r.left + 12, y = ev.clientY - r.top + 12;
        if (x + t.offsetWidth > r.width) x = Math.max(0, ev.clientX - r.left - t.offsetWidth - 12);
        t.style.left = x + 'px'; t.style.top = y + 'px';
      },
      hide() { t.hidden = true; }
    };
  };
  V.CORTO = { '3336': 'Motores y transmisiones', '3341': 'Computadoras', '3342': 'Equipo de comunicación', '3343': 'Audio y video', '3344': 'Componentes electrónicos', '3345': 'Instrumentos de medición', '3346': 'Medios magnéticos', '3351': 'Iluminación', '3353': 'Generación eléctrica', '3359': 'Otros equipos eléctricos', '3361': 'Automóviles y camiones', '3362': 'Carrocerías', '3363': 'Autopartes' };
  V.ir = (id) => { document.querySelectorAll('#' + id).forEach((e) => e.scrollIntoView({ block: 'start' })); };
})();

dash.calc('saldo_nucleos', {
  title: 'Saldo comercial por núcleo',
  description: 'Suma del saldo comercial (X − M) de las ramas de cada núcleo, en miles de millones de dólares; excluye la rama 3352, que solo pertenece al perímetro ICIO.',
  inputs: ['valores', 'ramas'],
  fn: (valores, ramas) => {
    const nuc = new Map(ramas.filter((r) => !r.solo_perimetro_icio).map((r) => [String(r.rama), r.nucleo]));
    const acc = new Map();
    valores.filter((v) => v.indicador === 'bc_saldo' && nuc.has(String(v.rama))).forEach((v) => {
      const k = nuc.get(String(v.rama)) + '|' + v.anio;
      acc.set(k, (acc.get(k) || 0) + Number(v.valor));
    });
    return [...acc].map(([k, s]) => { const [nucleo, anio] = k.split('|'); return { nucleo, anio: Number(anio), saldo_mmd: Math.round(s) / 1000 }; })
      .sort((a, b) => a.nucleo.localeCompare(b.nucleo) || a.anio - b.anio);
  }
});

dash.calc('comercio_nucleos', {
  title: 'Exportaciones, importaciones y saldo por núcleo',
  description: 'Suma de las ramas de cada núcleo (sin 3352) y de los dos núcleos juntos («Ambos»), en miles de millones de dólares FOB corrientes.',
  inputs: ['valores', 'ramas'],
  fn: (valores, ramas) => {
    const nuc = new Map(ramas.filter((r) => !r.solo_perimetro_icio).map((r) => [String(r.rama), r.nucleo]));
    const acc = new Map();
    const add = (n, a, campo, v) => { const k = n + '|' + a; const o = acc.get(k) || { nucleo: n, anio: a, X: 0, M: 0 }; o[campo] += v; acc.set(k, o); };
    valores.filter((v) => (v.indicador === 'bc_X' || v.indicador === 'bc_M') && nuc.has(String(v.rama))).forEach((v) => {
      const campo = v.indicador === 'bc_X' ? 'X' : 'M';
      add(nuc.get(String(v.rama)), Number(v.anio), campo, Number(v.valor));
      add('Ambos', Number(v.anio), campo, Number(v.valor));
    });
    return [...acc.values()].map((o) => ({ nucleo: o.nucleo, anio: o.anio, X_mmd: Math.round(o.X) / 1000, M_mmd: Math.round(o.M) / 1000, saldo_mmd: Math.round(o.X - o.M) / 1000 }))
      .sort((a, b) => a.nucleo.localeCompare(b.nucleo) || a.anio - b.anio);
  }
});

dash.calc('resumen_seit', {
  title: 'Años con déficit del SEIT desde 2010',
  description: 'Cuenta los años de 2010 en adelante en que el saldo comercial del SEIT es negativo.',
  inputs: ['saldo_nucleos'],
  fn: (saldo_nucleos) => {
    const r = saldo_nucleos.filter((x) => x.nucleo === 'SEIT' && x.anio >= 2010);
    return [{ grupo: 'SEIT', anios_deficit: r.filter((x) => x.saldo_mmd < 0).length, anios: r.length }];
  }
});

dash.calc('saldo_ramas', {
  title: 'Saldo comercial por rama',
  description: 'Saldo, exportaciones e importaciones de cada rama de los núcleos (sin 3352), en miles de millones de dólares FOB corrientes.',
  inputs: ['valores', 'ramas'],
  fn: (valores, ramas) => {
    const info = new Map(ramas.filter((r) => !r.solo_perimetro_icio && r.en_balanza).map((r) => [String(r.rama), r]));
    const acc = new Map();
    valores.filter((v) => ['bc_X', 'bc_M', 'bc_saldo'].includes(v.indicador) && info.has(String(v.rama))).forEach((v) => {
      const k = v.rama + '|' + v.anio;
      const r = info.get(String(v.rama));
      const o = acc.get(k) || { rama: String(v.rama), nucleo: r.nucleo, nombre: r.nombre, anio: Number(v.anio) };
      o[{ bc_X: 'X_mmd', bc_M: 'M_mmd', bc_saldo: 'saldo_mmd' }[v.indicador]] = Math.round(Number(v.valor)) / 1000;
      acc.set(k, o);
    });
    return [...acc.values()].sort((a, b) => a.rama.localeCompare(b.rama) || a.anio - b.anio);
  }
});

dash.calc('vaemg_nucleos', {
  title: 'Composición de la producción de la manufactura global por núcleo',
  description: 'Suma de las ramas de cada núcleo (sin 3352): insumos importados, insumos nacionales, valor agregado bruto y VAEMG como porcentaje de la PMG.',
  inputs: ['valores', 'ramas'],
  fn: (valores, ramas) => {
    const nuc = new Map(ramas.filter((r) => !r.solo_perimetro_icio).map((r) => [String(r.rama), r.nucleo]));
    const campos = { vg_PMG: 'PMG', vg_CI_imp: 'CI_imp', vg_CI_nac: 'CI_nac', vg_VAB: 'VAB' };
    const acc = new Map();
    valores.filter((v) => campos[v.indicador] && nuc.has(String(v.rama))).forEach((v) => {
      const n = nuc.get(String(v.rama)); const k = n + '|' + v.anio;
      const o = acc.get(k) || { nucleo: n, anio: Number(v.anio), PMG: 0, CI_imp: 0, CI_nac: 0, VAB: 0 };
      o[campos[v.indicador]] += Number(v.valor); acc.set(k, o);
    });
    const r1 = (x) => Math.round(x * 10) / 10;
    return [...acc.values()].map((o) => ({
      nucleo: o.nucleo, anio: o.anio,
      pct_ci_imp: r1(100 * o.CI_imp / o.PMG), pct_ci_nac: r1(100 * o.CI_nac / o.PMG),
      pct_vab: r1(100 * o.VAB / o.PMG), pct_vaemg: r1(100 * (o.CI_nac + o.VAB) / o.PMG)
    })).sort((a, b) => a.nucleo.localeCompare(b.nucleo) || a.anio - b.anio);
  }
});

dash.calc('dependencia', {
  title: 'Saldo normalizado e insumos importados por rama',
  description: 'Para cada rama y año de 2003 a 2024: saldo normalizado de la balanza, insumos importados como % de la PMG (VAEMG) y exportaciones en miles de millones de dólares.',
  inputs: ['valores', 'ramas'],
  fn: (valores, ramas) => {
    const info = new Map(ramas.filter((r) => !r.solo_perimetro_icio && r.en_balanza).map((r) => [String(r.rama), r]));
    const acc = new Map();
    valores.filter((v) => ['bc_saldo_n', 'vg_pct_ci_imp', 'bc_X'].includes(v.indicador) && info.has(String(v.rama)) && Number(v.anio) <= 2024).forEach((v) => {
      const k = v.rama + '|' + v.anio; const r = info.get(String(v.rama));
      const o = acc.get(k) || { rama: String(v.rama), nucleo: r.nucleo, nombre: r.nombre, anio: Number(v.anio) };
      o[{ bc_saldo_n: 'saldo_n', vg_pct_ci_imp: 'pct_ci_imp', bc_X: 'X_mmd' }[v.indicador]] = v.indicador === 'bc_X' ? Math.round(Number(v.valor)) / 1000 : Math.round(Number(v.valor) * 10) / 10;
      acc.set(k, o);
    });
    return [...acc.values()].filter((o) => o.saldo_n != null && o.pct_ci_imp != null).sort((a, b) => a.rama.localeCompare(b.rama) || a.anio - b.anio);
  }
});

dash.calc('correlacion', {
  title: 'Correlación entre saldo normalizado e insumos importados',
  description: 'Coeficiente de correlación de Pearson entre las dos variables, sobre todas las parejas rama-año de 2003 a 2024, para todas las ramas y por núcleo.',
  inputs: ['dependencia'],
  fn: (dependencia) => {
    const r = (rows) => {
      const n = rows.length; const mx = d3.mean(rows, (d) => d.pct_ci_imp); const my = d3.mean(rows, (d) => d.saldo_n);
      let sxy = 0, sxx = 0, syy = 0;
      rows.forEach((d) => { const a = d.pct_ci_imp - mx, b = d.saldo_n - my; sxy += a * b; sxx += a * a; syy += b * b; });
      return { r: Math.round(1000 * sxy / Math.sqrt(sxx * syy)) / 1000, n };
    };
    return [{ grupo: 'Todas', ...r(dependencia) }, ...['Automotriz', 'SEIT'].map((g) => ({ grupo: g, ...r(dependencia.filter((d) => d.nucleo === g)) }))];
  }
});

dash.calc('desempeno_nucleos', {
  title: 'Desempeño comercial e industrial por núcleo',
  description: 'Por núcleo y año: exportaciones, saldo y saldo normalizado (balanza); producción, VAB, VAEMG e insumos nacionales (VAEMG); personal ocupado, unidades y valor agregado censal (Censos, el SEIT incluye servicios); orientación exportadora e intensidad importadora (MIP 2018).',
  inputs: ['valores', 'ramas'],
  fn: (valores, ramas) => {
    const nuc = new Map(ramas.filter((r) => !r.solo_perimetro_icio).map((r) => [String(r.rama), r.nucleo]));
    const acc = new Map();
    const add = (n, a, k, v) => { const key = n + '|' + a; const o = acc.get(key) || { nucleo: n, anio: a }; o[k] = (o[k] || 0) + v; acc.set(key, o); };
    const campo = { bc_X: 'X', bc_M: 'M', vg_PMG: 'PMG', vg_CI_nac: 'CI_nac', vg_VAB: 'VAB', vg_VAEMG: 'VAEMG', ce_PO: 'po', ce_UE: 'ue', ce_VACB: 'vacb', mip_X: 'mX', mip_x: 'mx', mip_Zm: 'mZm' };
    valores.filter((v) => campo[v.indicador] && nuc.has(String(v.rama))).forEach((v) => add(nuc.get(String(v.rama)), Number(v.anio), campo[v.indicador], Number(v.valor)));
    const out = [];
    const put = (o, indicador, valor) => { if (valor != null && isFinite(valor)) out.push({ nucleo: o.nucleo, anio: o.anio, indicador, valor: Math.round(valor * 1000) / 1000 }); };
    acc.forEach((o) => {
      if (o.X != null) { put(o, 'X_mmd', o.X / 1000); put(o, 'saldo_mmd', (o.X - o.M) / 1000); put(o, 'saldo_n', 100 * (o.X - o.M) / (o.X + o.M)); }
      if (o.PMG) { put(o, 'pmg', o.PMG); put(o, 'vab', o.VAB); put(o, 'vaemg', o.VAEMG); put(o, 'pct_vaemg', 100 * o.VAEMG / o.PMG); put(o, 'pct_ci_nac', 100 * o.CI_nac / o.PMG); }
      if (o.po != null) { put(o, 'po', o.po); put(o, 'ue', o.ue); put(o, 'vacb', o.vacb); }
      if (o.mx) { put(o, 'orient_mip', 100 * o.mX / o.mx); put(o, 'intens_mip', 100 * o.mZm / o.mx); }
    });
    return out.sort((a, b) => a.nucleo.localeCompare(b.nucleo) || a.indicador.localeCompare(b.indicador) || a.anio - b.anio);
  }
});

dash.calc('vaemg_largo', {
  title: 'Composición de la producción global: núcleos, ramas y manufactura global',
  description: 'Insumos importados, insumos nacionales, VAB y VAEMG en millones de pesos y como % de la PMG, para cada núcleo (sin 3352), cada rama y el total de la manufactura global.',
  inputs: ['valores', 'ramas', 'referencias'],
  fn: (valores, ramas, referencias) => {
    const info = new Map(ramas.filter((r) => !r.solo_perimetro_icio).map((r) => [String(r.rama), r]));
    const campo = { vg_PMG: 'PMG', vg_CI_imp: 'CI_imp', vg_CI_nac: 'CI_nac', vg_VAB: 'VAB', vg_VAEMG: 'VAEMG' };
    const acc = new Map();
    const add = (serie, tipo, nucleo, a, k, v) => { const key = serie + '|' + a; const o = acc.get(key) || { serie, tipo, nucleo, anio: a }; o[k] = (o[k] || 0) + v; acc.set(key, o); };
    valores.filter((v) => campo[v.indicador] && info.has(String(v.rama))).forEach((v) => {
      const r = info.get(String(v.rama)); const a = Number(v.anio); const k = campo[v.indicador]; const x = Number(v.valor);
      add(String(v.rama), 'rama', r.nucleo, a, k, x); add(r.nucleo, 'nucleo', r.nucleo, a, k, x);
    });
    const r1 = (x) => Math.round(x * 100) / 100;
    const out = [...acc.values()].map((o) => ({ serie: o.serie, tipo: o.tipo, nucleo: o.nucleo, anio: o.anio,
      ci_imp: Math.round(o.CI_imp), ci_nac: Math.round(o.CI_nac), vab: Math.round(o.VAB), vaemg: Math.round(o.CI_nac + o.VAB), pmg: Math.round(o.PMG),
      pct_ci_imp: r1(100 * o.CI_imp / o.PMG), pct_ci_nac: r1(100 * o.CI_nac / o.PMG), pct_vab: r1(100 * o.VAB / o.PMG), pct_vaemg: r1(100 * (o.CI_nac + o.VAB) / o.PMG) }));
    const mg = new Map();
    referencias.filter((r) => r.referencia === 'Manufactura global' && String(r.indicador).startsWith('pct_')).forEach((r) => {
      const o = mg.get(r.anio) || { serie: 'Manufactura global', tipo: 'total', nucleo: '', anio: Number(r.anio) }; o[r.indicador] = r1(Number(r.valor)); mg.set(r.anio, o);
    });
    return out.concat([...mg.values()]).sort((a, b) => a.serie.localeCompare(b.serie) || a.anio - b.anio);
  }
});

dash.calc('tendencias_vaemg', {
  title: 'Tendencias de la composición de la producción global',
  description: 'Recta de mínimos cuadrados por serie, componente y medida en 2003–2018 (p1) y 2018–2024 (p2): pendiente por año, valores observados al inicio y al final, y cambio porcentual del monto.',
  inputs: ['vaemg_largo'],
  fn: (vaemg_largo) => {
    const out = [];
    const series = [...new Set(vaemg_largo.filter((r) => r.tipo !== 'total').map((r) => r.serie))];
    series.forEach((serie) => {
      const rs = vaemg_largo.filter((r) => r.serie === serie);
      ['ci_nac', 'ci_imp', 'vab', 'vaemg'].forEach((comp) => {
        [['pct', 'pct_' + comp], ['monto', comp]].forEach(([medida, campo]) => {
          [['p1', 2003, 2018], ['p2', 2018, 2024]].forEach(([periodo, a0, a1]) => {
            const pts = rs.filter((r) => r.anio >= a0 && r.anio <= a1 && r[campo] != null).map((r) => [r.anio, Number(r[campo])]);
            if (pts.length < 3) return;
            const mx = d3.mean(pts, (d) => d[0]), my = d3.mean(pts, (d) => d[1]);
            const b = d3.sum(pts, (d) => (d[0] - mx) * (d[1] - my)) / d3.sum(pts, (d) => (d[0] - mx) ** 2);
            const ini = (pts.find((d) => d[0] === a0) || [])[1], fin = (pts.find((d) => d[0] === a1) || [])[1];
            out.push({ serie, comp, medida, periodo, desde: a0, hasta: a1, pendiente: Math.round(b * 1000) / 1000,
              ajuste_ini: my + b * (a0 - mx), ajuste_fin: my + b * (a1 - mx), v_ini: ini, v_fin: fin,
              cambio: ini != null && fin != null ? Math.round((fin - ini) * 100) / 100 : null,
              cambio_pct: ini ? Math.round(1000 * (fin / ini - 1)) / 10 : null });
          });
        });
      });
    });
    return out;
  }
});

dash.calc('cuadrantes', {
  title: 'Ramas por cuadrante de saldo y dependencia',
  description: 'Para el año elegido: cuántas ramas tienen superávit o déficit, y dependencia de insumos importados mayor o menor que la manufactura global en su conjunto.',
  inputs: ['dependencia', 'referencias'],
  fn: (dependencia, referencias) => {
    const prm = dash.params(); const anio = Number(prm.anio_dep || 2024); const nuc = prm.dep_nuc || 'Ambos';
    const ref = referencias.find((r) => r.referencia === 'Manufactura global' && r.indicador === 'pct_ci_imp' && Number(r.anio) === anio);
    const refv = ref ? Number(ref.valor) : 50;
    const rs = dependencia.filter((d) => d.anio === anio && (nuc === 'Ambos' || d.nucleo === nuc));
    const q = (d) => (d.saldo_n >= 0 ? 'sup' : 'def') + (d.pct_ci_imp >= refv ? '_alta' : '_baja');
    return ['sup_alta', 'sup_baja', 'def_alta', 'def_baja'].map((c) => {
      const g = rs.filter((d) => q(d) === c);
      return { cuadrante: c, anio, ref: Math.round(refv * 10) / 10, n: g.length, total: rs.length, ramas: g.map((d) => d.rama).join(', ') };
    });
  }
});

const VZ_FMT = {
  signed1: (v) => VZ.signed(v, 1), num1: (v) => VZ.num(v, 1), num0: (v) => VZ.num(v, 0),
  r2: (v) => VZ.num(v, 2), int: (v) => String(Math.round(v)), num2: (v) => VZ.num(v, 2), signed2: (v) => VZ.signed(v, 2), entero: (v) => VZ.num(v, 0), pct1: (v) => VZ.signed(v, 1) + ' %'
};
dash.draw('num', (el) => {
  const src = el.getAttribute('data-source'); const d = dash.data(src);
  if (d.status !== 'ok' || !d.data) { if (d.status !== 'loading') { el.classList.remove('dash-skeleton'); el.textContent = '—'; } return; }
  el.classList.remove('dash-skeleton');
  const row = VZ.find(d.data, VZ.where(el.getAttribute('data-where')));
  const f = el.getAttribute('data-fmt');
  if (f === 'texto') { el.textContent = row && row[el.getAttribute('data-field')] ? String(row[el.getAttribute('data-field')]) : '—'; return; }
  const v = row ? Number(row[el.getAttribute('data-field')]) : null;
  el.textContent = row ? (VZ_FMT[f] || VZ_FMT.num1)(v) : '—';
});
dash.draw('sw', (el) => {
  const i = el.getAttribute('data-i');
  el.style.background = i === 'm' ? 'var(--cds-chart-muted)' : i === 'fg' ? 'var(--color-fg)' : dash.colors[Number(i)];
});

window.vzLine = function (el, series, opt) {
  VZ.clear(el);
  const W = Math.max(260, el.clientWidth), H = opt.h || 300;
  const all = series.flatMap((s) => s.pts);
  if (!all.length) { VZ.msg(el, opt.empty || 'Sin datos para esta selección.'); return; }
  const ext = opt.ydom || d3.extent(all, (d) => d.y);
  let lo = Math.min(0, ext[0]), hi = Math.max(0, ext[1]);
  if (opt.zeroFree && !opt.ydom) { lo = ext[0]; hi = ext[1]; const pad = (hi - lo) * 0.08 || Math.abs(hi) * 0.1 || 1; lo -= pad; hi += pad; }
  const y = d3.scaleLinear().domain([lo, hi]).nice(6);
  const fmtT = (v) => VZ.num(v, Math.abs(y.domain()[1] - y.domain()[0]) < 10 ? 1 : 0);
  const svg = d3.select(el).append('svg').attr('role', 'img').attr('aria-label', opt.label).attr('height', H);
  const probe = svg.append('g');
  probe.selectAll('text').data(y.ticks(6).map(fmtT)).join('text').text((d) => d);
  let wl = 0; probe.selectAll('text').each(function () { wl = Math.max(wl, this.getComputedTextLength()); });
  probe.remove();
  const m = { t: 14, r: opt.r || 18, b: 26, l: Math.ceil(wl) + 12 };
  svg.attr('viewBox', `0 0 ${W} ${H}`);
  const x = d3.scaleLinear().domain(opt.xdom).range([m.l, W - m.r]);
  y.range([H - m.b, m.t]);
  const ticks = W < 700 ? [2003, 2008, 2013, 2018, 2023].filter((v) => v <= opt.xdom[1]) : d3.range(opt.xdom[0], opt.xdom[1] + 1).filter((v) => (v - opt.xdom[0]) % 2 === 0 || v === 2018);
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickValues(ticks).tickFormat(d3.format('d')).tickSizeOuter(0));
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(6).tickFormat(fmtT).tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove());
  if (y.domain()[0] < 0 && y.domain()[1] > 0) svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-reference)');
  svg.append('line').attr('x1', x(2018)).attr('x2', x(2018)).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-reference)').attr('stroke-dasharray', '4 3');
  series.forEach((s) => {
    const pts = s.pts.slice().sort((a, b) => a.x - b.x);
    svg.append('path').datum(pts).attr('fill', 'none').style('stroke', s.color).attr('stroke-width', s.ancho || 2).attr('stroke-dasharray', s.dash ? '5 4' : null).attr('d', d3.line().x((d) => x(d.x)).y((d) => y(d.y)));
    svg.append('g').selectAll('circle').data(pts).join('circle').attr('cx', (d) => x(d.x)).attr('cy', (d) => y(d.y))
      .attr('r', s.dots || pts.length < 8 ? 4 : 2.5).style('fill', s.color).style('stroke', 'var(--color-panel)').attr('stroke-width', 1.5);
  });
  (opt.segs || []).forEach((g) => {
    svg.append('line').attr('x1', x(g.x1)).attr('y1', y(g.y1)).attr('x2', x(g.x2)).attr('y2', y(g.y2)).style('stroke', g.color).attr('stroke-width', 1.6).attr('stroke-dasharray', '2 3');
    if (g.label) svg.append('text').attr('x', x(g.x2) + 5).attr('y', y(g.y2)).attr('dy', '0.35em').style('fill', 'var(--color-fg)').style('font-size', '11px').text(g.label);
  });
  const tip = VZ.tip(el);
  const years = [...new Set(all.map((d) => d.x))].sort((a, b) => a - b);
  const guide = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-axis)').attr('opacity', 0);
  svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).attr('fill', 'transparent')
    .on('mousemove', (ev) => {
      const [px] = d3.pointer(ev);
      const yr = years.reduce((a, b) => (Math.abs(x(b) - px) < Math.abs(x(a) - px) ? b : a));
      guide.attr('x1', x(yr)).attr('x2', x(yr)).attr('opacity', 1);
      const lines = [[(opt.titulo ? opt.titulo + ' · ' : '') + yr, null]];
      series.forEach((s) => { const p = s.pts.find((d) => d.x === yr); if (p) lines.push([s.name, opt.fmt(p.y)]); });
      tip.show(ev, lines);
    })
    .on('mouseleave', () => { guide.attr('opacity', 0); tip.hide(); });
};

dash.onData(() => {
  const p = VZ.p();
  const sync = (id, v) => document.querySelectorAll('#' + id).forEach((s) => { if (document.activeElement !== s) s.value = String(v); });
  sync('sel-nucleo', p.nucleo); sync('sel-anio', p.anio); sync('sel-anio-dep', p.anio_dep); sync('sel-nuc-soc', p.nuc_soc); sync('sel-anio-soc', p.anio_soc); sync('sel-soc-modo', p.soc_modo);
  document.querySelectorAll('#lbl-rama-soc').forEach((l) => { l.hidden = p.soc_modo !== 'rama'; });
  document.querySelectorAll('#leg-va').forEach((l) => { l.hidden = p.soc_modo === 'rama'; });
  document.querySelectorAll('select[data-param]').forEach((s) => { if (document.activeElement !== s) s.value = String(p[s.getAttribute('data-param')]); });
  document.querySelectorAll('button[data-param]').forEach((b) => { b.setAttribute('aria-selected', String(String(p[b.getAttribute('data-param')]) === b.getAttribute('data-value'))); });
  document.querySelectorAll('[data-vista-of]').forEach((v) => { v.hidden = String(p[v.getAttribute('data-vista-of')]) !== v.getAttribute('data-vista'); });
  document.querySelectorAll('[data-show-if]').forEach((v) => { const [k, val] = v.getAttribute('data-show-if').split('='); v.hidden = String(p[k]) !== val; });
});
document.querySelectorAll('select[data-param]').forEach((s) => s.addEventListener('change', () => {
  const k = s.getAttribute('data-param'); dash.setParams({ [k]: typeof VZ.DEF[k] === 'number' ? Number(s.value) : s.value });
}));
document.querySelectorAll('button[data-param]').forEach((b) => b.addEventListener('click', () => dash.setParams({ [b.getAttribute('data-param')]: b.getAttribute('data-value') })));
document.querySelectorAll('#sel-nucleo').forEach((s) => s.addEventListener('change', () => {
  const rs = dash.data('ramas').data.filter((r) => r.nucleo === s.value && !r.solo_perimetro_icio);
  const pref = s.value === 'SEIT' ? '3344' : '3363';
  dash.setParams({ nucleo: s.value, rama: rs.some((r) => String(r.rama) === pref) ? pref : (rs[0] ? String(rs[0].rama) : pref) });
}));
[['sel-anio', 'anio'], ['sel-anio-dep', 'anio_dep'], ['sel-anio-soc', 'anio_soc']].forEach(([id, k]) =>
  document.querySelectorAll('#' + id).forEach((s) => s.addEventListener('change', () => dash.setParams({ [k]: Number(s.value) }))));
document.querySelectorAll('#sel-nuc-soc').forEach((s) => s.addEventListener('change', () => dash.setParams({ nuc_soc: s.value, rama_soc: s.value === 'SEIT' ? '3344' : '3361' })));
document.querySelectorAll('#sel-soc-modo').forEach((s) => s.addEventListener('change', () => dash.setParams({ soc_modo: s.value })));
