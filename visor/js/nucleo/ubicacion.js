/**
 * ubicacion.js
 * AppUbicacion: la ubicación geográfica es el PRIMER filtro de las escalas Nacional, Estatal y
 * Metropolitana (v0.4.0). Elegirla centra el mapa en ella y enciende sus datos duros (las esferas
 * de la esquina inferior derecha, plegadas); después el usuario elige el Tipo de Análisis.
 *
 * Las cajas envolventes salen de datos/tablas/referencia/ubicaciones.json (tools/etl/generar_ubicaciones.py,
 * derivadas de los polígonos del repositorio): centrar el mapa no descarga los 17 MB de las entidades.
 */
window.AppUbicacion = (function () {
    var RUTA_TABLA = 'datos/tablas/referencia/ubicaciones.json';
    var RUTA_ENTIDADES = 'datos/geo/limites/nacional/Region_nacional_2026.geojson';
    var ALIAS = { 'MEXICO': 'ESTADO DE MEXICO', 'CDMX': 'CIUDAD DE MEXICO', 'DISTRITO FEDERAL': 'CIUDAD DE MEXICO' };
    var VALOR_PAIS = '__PAIS__';

    var tabla = null;
    var promesa = null;
    var elegida = null;            // { tipo: 'pais' | 'entidad' | 'zm', nombre, escala }
    var tokenResalte = 0;

    // Misma regla que claveEntidad() (escala_global.js): mayúsculas, sin acentos, sin «de Zaragoza», etc.
    function clave(nombre) {
        var c = String(nombre === null || nombre === undefined ? '' : nombre).toUpperCase().normalize('NFD')
            .replace(/[̀-ͯ]/g, '').trim()
            .replace(/ DE (ZARAGOZA|OCAMPO|IGNACIO DE LA LLAVE|ARTEAGA)$/, '');
        return ALIAS[c] || c;
    }

    function cargar() {
        if (!promesa) {
            promesa = AppData.load(RUTA_TABLA).then(function (t) {
                tabla = t;
                tabla._porClave = {};
                t.entidades.forEach(function (e) { tabla._porClave[clave(e.nombre)] = e; });
                tabla._zonas = {};
                t.zonas_metropolitanas.forEach(function (z) { tabla._zonas[z.nombre] = z; });
                return t;
            });
        }
        return promesa;
    }

    function entidad(nombre) { return tabla ? (tabla._porClave[clave(nombre)] || null) : null; }
    function zona(nombre) { return tabla ? (tabla._zonas[nombre] || null) : null; }

    function cajaPais() {
        if (!tabla) return null;
        var c = tabla.entidades.reduce(function (a, e) {
            return [Math.min(a[0], e.bbox[0]), Math.min(a[1], e.bbox[1]), Math.max(a[2], e.bbox[2]), Math.max(a[3], e.bbox[3])];
        }, [Infinity, Infinity, -Infinity, -Infinity]);
        return c;
    }

    // Ancho que el panel lateral ocupa sobre el mapa: el encuadre se hace en el área que queda libre.
    function anchoPanel() {
        var panel = document.getElementById('left-sidebar-container');
        if (!panel || panel.classList.contains('hidden-panel') || panel.style.display === 'none') return 0;
        return Math.round(panel.getBoundingClientRect().width);
    }

    function centrarCaja(caja, maxZoom) {
        if (!window.map || !caja) return;
        try {
            map.invalidateSize();
            var izq = Math.min(anchoPanel(), Math.round(map.getSize().x * 0.6)) + 20;
            map.flyToBounds([[caja[1], caja[0]], [caja[3], caja[2]]], {
                paddingTopLeft: [izq, 30], paddingBottomRight: [30, 30], maxZoom: maxZoom || 10, duration: 1.2
            });
        } catch (e) {
            console.warn('No se pudo centrar el mapa en la ubicación:', e);
        }
    }

    function quitarResalte() {
        tokenResalte++;
        if (window._ubicacionResalteLayer && window.map) { map.removeLayer(window._ubicacionResalteLayer); }
        window._ubicacionResalteLayer = null;
    }

    // Borde destacado de la entidad elegida, en un panel propio por encima de la capa de análisis.
    function resaltarEntidad(nombre) {
        quitarResalte();
        if (!nombre || !window.map) return Promise.resolve(null);
        var miToken = tokenResalte;
        return AppData.load(RUTA_ENTIDADES).then(function (geo) {
            if (miToken !== tokenResalte || !geo || !geo.features) return null;
            var c = clave(nombre);
            var f = geo.features.filter(function (x) { return clave(x.properties && x.properties.NOMGEO) === c; })[0];
            if (!f) return null;
            if (!map.getPane('ubicacionResalte')) {
                var p = map.createPane('ubicacionResalte');
                p.style.zIndex = 450;
                p.style.pointerEvents = 'none';
            }
            window._ubicacionResalteLayer = L.geoJSON(f, {
                pane: 'ubicacionResalte', interactive: false,
                style: { color: '#00e5ff', weight: 3, opacity: 1, fill: false }
            }).addTo(map);
            return window._ubicacionResalteLayer;
        }).catch(function (e) { console.warn('No se pudo resaltar la entidad:', e); return null; });
    }

    function datosDuros(tipo, nombre) {
        if (tipo === 'pais') {
            if (typeof window.mostrarModulosConPoblacionNacional === 'function') window.mostrarModulosConPoblacionNacional('México');
        } else if (tipo === 'entidad') {
            if (typeof window.actualizarModulosDatosDuros === 'function') window.actualizarModulosDatosDuros([], 'Estatal', nombre);
        } else if (tipo === 'zm') {
            if (typeof window.actualizarModulosDatosDuros === 'function') window.actualizarModulosDatosDuros([], 'Metropolitana', nombre);
        }
    }

    /**
     * Elige la ubicación: la guarda, centra el mapa y enciende los datos duros.
     * tipo: 'pais' | 'entidad' | 'zm'. Devuelve una promesa con la entrada de la tabla (o null).
     */
    function elegir(tipo, nombre, escala) {
        return cargar().then(function () {
            var entrada = null;
            if (tipo === 'pais') {
                centrarCaja(cajaPais(), 6);
            } else if (tipo === 'entidad') {
                entrada = entidad(nombre);
                if (entrada) centrarCaja(entrada.bbox, 10);
            } else if (tipo === 'zm') {
                entrada = zona(nombre);
                if (entrada) centrarCaja(entrada.bbox, 11);
            }
            elegida = { tipo: tipo, nombre: tipo === 'pais' ? 'México' : nombre, escala: escala || null, cve: entrada && entrada.cve ? entrada.cve : null };
            datosDuros(tipo, nombre);
            document.dispatchEvent(new CustomEvent('ubicacion:elegida', { detail: elegida }));
            return entrada;
        });
    }

    function limpiar() {
        elegida = null;
        quitarResalte();
    }

    return {
        VALOR_PAIS: VALOR_PAIS, clave: clave, cargar: cargar, entidad: entidad, zona: zona,
        elegir: elegir, resaltarEntidad: resaltarEntidad, quitarResalte: quitarResalte, limpiar: limpiar,
        actual: function () { return elegida; },
        entidades: function () { return tabla ? tabla.entidades.slice() : []; }
    };
})();
