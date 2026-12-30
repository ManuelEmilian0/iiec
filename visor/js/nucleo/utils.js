/**
 * utils.js
 * Utilidades compartidas y componentes base para el geovisualizador.
 * (Controles Leaflet, Paletas de colores, Funciones de descarga)
 */

/**
 * AppUtils: lo que ve el usuario nunca lleva marcadores de ausencia («N/D», «N/A», «Sin dato», «undefined», «NaN»).
 * Un campo sin valor no se escribe: se arma la lista de pares [etiqueta, valor] y conDato() descarta los vacios.
 */
window.AppUtils = (function () {
    var SIN_DATO = /^(n\/?[da]|nd|na|s\/?d|sin dato|no disponible|null|undefined|nan|-+|—)$/i;

    function hayDato(v) {
        if (typeof v === 'number') return isFinite(v);
        var texto = v === null || v === undefined ? '' : String(v).trim();
        return texto !== '' && !SIN_DATO.test(texto);
    }

    function conDato(pares) {
        return pares.filter(function (par) { return hayDato(par[1]); });
    }

    // Conteo de personas: numero >= 0. Los negativos (-6, -7, -8 en los AGEB) son claves de valor ausente, no cantidades.
    function cantidad(v) {
        var n = v === null || v === undefined || v === '' ? NaN : Number(v);
        return isFinite(n) && n >= 0 ? n : null;
    }

    // Numero con separador de miles; null si no es numerico. El cero es un dato valido.
    function numero(v, opts) {
        if (v === null || v === undefined || v === '' || !isFinite(Number(v))) return null;
        return Number(v).toLocaleString('es-MX', opts);
    }

    function escapar(v) {
        return String(v === null || v === undefined ? '' : v).replace(/[&<>"']/g, function (c) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
        });
    }

    return { hayDato: hayDato, conDato: conDato, cantidad: cantidad, numero: numero, escapar: escapar };
})();

/**
 * AppData.load(ruta)
 * Único punto de fetch del proyecto para archivos estáticos (GeoJSON/CSV/JSON).
 * Cachea la PROMESA (no solo el resultado) por ruta, así que si dos módulos de
 * escala piden el mismo archivo casi al mismo tiempo (ej. datos/geo/empresas/armadoras.geojson
 * desde Global, Estatal y Metropolitana), solo se dispara una petición de red real.
 * El día que esto se sirva desde un backend, solo cambia la ruta que se le pasa aquí.
 */
window.AppData = window.AppData || {};
window.AppData._cache = {};
window.AppData.load = function(ruta, opts) {
    opts = opts || {};
    if (window.AppData._cache[ruta]) return window.AppData._cache[ruta];

    var esTexto = opts.text || /\.csv$/i.test(ruta);
    var promesa = fetch(ruta).then(function(res) {
        if (!res.ok) throw new Error('No se pudo cargar ' + ruta + ' (HTTP ' + res.status + ')');
        return esTexto ? res.text() : res.json();
    }).catch(function(err) {
        delete window.AppData._cache[ruta]; // permitir reintentar si falló
        throw err;
    });

    window.AppData._cache[ruta] = promesa;
    return promesa;
};

window.cargarLimiteMunicipalGeoJSON = function() {
    if (window.municipiosPolygonsGeoJSON) {
        return Promise.resolve(window.municipiosPolygonsGeoJSON);
    }
    return Promise.all([
        AppData.load('datos/geo/limites/municipal/Limite_municipal_opt.geojson'),
        AppData.load('datos/geo/limites/municipal/Limite_municipal_CDMX.geojson').catch(e => ({ type: "FeatureCollection", features: [] }))
    ]).then(([geoOpt, geoCdmx]) => {
        geoOpt.features = geoOpt.features.concat(geoCdmx.features);
        window.municipiosPolygonsGeoJSON = geoOpt;
        return geoOpt;
    }).catch(e => {
        console.error("Error al cargar limites municipales:", e);
        return null;
    });
};
