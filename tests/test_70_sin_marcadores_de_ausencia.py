"""
Lo que ve el usuario no lleva marcadores de ausencia («N/D», «N/A», «undefined», «NaN», «null») ni cantidades sin sentido.
Cubre el texto visible, los tooltips y los popups de cada capa de Leaflet.
"""
import json
import re

import pytest
from conftest import RAIZ, abrir_escala_municipal, iniciar_visor

pytestmark = pytest.mark.e2e
MARCADORES = re.compile(r"\bN/D\b|\bN/A\b|\bNaN\b|\bundefined\b|\bnull\b|\[object Object\]", re.I)

COSECHA = """nombreMapa => {
  const mapaActivo = eval(nombreMapa);
  const contenido = c => { const v = typeof c === 'function' ? c() : c; return v == null ? '' : (v.outerHTML || String(v)); };
  const capas = [];
  mapaActivo.eachLayer(l => {
    if (l.getTooltip && l.getTooltip()) capas.push(contenido(l.getTooltip().getContent()));
    if (l.getPopup && l.getPopup()) capas.push(contenido(l.getPopup().getContent()));
  });
  return { texto: document.body.innerText, capas: capas.map(h => h.replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ')) };
}"""


def sin_marcadores(page, donde, mapa="map"):
    r = page.evaluate(COSECHA, mapa)
    for origen, texto in [("texto visible", r["texto"]), *[("tooltip/popup", c) for c in r["capas"]]]:
        m = MARCADORES.search(texto)
        assert m is None, f"{donde}: {origen} contiene {m.group(0)!r}: ...{texto[max(0, m.start() - 60):m.end() + 40]}..."
    return r["capas"]


def test_ayudantes_de_datos(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    page.goto(base_url + "/index.html")
    r = page.evaluate("""() => ({
      ausentes: [null, undefined, NaN, '', '  ', 'N/D', 'n/a', 'ND', 'NA', 'Sin dato', 'No disponible', '-', '—', 'null', 'undefined'].map(v => AppUtils.hayDato(v)),
      presentes: [0, '0', 1.5, 'Coahuila', 'Planta'].map(v => AppUtils.hayDato(v)),
      conDato: AppUtils.conDato([['a', 0], ['b', 'N/D'], ['c', null], ['d', 'x']]).map(p => p[0]),
      cantidad: [-6, -8, null, '', 'x', 0, '12', 7].map(v => AppUtils.cantidad(v)),
      numero: [0, null, 'x', 1234567, 0.5].map(v => AppUtils.numero(v)),
      escapar: AppUtils.escapar('<a href="x">&\\'</a>')
    })""")
    assert not any(r["ausentes"]) and all(r["presentes"])
    assert r["conDato"] == ["a", "d"]
    assert r["cantidad"] == [None, None, None, None, None, 0, 12, 7]
    assert r["numero"] == ["0", None, None, "1,234,567", "0.5"]
    assert r["escapar"] == "&lt;a href=&quot;x&quot;&gt;&amp;&#39;&lt;/a&gt;"


def test_las_tarjetas_sin_fuente_no_se_muestran(nueva_pagina, base_url):
    """PIB, suelo y exportación no tienen fuente validada (BUG-05): su tarjeta no existe en pantalla; la de población sí."""
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Coahuila")
    page.click("#modulos-toggle")                                # v0.4.0: las esferas arrancan plegadas
    estado = page.evaluate("""() => Object.fromEntries(['social', 'eco', 'amb', 'exp'].map(k => {
        const el = document.getElementById('val-mod-' + k);
        return [k, { texto: el.innerText, visible: getComputedStyle(el.closest('.modulo-card')).display !== 'none' }];
    }))""")
    assert estado["social"]["visible"] and estado["social"]["texto"], estado
    for k in ("eco", "amb", "exp"):
        assert not estado[k]["visible"] and estado[k]["texto"] == "", estado


def test_hay_poblacion_para_las_32_entidades_y_las_zonas_metropolitanas(nueva_pagina, base_url):
    nombres = [f["properties"]["NOMGEO"] for f in json.loads((RAIZ / "datos" / "geo" / "limites" / "nacional" / "Region_nacional_2026.geojson").read_text(encoding="utf-8"))["features"]]
    nombres += ["ESTADO DE MÉXICO", "MÉXICO   ", "VERACRUZ ", "QUERÉTARO", "COAHUILA", "MICHOACÁN", "CIUDAD DE MÉXICO", "ZM Valle de México", "ZM Tijuana", "ZM Monterrey"]
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    page.wait_for_function("Object.keys(POBLACION_ESTATAL).length > 0")
    sin_cifra = page.evaluate("""nombres => nombres.filter(n => {
        alternarModulos(true);                                  // v0.4.0: plegadas por default
        actualizarModulosDatosDuros([], 'Estatal', n);
        const el = document.getElementById('val-mod-social');
        return !/^\\d[\\d.,]*[kM]?$/.test(el.innerText) || getComputedStyle(el.closest('.modulo-card')).display === 'none';
    })""", nombres)
    assert sin_cifra == []


def test_popup_de_agebs_omite_lo_que_no_tiene_dato(nueva_pagina, base_url):
    """El AGEB de la maqueta trae DISC1 = -6 (clave de valor ausente), EDU46 vacio y ECO4 = 0 (dato valido)."""
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Aguascalientes")
    popups = [c for c in sin_marcadores(page, "municipal Aguascalientes") if "Análisis AGEB" in c]
    assert len(popups) == 1, popups
    assert "Población Total: 1,000" in popups[0] and "Población Ocupada: 0" in popups[0]
    assert "Discapacidad" not in popups[0] and "Especializada" not in popups[0]
    assert errores == [], errores


def test_popup_de_poligono_sin_nombre_ni_vinculos_omite_las_filas_vacias(nueva_pagina, base_url):
    """El poligono 10 (GM San Luis Potosi) no trae centro, tipo, municipio ni unidades vinculadas."""
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "San Luis Potosí")
    popups = [c for c in sin_marcadores(page, "municipal San Luis Potosí") if "Superficie del polígono" in c]
    assert popups, "no se dibujaron poligonos de San Luis Potosi"
    vacio = [c for c in popups if "Tipo de asentamiento" not in c]
    assert vacio and all("Municipio" not in c and "Unidades vinculadas" not in c for c in vacio)


@pytest.mark.parametrize("escala", ["mundial", "nacional", "estatal", "metropolitana", "municipio"])
def test_ninguna_escala_deja_marcadores_en_pantalla(nueva_pagina, base_url, escala):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    if page.evaluate("document.getElementById('left-sidebar-container').classList.contains('hidden-panel')"):
        page.click("#sidebar-toggle-tab")
        page.wait_for_timeout(600)
    page.click(f"#btn-{escala}")
    page.wait_for_timeout(2000)
    sin_marcadores(page, escala)
    assert errores == [], errores


def test_escala_de_vulnerabilidad_es_una_sola_tabla(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Aguascalientes")
    r = page.evaluate("""() => {
      const g = { vulnSum: 0, vulnValidos: 0 };
      ['Muy Alto', ' alto ', 'MEDIO', 'Sin dato', null, undefined, '', 0].forEach(v => acumularVulnerabilidad(g, v));
      const vacio = { vulnSum: 0, vulnValidos: 0 };
      return {
        etiquetas: ['MUY BAJO', 'bajo', ' Medio', 'ALTO', 'muy alto', 'Sin dato', null, undefined, '', 0, 'toString'].map(etiquetaVulnerabilidad),
        colores: ['MUY ALTO', 'Alto', 'Medio', 'Bajo', 'Muy bajo', 'Sin dato', null, '', 0].map(getColorVulnerabilidad),
        promedio: vulnerabilidadPromedio(g), vacio: vulnerabilidadPromedio(vacio),
        clausula: clausulaVulnerabilidad(g), clausulaVacia: clausulaVulnerabilidad(vacio)
      };
    }""")
    assert r["etiquetas"] == ["Muy Bajo", "Bajo", "Medio", "Alto", "Muy Alto"] + ["Sin dato"] * 6
    assert r["colores"] == ["#a50f15", "#de2d26", "#fb6a4a", "#fcae91", "#fee5d9", "#444444", "#333333", "#333333", "#333333"]
    assert r["promedio"] == 4 and r["vacio"] is None
    assert r["clausula"] == ", presentando un nivel de vulnerabilidad promedio de <b>4.0</b>" and r["clausulaVacia"] == ""


@pytest.mark.parametrize("atributo, con_promedio", [("G_INDICE", True), ("CAMPO_QUE_NINGUN_AGEB_TRAE", False)])
def test_sintesis_de_delegaciones_no_inventa_el_promedio(nueva_pagina, base_url, atributo, con_promedio):
    """Tijuana: sin AGEB clasificados la frase omite la vulnerabilidad y la barra queda vacia, no en 0 ni en «N/A»."""
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Aguascalientes")
    r = page.evaluate("""atributo => {
      const cuadro = { type: 'Feature', properties: { Nombre: 'Delegación Prueba' },
        geometry: { type: 'Polygon', coordinates: [[[-120, 14], [-85, 14], [-85, 33], [-120, 33], [-120, 14]]] } };
      window.limiteDelegacionalLayer = L.geoJSON(cuadro);
      actualizarGraficasMunicipal('Baja California', atributo);
      const serie = window.delResumenChartInstance.data.datasets.find(d => d.label === 'Vuln. Promedio').data;
      return { frase: document.getElementById('sintesis-del-res').innerText, serie, agebs: agebRawData.features.length };
    }""", atributo)
    assert f"{r['agebs']} AGEBs" in r["frase"] and r["frase"].endswith(".")
    assert MARCADORES.search(r["frase"]) is None, r["frase"]
    assert ("vulnerabilidad promedio de 4.0" in r["frase"]) is con_promedio, r["frase"]
    assert r["serie"] == ([4] if con_promedio else [None])
    assert errores == [], errores


def test_popup_de_unidad_economica_escribe_solo_los_datos_que_tiene(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    page.goto(base_url + "/index.html")
    r = page.evaluate("""() => ({
      completo: htmlUnidadEconomica({ 'Nombre de empresa': 'ACME', Conjunto: 'Autopartes', Estrato: '251 y más personas' }),
      sinEstrato: ['', null, undefined, 'N/D', '   '].map(e => htmlUnidadEconomica({ Nombre: 'ACME', Estrato: e })),
      sinNada: htmlUnidadEconomica({})
    })""")
    assert r["completo"] == "<b>ACME</b><br><small>Autopartes</small><br><small>Estrato: Grande (251 y más personas ocupadas)</small>"
    assert set(r["sinEstrato"]) == {"<b>ACME</b><br><small>Otros</small>"}
    assert r["sinNada"] == "<b>Empresa</b><br><small>Otros</small>"


def test_popup_del_top5_nacional_omite_ubicacion_y_estrato_vacios(nueva_pagina, base_url):
    page, _ = nueva_pagina()
    page.goto(base_url + "/index.html")
    r = page.evaluate("""() => {
      const limpio = h => h.replace(/<[^>]+>/g, '|').replace(/\\|+/g, '|');
      return {
        completo: limpio(htmlTop5Nacional({ Municipio: 'Saltillo', Entidad: 'Coahuila', Estrato: '0 a 5 personas' }, 'ACME', '')),
        sinEntidad: limpio(htmlTop5Nacional({ Municipio: 'Saltillo', Entidad: '' }, 'ACME', '')),
        vacio: limpio(htmlTop5Nacional({ Municipio: 'N/D', Estrato: null }, 'ACME', '<button>ficha</button>'))
      };
    }""")
    assert r["completo"] == "|ACME|Top 5 Nacional|Saltillo, Coahuila|Estrato: 0 a 5 personas|"
    assert r["sinEntidad"] == "|ACME|Top 5 Nacional|Saltillo|"
    assert r["vacio"] == "|ACME|Top 5 Nacional|ficha|"


def test_delegacion_sin_nombre_no_genera_fila_en_la_grafica(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    abrir_escala_municipal(page, "Aguascalientes")
    etiquetas = page.evaluate("""() => {
      const cuadro = nombre => ({ type: 'Feature', properties: nombre ? { Nombre: nombre } : {},
        geometry: { type: 'Polygon', coordinates: [[[-120, 14], [-85, 14], [-85, 33], [-120, 33], [-120, 14]]] } });
      window.limiteDelegacionalLayer = L.geoJSON([cuadro('Delegación Prueba'), cuadro(null), cuadro('N/D')]);
      actualizarGraficasMunicipal('Baja California', 'G_INDICE');
      return window.delResumenChartInstance.data.labels;
    }""")
    assert etiquetas == ["Delegación Prueba"], etiquetas
    assert errores == [], errores


SONDA_RED = """() => {
  const st = RedProveeduria.estado;
  const limpio = h => String(h).replace(/<[^>]+>/g, ' ').replace(/\\s+/g, ' ').trim();
  const popups = capa => { const t = []; capa.eachLayer(l => t.push(limpio(l.getPopup().getContent()))); return t; };
  const redibujar = () => document.getElementById('rp-conf').dispatchEvent(new Event('change'));
  const popupDe = (capa, clave) => popups(capa).find(t => t.includes(clave));

  const reales = { enlaces: popups(st.capaEnlaces), nodos: popups(st.capaNodos), resumen: limpio(document.getElementById('rp-info').innerHTML) };

  const e = st.enlaces.features[0].properties;
  const idProveedor = e.id_proveedor;
  Object.assign(e, { proveedor: 'PRUEBA ENLACE', coord_corregida: true, distancia_km: null, distancia_km_corregida: null,
                     participacion_comprador: null, entidad_p: null, confianza_enlace: '', tier_proveedor: null });
  const n = st.nodos.features.find(x => x.properties.id_unidad === idProveedor).properties;
  Object.assign(n, { nombre: 'PRUEBA NODO', n_clientes: null, pagerank_proveeduria: null, nivel_inst: '', codigo_scian: 'N/D' });
  redibujar();
  const vaciados = { enlace: popupDe(st.capaEnlaces, 'PRUEBA ENLACE'), nodo: popupDe(st.capaNodos, 'PRUEBA NODO') };

  ['rp-T1-T0', 'rp-T2-T1', 'rp-T3-T2'].forEach(id => { document.getElementById(id).checked = false; });
  redibujar();
  return { reales, vaciados, sinEnlaces: limpio(document.getElementById('rp-info').innerHTML) };
}"""


def test_red_de_proveeduria_omite_lo_que_no_tiene_dato(nueva_pagina, base_url):
    page, errores = nueva_pagina()
    iniciar_visor(page, base_url)
    page.evaluate("sessionStorage.setItem('geodash_role', 'client'); showSection('institucional')")   # la sección exige sesión; el rol se fija sin credenciales
    page.wait_for_function("window.RedProveeduria && RedProveeduria.estado.mapa", timeout=15000)
    page.evaluate("RedProveeduria.activar(true)")
    page.wait_for_function("RedProveeduria.estado.capaEnlaces && RedProveeduria.estado.capaNodos", timeout=30000)
    r = page.evaluate(SONDA_RED)

    textos = [*r["reales"]["enlaces"], *r["reales"]["nodos"], r["reales"]["resumen"], *r["vaciados"].values(), r["sinEnlaces"]]
    assert len(r["reales"]["enlaces"]) > 1000 and len(r["reales"]["nodos"]) > 100
    marcados = [t for t in textos if MARCADORES.search(t) or "—" in t or "NaN" in t]
    assert marcados == [], marcados[:2]

    enlace, nodo = r["vaciados"]["enlace"], r["vaciados"]["nodo"]
    assert "Flujo estimado:" in enlace and "Trayecto:" in enlace
    assert not any(f in enlace for f in ("Distancia", "Participación", "Enlace:")) and "PRUEBA ENLACE (T" not in enlace
    assert "Proveedores:" in nodo and "Ubicación:" in nodo
    assert not any(f in nodo for f in ("Clientes", "PageRank", "Respaldo", "SCIAN"))
    assert "0 enlaces" in r["sinEnlaces"] and "confiabilidad alta" not in r["sinEnlaces"]
    assert errores == [], errores


def test_visor_institucional_sin_marcadores(nueva_pagina, base_url):
    """Marca las dos capas sin esperar la primera respuesta: el tipo de dibujo sale de los datos cargados, no de los checkboxes."""
    page, errores = nueva_pagina()
    entidades = (RAIZ / "datos" / "geo" / "limites" / "nacional" / "Region_nacional_2026.geojson").read_text(encoding="utf-8")
    page.route("**/mexicoHigh.json", lambda ruta: ruta.fulfill(status=200, content_type="application/json", body=entidades))   # el sandbox no llega a GitHub
    iniciar_visor(page, base_url)
    page.evaluate("sessionStorage.setItem('geodash_role', 'client'); showSection('institucional')")
    page.wait_for_function("window.mapInstitucional && mapInstitucional._container", timeout=15000)
    page.evaluate("""() => ['inst-chk-indice', 'inst-chk-titulados'].forEach(id => {
        const c = document.getElementById(id); c.checked = true; c.dispatchEvent(new Event('change'));
    })""")
    page.wait_for_timeout(4000)
    sin_marcadores(page, "visor institucional", mapa="mapInstitucional")
    texto = page.evaluate("""() => {
        const seccion = document.getElementById('institucional').cloneNode(true);
        seccion.querySelectorAll('.leaflet-control-attribution').forEach(e => e.remove());   // creditos del mapa base, no datos
        return seccion.textContent;
    }""")
    assert "—" not in texto
    assert "Bajo en ambos" in texto, "no se dibujo el cruce bivariado"
    assert errores == [], errores
