/**
 * armadoras_poligonos.js
 * Polígonos de plantas armadoras para la escala Municipal.
 *
 * Insumo georreferenciado : datos/geo/empresas/armadoras_poligonos.geojson  (Poligonos_armadoras_1.gpkg, WGS84)
 * Enlace con la base      : datos/tablas/armadoras/armadoras_enlace_poligonos.csv  (id_ue <-> fid_poligono)
 *                           y Nacional_Armadoras_INEGI-IIEc.xlsx (ID_POLIGONO / FID_PDF)
 *
 * API pública (todo es opcional para el resto del visor; si este archivo no carga, nada se rompe):
 *   window.dibujarArmadorasPoligonos(nombreEstado)  dibuja los polígonos de la entidad
 *   window.limpiarArmadorasPoligonos()              quita la capa
 *   window.alternarArmadorasPoligonos(visible)      muestra/oculta (casilla de la simbología)
 *
 * Si visor/js/modulos/infografias_armadoras.js está cargado, el popup de cada polígono agrega los botones para ver y descargar
 * la infografía PDF de sus plantas.
 */
(function () {
    'use strict';

    var RUTA = 'datos/geo/empresas/armadoras_poligonos.geojson';
    var PANE = 'armadorasPoligonosPane';
    var COLOR = '#00e5ff';              // misma paleta que el triángulo de Planta Armadora
    var capa = null;
    var token = 0;                      // invalida cargas obsoletas si el usuario cambia de estado rápido
    var estadoActual = null;
    window._armPolVisible = true;

    function superficie(n) {
        var ha = AppUtils.numero(n, { maximumFractionDigits: 1 });
        return ha === null ? null : ha + ' ha';
    }

    function etiquetaEnlace(p) {
        var e = p.enlace_estado || '';
        if (e.indexOf('PROBABLE_REVISAR') >= 0) return '<span style="color:#fdd835;">Vínculo por confirmar</span>';
        if (e === 'SIN_UE_VINCULADA') return '<span style="color:#fdd835;">Sin unidad económica vinculada</span>';
        return '<span style="color:#66bb6a;">Vínculo verificado</span>';
    }

    function popup(p) {
        var titulo = AppUtils.escapar(p.marca_norm || p.marca || 'Planta armadora');
        var centro = AppUtils.hayDato(p.centro_nombre) ? '<span style="color:#ddd;">' + AppUtils.escapar(p.centro_nombre) + '</span>' : '';
        var imagen = [p.satelite, p.fecha_sat].filter(AppUtils.hayDato).join(' · ');
        var filas = AppUtils.conDato([
            ['Tipo de asentamiento', p.centro_tipo_norm],
            ['Superficie del polígono', superficie(p.area_ha)],
            ['Imagen', imagen],
            ['Municipio', p.municipios],
            ['Unidades vinculadas (id_ue)', p.ids_ue]
        ]).map(function (par) { return '▸ ' + par[0] + ': <b style="color:#eee;">' + AppUtils.escapar(par[1]) + '</b><br>'; }).join('');
        return '<div style="font-family:\'Noto Sans\'; font-size:13px; min-width:210px;">' +
            '<strong style="color:' + COLOR + '; font-size:14px;">' + titulo + '</strong>' + (centro && '<br>' + centro) +
            '<hr style="border:0; border-top:1px solid #555; margin:6px 0;">' +
            '<small style="color:#aaa; line-height:1.55;">' + filas + '▸ ' + etiquetaEnlace(p) + '</small>' +
            (window.InfografiasArmadoras ? InfografiasArmadoras.bloqueDePoligono(p.ids_ue) : '') + '</div>';
    }

    function asegurarPane() {
        if (!map.getPane(PANE)) {
            var pane = map.createPane(PANE);
            pane.style.zIndex = 450;    // sobre los AGEB (overlayPane=400), bajo los marcadores (600)
        }
    }

    function limpiar() {
        token++;
        if (capa) { try { map.removeLayer(capa); } catch (e) { } capa = null; }
    }

    window.limpiarArmadorasPoligonos = limpiar;

    window.alternarArmadorasPoligonos = function (visible) {
        window._armPolVisible = !!visible;
        if (!capa) return;
        if (visible) { capa.addTo(map); } else { map.removeLayer(capa); }
    };

    window.dibujarArmadorasPoligonos = function (nombreEstado) {
        limpiar();
        estadoActual = nombreEstado;
        // Solo entidades con clave de 2 dígitos (CVE_ENT_ESTADOS). Las zonas metropolitanas no entran en esta versión.
        var cve = (typeof CVE_ENT_ESTADOS !== 'undefined') ? CVE_ENT_ESTADOS[nombreEstado] : null;
        if (!cve || typeof AppData === 'undefined' || typeof map === 'undefined') return;
        var mio = ++token;

        var infografias = window.InfografiasArmadoras ? InfografiasArmadoras.cargar() : Promise.resolve(false);
        Promise.all([AppData.load(RUTA), infografias]).then(function (r) {
            var data = r[0];
            if (mio !== token || estadoActual !== nombreEstado) return;     // llegó tarde
            var feats = (data.features || []).filter(function (f) { return f.properties && f.properties.cve_ent === cve; });
            if (feats.length === 0) return;
            asegurarPane();
            capa = L.geoJSON({ type: 'FeatureCollection', features: feats }, {
                pane: PANE,
                style: function () { return { color: COLOR, weight: 2, opacity: 0.95, fillColor: COLOR, fillOpacity: 0.14, className: 'armadora-poligono' }; },
                onEachFeature: function (f, layer) {
                    layer.bindPopup(popup(f.properties), { maxWidth: 320 });
                    layer.bindTooltip(AppUtils.escapar(f.properties.marca_norm || f.properties.marca || 'Planta armadora'), { sticky: true, direction: 'top' });
                    layer.on({
                        mouseover: function (e) { e.target.setStyle({ weight: 3.5, fillOpacity: 0.3 }); },
                        mouseout: function (e) { capa && capa.resetStyle(e.target); }
                    });
                }
            });
            if (window._armPolVisible) capa.addTo(map);
        }).catch(function (e) {
            console.warn('Polígonos de armadoras no disponibles:', e);
        });
    };
})();
