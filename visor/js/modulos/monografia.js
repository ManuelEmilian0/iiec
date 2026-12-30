/**
 * monografia.js
 * Monografía del visor en un PDF de una hoja (tamaño carta), con el formato de las infografías de pdf_3:
 * encabezado azul con los logotipos, tablas de consulta, captura del visor, simbología, localización por entidad
 * federativa, fuentes en APA 7 y pie institucional.
 *
 * v0.4.1: el botón «Monografía» (sobre el minimapa) genera el PDF DIRECTO con lo que ya está elegido en el visor (escala, ubicación,
 * tipo de análisis y filtros): no vuelve a preguntar ni recarga la escala, así que el mapa del PDF es el que se está viendo. Solo si
 * todavía falta la ubicación se abre el cuestionario, ya en la pregunta que falta.
 *
 * El CUESTIONARIO CERRADO recorre los mismos filtros del visor, en el mismo orden:
 *   1. Escala (Nacional, Estatal, Zona metropolitana, Municipal)
 *   2. Ubicación geográfica
 *   3. Tipo de análisis
 *   4. Parámetros que el análisis todavía pide (grupo, subsector, índice...), uno por pregunta
 * Cada respuesta se aplica en el visor de verdad (se fija el valor del <select> y se dispara su evento «change»), de modo que la captura
 * es la del visor «tal cual». Las opciones de cada pregunta se leen del visor en ese momento: si un filtro cambia, el cuestionario lo sigue.
 *
 * Insumos:
 *   datos/geo/limites/nacional/Entidades_simplificadas.geojson   mapa de localización (tools/etl/generar_contorno_nacional.py)
 *   datos/tablas/referencia/fuentes_visor.json                   referencias APA 7 por escala
 *   visor/img/logos/logo_unam.png, logo_iiec.png
 * Librerías (CDN, ver index.html): html2canvas para la captura y jsPDF para el PDF. Si alguna no carga, el cuestionario lo avisa y el
 * resto del visor sigue igual.
 *
 * API: window.AppMonografia = { generarActual, abrir, cerrar, construirPdf, nombreDeArchivo, escalaDelVisor, leerVista }
 */
(function () {
    'use strict';

    var RUTA_ENTIDADES = 'datos/geo/limites/nacional/Entidades_simplificadas.geojson';
    var RUTA_FUENTES = 'datos/tablas/referencia/fuentes_visor.json';
    var RUTA_LOGOS = { unam: 'visor/img/logos/logo_unam.png', iiec: 'visor/img/logos/logo_iiec.png' };
    // index.html pide html2canvas a html2canvas.hertzen.com; si ese sitio no responde se usa la misma versión (1.4.1) de cdnjs.
    var RUTA_HTML2CANVAS_RESPALDO = 'https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js';

    // «capa» es el argumento de loadLayer(); «ubic» y «modo» son los <select> del visor que responden las preguntas 2 y 3.
    var ESCALAS = [
        { id: 'nacional', etiqueta: 'Nacional', capa: 'nacional', ubic: '#nacional-ubicacion-select', modo: '#nacional-modo-select',
            ayuda: 'Todo el país o una entidad federativa.' },
        { id: 'estatal', etiqueta: 'Estatal', capa: 'estatal', ubic: '#estatal-estado-select', modo: '#estatal-modo-select',
            ayuda: 'Una entidad federativa y sus municipios.' },
        { id: 'metropolitana', etiqueta: 'Zona metropolitana', capa: 'metropolitana', ubic: '#select-zm-metro', modo: '#select-modo-metro',
            ayuda: 'Una de las zonas metropolitanas del visor.' },
        { id: 'municipal', etiqueta: 'Municipal', capa: 'municipio', ubic: '#municipal-estado-select', modo: null,
            ayuda: 'Una entidad federativa y, dentro de ella, un municipio (AGEB).' }
    ];

    // Paleta de las infografías de pdf_3 (azul institucional y grises de apoyo) y el dorado de la portada.
    var AZUL = [19, 41, 75], GRIS = [71, 85, 105], BORDE = [203, 213, 225], FONDO = [248, 250, 252], ORO = [245, 184, 46];
    var CARTA = { w: 215.9, h: 279.4, m: 10 };

    var estado = null;          // cuestionario en curso
    var modal = null;
    var foco = null;
    var ocupado = false;
    var cacheLogos = null;
    var cacheEntidades = null;
    var cacheFuentes = null;

    // Filtros cuyo marcador no dice qué se está eligiendo («Todos los municipios»).
    var ROTULOS = { 'select-municipio-filter': 'Municipio', 'select-indice-municipal': 'Índice' };

    // ---- utilidades ------------------------------------------------------------------------------------------------

    function $(sel) { return document.querySelector(sel); }

    function pausa(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

    /** Espera a que cond() sea verdadera (se revisa cada 120 ms). Devuelve true si se cumplió, false si se agotó el tiempo. */
    function esperar(cond, ms) {
        return new Promise(function (resolve) {
            var t0 = Date.now();
            (function revisa() {
                var ok = false;
                try { ok = !!cond(); } catch (e) { ok = false; }
                if (ok) return resolve(true);
                if (Date.now() - t0 > ms) return resolve(false);
                setTimeout(revisa, 120);
            })();
        });
    }

    /** El mapa «esta quieto»: sin movimiento durante 700 ms y sin teselas por descargar (o se agotó el tiempo). */
    function esperarMapa(ms) {
        return new Promise(function (resolve) {
            if (typeof map === 'undefined' || !map) return resolve(false);
            var ultimo = Date.now(), t0 = Date.now();
            var alMover = function () { ultimo = Date.now(); };
            map.on('movestart move moveend zoomstart zoomend', alMover);
            (function revisa() {
                var quieto = Date.now() - ultimo > 700 && !document.querySelector('#map .leaflet-tile-loading');
                if (quieto || Date.now() - t0 > (ms || 9000)) {
                    map.off('movestart move moveend zoomstart zoomend', alMover);
                    return resolve(quieto);
                }
                setTimeout(revisa, 150);
            })();
        });
    }

    function visible(el) { return !!el && el.offsetParent !== null; }

    function opciones(sel) {
        if (!sel) return [];
        // «indice» es la posición de la opción: en Municipal varias entidades comparten el mismo valor («Region Norte»), así que
        // elegir por valor caería siempre en la primera.
        return Array.prototype.map.call(sel.options, function (o, i) { return { valor: o.value, texto: o.textContent.trim(), indice: i, off: o.disabled || o.value === '' }; })
            .filter(function (o) { return !o.off; });
    }

    function aplicar(sel, opcion) {
        sel.selectedIndex = opcion.indice;
        sel.dispatchEvent(new Event('change', { bubbles: true }));
    }

    function sinAcentos(t) { return String(t).normalize('NFD').replace(/[̀-ͯ]/g, ''); }

    function nombreDeArchivo(escala, ubicacion, fecha) {
        var limpio = function (t) { return sinAcentos(t).replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, ''); };
        var f = fecha || new Date();
        var iso = f.getFullYear() + '-' + String(f.getMonth() + 1).padStart(2, '0') + '-' + String(f.getDate()).padStart(2, '0');
        return 'Monografia_' + limpio(escala) + '_' + limpio(ubicacion) + '_' + iso + '.pdf';
    }

    /** Escala aproximada del visor (1:N) a 96 ppp, redondeada a dos cifras significativas. */
    function escalaDelVisor() {
        if (typeof map === 'undefined' || !map) return null;
        var c = map.getCenter();
        var mpp = 156543.03392 * Math.cos(c.lat * Math.PI / 180) / Math.pow(2, map.getZoom());
        var den = mpp * 96 / 0.0254;
        if (!isFinite(den) || den <= 0) return null;
        var p = Math.pow(10, Math.floor(Math.log10(den)) - 1);
        return Math.round(den / p) * p;
    }

    function fechaLarga(d) {
        // Los espacios finos (U+202F) que pone el navegador antes de «a. m.» no existen en la fuente del PDF: se cambian por espacios normales.
        try { return d.toLocaleString('es-MX', { dateStyle: 'long', timeStyle: 'short' }).replace(/[\u202f\u00a0]/g, ' '); }
        catch (e) { return d.toISOString().slice(0, 16).replace('T', ' '); }
    }

    function escalaPorId(id) { return ESCALAS.filter(function (e) { return e.id === id; })[0]; }

    // ---- recursos --------------------------------------------------------------------------------------------------

    function cargarEntidades() {
        if (!cacheEntidades) cacheEntidades = AppData.load(RUTA_ENTIDADES).catch(function (e) { cacheEntidades = null; throw e; });
        return cacheEntidades;
    }

    function cargarFuentes() {
        if (!cacheFuentes) cacheFuentes = AppData.load(RUTA_FUENTES).catch(function (e) { cacheFuentes = null; throw e; });
        return cacheFuentes;
    }

    function cargarImagen(url) {
        return new Promise(function (resolve, reject) {
            var img = new Image();
            img.onload = function () { resolve(img); };
            img.onerror = function () { reject(new Error('No se pudo cargar ' + url)); };
            img.src = url;
        });
    }

    function cargarLogos() {
        if (!cacheLogos) {
            cacheLogos = Promise.all([cargarImagen(RUTA_LOGOS.unam), cargarImagen(RUTA_LOGOS.iiec)])
                .then(function (r) { return { unam: r[0], iiec: r[1] }; })
                .catch(function () { cacheLogos = null; return null; });       // sin logotipos el PDF sale igual, con el texto
        }
        return cacheLogos;
    }

    // ---- captura ---------------------------------------------------------------------------------------------------

    var cargandoHtml2canvas = null;

    function asegurarHtml2canvas() {
        if (typeof html2canvas === 'function') return Promise.resolve(true);
        if (!cargandoHtml2canvas) {
            cargandoHtml2canvas = new Promise(function (resolve) {
                var t = document.createElement('script');
                t.src = RUTA_HTML2CANVAS_RESPALDO; t.async = true;
                t.onload = function () { resolve(typeof html2canvas === 'function'); };
                t.onerror = function () { cargandoHtml2canvas = null; resolve(false); };
                document.head.appendChild(t);
            });
        }
        return cargandoHtml2canvas;
    }

    function capturar(el, opts) {
        return asegurarHtml2canvas().then(function (hay) { return hay && el ? capturarElemento(el, opts) : null; });
    }

    function capturarElemento(el, opts) {
        var ancho = el.clientWidth || 1200;
        return html2canvas(el, Object.assign({
            useCORS: true, allowTaint: false, logging: false, backgroundColor: '#0b1220',
            scale: Math.max(1, Math.min(2, 2400 / ancho)),
            // html2canvas arma su copia del documento en un iframe, y ahí las animaciones CSS empiezan de nuevo: sin tocarlas el panel lateral,
            // que entra deslizándose, sale desplazado a medio camino. Quitarlas con «animation: none» tampoco sirve: las tarjetas que nacen con
            // opacidad 0 y la recuperan con la animación (el «Marco normativo», por ejemplo) saldrían invisibles. Por eso cada animación se lleva
            // a su estado final, que es el que la pantalla ya tiene; solo si el navegador no sabe hacerlo se cae a «animation: none».
            onclone: function (copia) {
                var st = copia.createElement('style');
                var terminadas = false;
                try {
                    if (typeof copia.getAnimations === 'function') {
                        copia.getAnimations().forEach(function (a) { try { a.finish(); } catch (e) { a.cancel(); } });   // las infinitas no terminan: se cancelan
                        terminadas = true;
                    }
                } catch (e) { terminadas = false; }
                st.textContent = '*, *::before, *::after { transition: none !important; }' + (terminadas ? '' : ' *, *::before, *::after { animation: none !important; }');
                copia.head.appendChild(st);
            },
            ignoreElements: function (n) {
                return !!(n.classList && n.classList.contains('mono-ignorar')) || n.id === 'onboarding-overlay' || n.id === 'dashboard-open-hint';
            }
        }, opts || {})).then(function (canvas) {
            return { url: canvas.toDataURL('image/jpeg', 0.92), w: canvas.width, h: canvas.height };
        }).catch(function (e) {
            console.warn('Captura no disponible:', e);
            return null;
        });
    }

    /** Pantalla completa del visor (mapa, panel lateral y gráficas); la barra de navegación queda fuera. */
    function capturarPantalla() {
        var barra = document.getElementById('nav-bar');
        var alto = Math.max(200, window.innerHeight - (barra ? barra.offsetHeight : 0));
        return capturar(document.body, { x: 0, y: barra ? barra.offsetHeight : 0, width: window.innerWidth, height: alto,
            windowWidth: window.innerWidth, windowHeight: window.innerHeight, scrollX: 0, scrollY: 0 });
    }

    var panelAbiertoAqui = false;      // el panel estaba plegado y lo abrió la monografía: al terminar se vuelve a plegar

    /** El panel lateral tiene que estar abierto en la captura; se abre si estaba plegado y se espera a que termine de deslizarse. */
    function abrirPanel() {
        var p = document.getElementById('left-sidebar-container'), t = document.getElementById('sidebar-toggle-tab');
        if (p && t && p.classList.contains('hidden-panel')) { panelAbiertoAqui = true; t.click(); return pausa(700); }
        return Promise.resolve();
    }

    function restaurarPanel() {
        if (!panelAbiertoAqui) return;
        panelAbiertoAqui = false;
        var p = document.getElementById('left-sidebar-container'), t = document.getElementById('sidebar-toggle-tab');
        if (p && t && !p.classList.contains('hidden-panel')) t.click();
    }

    function capturarLeyenda() {
        var caja = document.getElementById('legend-overlay');
        var interior = document.getElementById('legend-content');
        if (!visible(caja) || !interior || !interior.textContent.trim()) return Promise.resolve(null);
        return capturar(interior, { backgroundColor: '#0f1b30' });
    }

    // ---- localización ----------------------------------------------------------------------------------------------

    /** Entidades que se resaltan en el mapa de localización, según lo elegido en «Ubicación geográfica». */
    function resolverLocalizacion(esc, ubic) {
        var tabla = window.AppUbicacion;
        var res = { titulo: ubic.texto, claves: [], pais: false, nombres: [] };
        if (!tabla) return res;
        if (ubic.valor === tabla.VALOR_PAIS) { res.pais = true; res.titulo = 'México (nacional)'; return res; }
        var e;
        if (esc.id === 'metropolitana') {
            var z = tabla.zona(ubic.valor);
            if (z) {
                z.claves.forEach(function (c) { var k = c.slice(0, 2); if (res.claves.indexOf(k) < 0) res.claves.push(k); });
            }
        } else {
            e = tabla.entidad(esc.id === 'municipal' ? ubic.texto : ubic.valor);
            if (e) res.claves.push(e.cve);
        }
        res.nombres = res.claves.map(function (k) {
            var f = tabla.entidades().filter(function (x) { return x.cve === k; })[0];
            return f ? (k === '15' ? 'Estado de México' : f.nombre) : k;
        });
        return res;
    }

    // ---- PDF -------------------------------------------------------------------------------------------------------

    /** Escribe una referencia APA 7 con cursivas (*...*) y sangría francesa. Con dibujar=false solo mide. Devuelve la y final. */
    function escribirRef(doc, txt, x, y, ancho, sangria, lh, dibujar) {
        var tokens = [], pendiente = false;
        txt.split('*').forEach(function (seg, i) {
            (seg.match(/\S+|\s+/g) || []).forEach(function (t) {
                if (/^\s+$/.test(t)) { pendiente = true; return; }
                tokens.push({ w: t, it: i % 2 === 1, pegado: !pendiente && tokens.length > 0 });
                pendiente = false;
            });
            if (/\s$/.test(seg)) pendiente = true;
        });
        var cx = x, cy = y, xmax = x + ancho;
        tokens.forEach(function (t) {
            doc.setFont('helvetica', t.it ? 'italic' : 'normal');
            var wt = doc.getTextWidth(t.w);
            var sp = (t.pegado || cx === x || cx === x + sangria) ? 0 : doc.getTextWidth(' ');
            if (cx + sp + wt > xmax && cx > x + sangria) { cy += lh; cx = x + sangria; sp = 0; }
            cx += sp;
            if (dibujar) doc.text(t.w, cx, cy);
            cx += wt;
        });
        doc.setFont('helvetica', 'normal');
        return cy;
    }

    function titulo(doc, texto, x, y) {
        doc.setFont('helvetica', 'bold'); doc.setFontSize(7.2); doc.setTextColor(AZUL[0], AZUL[1], AZUL[2]);
        if (doc.setCharSpace) doc.setCharSpace(0.35);
        doc.text(texto.toUpperCase(), x, y);
        if (doc.setCharSpace) doc.setCharSpace(0);
    }

    function dibujarMapaLocalizacion(doc, geo, loc, caja) {
        var lon0 = -118.6, lon1 = -86.5, lat0 = 14.4, lat1 = 32.8;
        var k = Math.cos(23.4 * Math.PI / 180);
        var dx = (lon1 - lon0) * k, dy = lat1 - lat0;
        var s = Math.min(caja.w / dx, caja.h / dy);
        var ox = caja.x + (caja.w - dx * s) / 2, oy = caja.y + (caja.h - dy * s) / 2;
        var px = function (lon) { return ox + (lon - lon0) * k * s; };
        var py = function (lat) { return oy + (lat1 - lat) * s; };
        doc.setLineWidth(0.12);
        (geo.features || []).forEach(function (f) {
            var marcada = loc.claves.indexOf(f.properties.CVEGEO) >= 0;
            if (marcada) { doc.setFillColor(ORO[0], ORO[1], ORO[2]); doc.setDrawColor(AZUL[0], AZUL[1], AZUL[2]); }
            else if (loc.pais) { doc.setFillColor(191, 207, 227); doc.setDrawColor(255, 255, 255); }
            else { doc.setFillColor(226, 232, 240); doc.setDrawColor(148, 163, 184); }
            var g = f.geometry;
            var polis = g.type === 'MultiPolygon' ? g.coordinates : [g.coordinates];
            polis.forEach(function (poli) {
                var anillo = poli[0];
                if (!anillo || anillo.length < 3) return;
                var seg = [], ax = px(anillo[0][0]), ay = py(anillo[0][1]), bx = ax, by = ay;
                for (var i = 1; i < anillo.length; i++) {
                    var nx = px(anillo[i][0]), ny = py(anillo[i][1]);
                    seg.push([nx - bx, ny - by]); bx = nx; by = ny;
                }
                doc.lines(seg, ax, ay, [1, 1], 'FD', true);
            });
        });
        return { x: ox, y: oy, w: dx * s, h: dy * s };
    }

    /**
     * Arma el PDF de una hoja. d = { escala, escalaEtiqueta, ubicacion, ubicacionTexto, tipoAnalisis, parametros:[{etiqueta,texto}],
     *   fecha, centro:[lat,lon], zoom, den, captura:{url,w,h}|null, leyenda:{url,w,h}|null, geo, fuentes:[apa...], loc, logos }
     */
    function construirPdf(d) {
        var JsPdf = window.jspdf && window.jspdf.jsPDF;
        if (!JsPdf) throw new Error('jsPDF no disponible');
        var doc = new JsPdf({ unit: 'mm', format: 'letter', orientation: 'portrait', compress: true });
        var W = CARTA.w, H = CARTA.h, M = CARTA.m, A = W - 2 * M;
        var ubicRotulo = d.loc && d.loc.titulo ? d.loc.titulo : d.ubicacionTexto;

        doc.setProperties({
            title: 'Monografía · ' + d.escalaEtiqueta + ' · ' + ubicRotulo,
            subject: d.tipoAnalisis || 'Monografía del visor',
            author: 'Instituto de Investigaciones Económicas, UNAM',
            creator: 'Geovisualizador multiescalar'
        });

        // -- encabezado --
        doc.setFillColor(AZUL[0], AZUL[1], AZUL[2]); doc.rect(0, 0, W, 32, 'F');
        doc.setFillColor(ORO[0], ORO[1], ORO[2]); doc.rect(0, 32, W, 0.8, 'F');
        var xl = M;
        if (d.logos) {
            var hl = 15;
            [d.logos.unam, d.logos.iiec].forEach(function (img) {
                var wl = hl * img.naturalWidth / img.naturalHeight;
                doc.addImage(img, 'PNG', xl, 8.5, wl, hl);
                xl += wl + 5;
            });
        } else {
            doc.setTextColor(255, 255, 255); doc.setFont('helvetica', 'bold'); doc.setFontSize(10);
            doc.text('UNAM · IIEc', M, 18);
            xl = M + 40;
        }
        var xr = W - M, anchoTit = xr - Math.max(xl + 4, 92);
        doc.setTextColor(203, 213, 225); doc.setFont('helvetica', 'normal'); doc.setFontSize(6.6);
        // El texto va con separación entre letras (CharSpace): jsPDF no la cuenta al alinear a la derecha ni al cortar renglones, así que se mide a mano.
        var ceja = ('MONOGRAFÍA · ' + d.escalaEtiqueta + ' · ALCANCE: ' + ubicRotulo).toUpperCase(), sep = 0.45;
        while (ceja.length > 4 && doc.getTextWidth(ceja) + ceja.length * sep > anchoTit) ceja = ceja.slice(0, -4).replace(/\s+$/, '') + '...';
        if (doc.setCharSpace) doc.setCharSpace(sep);
        doc.text(ceja, xr - doc.getTextWidth(ceja) - ceja.length * sep, 8.5);
        if (doc.setCharSpace) doc.setCharSpace(0);
        doc.setTextColor(255, 255, 255); doc.setFont('helvetica', 'bold'); doc.setFontSize(14.5);
        var tit = doc.splitTextToSize(d.tipoAnalisis || ('Escala ' + d.escalaEtiqueta), anchoTit).slice(0, 2);
        doc.text(tit, xr, 15.5, { align: 'right' });
        doc.setFont('helvetica', 'normal'); doc.setFontSize(7.4); doc.setTextColor(203, 213, 225);
        doc.text('REGISTRO CARTOGRÁFICO Y DE CONSULTA · ' + fechaLarga(d.fecha).toUpperCase(), xr, tit.length > 1 ? 27.8 : 23.5, { align: 'right' });

        // -- parámetros de la consulta --
        titulo(doc, 'Parámetros de la consulta', M, 37.8);
        doc.setDrawColor(BORDE[0], BORDE[1], BORDE[2]); doc.setLineWidth(0.25); doc.line(M, 39, W - M, 39);
        var params = (d.parametros || []).map(function (p) { return p.etiqueta + ': ' + p.texto; }).join('; ') || 'Sin parámetros adicionales';
        var centro = d.centro ? d.centro[0].toFixed(4) + '° N, ' + Math.abs(d.centro[1]).toFixed(4) + '° O' : '';
        var filas = [
            [['Escala de análisis', d.escalaEtiqueta], ['Fecha de generación', fechaLarga(d.fecha)]],
            [['Tipo de análisis', d.tipoAnalisis || 'No aplica en esta escala'], ['Centro de la vista', centro + (d.zoom !== null && d.zoom !== undefined ? ' · zoom ' + d.zoom : '')]],
            [['Parámetros', params], ['Escala del visor', d.den ? 'aprox. 1:' + d.den.toLocaleString('es-MX') + ' (pantalla a 96 ppp)' : '']],
            [['Ubicación geográfica', ubicRotulo + (d.loc && d.loc.claves.length ? ' (CVE ' + d.loc.claves.join(', ') + ')' : '')],
                ['Referencia', 'Datos en EPSG:4326 (WGS 84); vista en Web Mercator (EPSG:3857)']]
        ];
        var mitad = A / 2, y = 40.4;
        filas.forEach(function (fila, i) {
            if (i % 2 === 0) { doc.setFillColor(FONDO[0], FONDO[1], FONDO[2]); doc.rect(M, y - 0.8, A, 7, 'F'); }
            fila.forEach(function (c, j) {
                var x = M + j * mitad + 1.5;
                doc.setFont('helvetica', 'bold'); doc.setFontSize(6.3); doc.setTextColor(100, 116, 139);
                doc.text(c[0].toUpperCase(), x, y + 1.4);
                doc.setFont('helvetica', 'normal'); doc.setFontSize(7.3); doc.setTextColor(30, 41, 59);
                var ls = doc.splitTextToSize(c[1] || '', mitad - 38);
                if (ls.length > 2) { ls = ls.slice(0, 2); ls[1] = ls[1].replace(/.{0,3}$/, '...'); }
                doc.text(ls, x + 34, y + 1.4, { lineHeightFactor: 1.05 });
            });
            y += 7;
        });

        // -- distribución vertical: de abajo hacia arriba --
        // Las referencias ocupan lo que necesiten (se achica la letra si son muchas); sobre ellas va la franja de simbología y
        // localización, y la captura del visor se queda con todo el espacio que sobre.
        var refs = (d.fuentes || []).slice();
        refs.push('Instituto de Investigaciones Económicas, UNAM. (' + d.fecha.getFullYear() + '). *Monografía de consulta: ' + d.escalaEtiqueta + ', ' + ubicRotulo + '* [Documento generado con el Geovisualizador multiescalar].');
        var tam = 6.8, lh = 0, altoRefs = 0, limiteRefs = 34;
        for (; tam >= 5.2; tam -= 0.3) {
            doc.setFontSize(tam); lh = tam * 0.43;
            var yy = 0;
            refs.forEach(function (r) { yy = escribirRef(doc, r, M, yy, A, 5, lh, false) + lh + 0.8; });
            altoRefs = yy - lh - 0.8;
            if (altoRefs <= limiteRefs) break;
        }
        var yPie = H - 11, yRefs = yPie - 3.5 - altoRefs - lh * 0.2;       // primera línea de las referencias
        var yFuentesT = yRefs - 4.6;
        var hb = 42, yb0 = yFuentesT - 3.8 - hb, ybT = yb0 - 2.4;           // cajas de la franja y su título
        var cy = 74, ch = ybT - 4.6 - cy;

        // -- captura del visor --
        titulo(doc, 'Captura del visor', M, 71.6);
        doc.setDrawColor(BORDE[0], BORDE[1], BORDE[2]); doc.setLineWidth(0.25); doc.line(M, 72.8, W - M, 72.8);
        var cx = M, cw = A;
        doc.setFillColor(11, 18, 32); doc.rect(cx, cy, cw, ch, 'F');
        if (d.captura) {
            var rz = Math.min(cw / d.captura.w, ch / d.captura.h);
            var iw = d.captura.w * rz, ih = d.captura.h * rz;
            doc.addImage(d.captura.url, 'JPEG', cx + (cw - iw) / 2, cy + (ch - ih) / 2, iw, ih, undefined, 'FAST');
        } else {
            doc.setTextColor(203, 213, 225); doc.setFontSize(8);
            doc.text('La captura del visor no pudo generarse en este navegador.', cx + cw / 2, cy + ch / 2, { align: 'center' });
        }
        doc.setDrawColor(AZUL[0], AZUL[1], AZUL[2]); doc.setLineWidth(0.3); doc.rect(cx, cy, cw, ch);

        // -- simbología y localización --
        var xl2 = M, wl2 = 112, xr2 = M + wl2 + 4, wr2 = A - wl2 - 4;
        titulo(doc, 'Simbología', xl2, ybT);
        titulo(doc, 'Localización por entidad federativa', xr2, ybT);
        doc.setDrawColor(BORDE[0], BORDE[1], BORDE[2]); doc.setLineWidth(0.25);
        doc.line(xl2, ybT + 1.2, xl2 + wl2, ybT + 1.2); doc.line(xr2, ybT + 1.2, xr2 + wr2, ybT + 1.2);
        var y0 = yb0;
        doc.setFillColor(15, 27, 48); doc.rect(xl2, y0, wl2, hb, 'F');
        if (d.leyenda) {
            var rl = Math.min((wl2 - 3) / d.leyenda.w, (hb - 3) / d.leyenda.h);
            doc.addImage(d.leyenda.url, 'JPEG', xl2 + 1.5, y0 + 1.5, d.leyenda.w * rl, d.leyenda.h * rl, undefined, 'FAST');
        } else {
            doc.setTextColor(203, 213, 225); doc.setFontSize(7.2);
            doc.text('Sin simbología activa para esta consulta.', xl2 + wl2 / 2, y0 + hb / 2, { align: 'center' });
        }
        doc.setDrawColor(AZUL[0], AZUL[1], AZUL[2]); doc.setLineWidth(0.3); doc.rect(xl2, y0, wl2, hb);
        doc.setFillColor(FONDO[0], FONDO[1], FONDO[2]); doc.rect(xr2, y0, wr2, hb, 'F');
        if (d.geo) {
            dibujarMapaLocalizacion(doc, d.geo, d.loc || { claves: [], pais: false }, { x: xr2 + 1.5, y: y0 + 1.5, w: 52, h: hb - 3 });
        }
        var xt = xr2 + 56, wt = wr2 - 58;
        doc.setFont('helvetica', 'bold'); doc.setFontSize(6.3); doc.setTextColor(100, 116, 139);
        doc.text(d.loc && d.loc.pais ? 'ALCANCE' : 'RESALTADO', xt, y0 + 5);
        doc.setFont('helvetica', 'normal'); doc.setFontSize(7.2); doc.setTextColor(30, 41, 59);
        var nom = d.loc && d.loc.pais ? ['Todo el país'] : (d.loc && d.loc.nombres.length ? d.loc.nombres : [ubicRotulo]);
        doc.text(doc.splitTextToSize(nom.join(', '), wt).slice(0, 6), xt, y0 + 9, { lineHeightFactor: 1.15 });
        doc.setFontSize(5.8); doc.setTextColor(100, 116, 139);
        doc.text(doc.splitTextToSize('Mapa esquemático; no es cartografía de análisis.', wt), xt, y0 + hb - 5.5);
        doc.setDrawColor(AZUL[0], AZUL[1], AZUL[2]); doc.setLineWidth(0.3); doc.rect(xr2, y0, wr2, hb);

        // -- fuentes (APA 7) --
        titulo(doc, 'Fuentes', M, yFuentesT);
        doc.setDrawColor(BORDE[0], BORDE[1], BORDE[2]); doc.setLineWidth(0.25); doc.line(M, yFuentesT + 1.2, W - M, yFuentesT + 1.2);
        doc.setFontSize(tam); doc.setTextColor(51, 65, 85);
        var ye = yRefs;
        refs.forEach(function (r) { ye = escribirRef(doc, r, M, ye, A, 5, lh, true) + lh + 0.8; });

        // -- pie --
        doc.setFillColor(AZUL[0], AZUL[1], AZUL[2]); doc.rect(0, H - 11, W, 11, 'F');
        doc.setFont('helvetica', 'normal'); doc.setFontSize(6.8); doc.setTextColor(255, 255, 255);
        doc.text('Instituto de Investigaciones Económicas (IIEc) · Universidad Nacional Autónoma de México (UNAM)', M, H - 4.2);
        doc.text('Geovisualizador multiescalar · Monografía de consulta', W - M, H - 4.2, { align: 'right' });
        return doc;
    }

    // ---- cuestionario ----------------------------------------------------------------------------------------------

    function nuevoEstado() {
        return { paso: 'escala', escala: null, ubic: null, modo: null, params: [], respondidos: [], pregunta: null, n: 1 };
    }

    function elem(tag, clase, texto) {
        var e = document.createElement(tag);
        if (clase) e.className = clase;
        if (texto !== undefined) e.textContent = texto;
        return e;
    }

    function crearModal() {
        var m = elem('div', 'mono-modal mono-ignorar');
        m.setAttribute('role', 'dialog');
        m.setAttribute('aria-modal', 'true');
        m.setAttribute('aria-labelledby', 'mono-titulo');
        m.hidden = true;
        var caja = elem('div', 'mono-caja');
        var barra = elem('div', 'mono-barra');
        var t = elem('span', 'mono-titulo', 'Generar monografía (PDF de una hoja)');
        t.id = 'mono-titulo';
        var manual = elem('button', 'mono-enlace', 'Manual operativo');
        manual.type = 'button'; manual.id = 'mono-manual';
        manual.addEventListener('click', function () { cerrar(); if (window.ManualOperativo) window.ManualOperativo.iniciar('monografia'); });
        var x = elem('button', 'mono-cerrar', '×');
        x.type = 'button'; x.id = 'mono-cerrar'; x.setAttribute('aria-label', 'Cerrar');
        x.addEventListener('click', cerrar);
        barra.appendChild(t); barra.appendChild(manual); barra.appendChild(x);
        var cuerpo = elem('div', 'mono-cuerpo'); cuerpo.id = 'mono-cuerpo';
        var pie = elem('div', 'mono-pie'); pie.id = 'mono-pie';
        caja.appendChild(barra); caja.appendChild(cuerpo); caja.appendChild(pie);
        m.appendChild(caja);
        m.addEventListener('click', function (e) { if (e.target === m && !ocupado) cerrar(); });
        document.body.appendChild(m);
        return m;
    }

    function boton(texto, id, clase, fn) {
        var b = elem('button', 'mono-btn ' + (clase || ''), texto);
        b.type = 'button'; b.id = id;
        b.addEventListener('click', fn);
        return b;
    }

    /** Muestra una pregunta cerrada. opts: { titulo, ayuda, opciones:[{valor,texto}], actual, siguiente, puedeGenerar, atras } */
    function pintarPregunta(q) {
        var cuerpo = $('#mono-cuerpo'), pie = $('#mono-pie');
        cuerpo.textContent = ''; pie.textContent = '';
        estado.pregunta = q;
        var cab = elem('div', 'mono-pregunta-n', 'Pregunta ' + estado.n);
        var h = elem('h3', 'mono-pregunta', q.titulo);
        cuerpo.appendChild(cab); cuerpo.appendChild(h);
        if (q.ayuda) cuerpo.appendChild(elem('p', 'mono-ayuda', q.ayuda));
        var lista = elem('div', 'mono-opciones'); lista.setAttribute('role', 'radiogroup'); lista.setAttribute('aria-labelledby', 'mono-titulo');
        lista.id = 'mono-opciones';
        q.opciones.forEach(function (o, i) {
            var et = elem('label', 'mono-opcion');
            var r = document.createElement('input');
            r.type = 'radio'; r.name = 'mono-q'; r.value = String(i);
            if (q.actual && q.actual.texto === o.texto) r.checked = true;
            r.addEventListener('change', function () { $('#mono-siguiente').disabled = false; var g = $('#mono-generar-ya'); if (g) g.disabled = false; });
            et.appendChild(r); et.appendChild(elem('span', 'mono-opcion-texto', o.texto));
            lista.appendChild(et);
        });
        cuerpo.appendChild(lista);
        var aviso = elem('p', 'mono-aviso'); aviso.id = 'mono-aviso'; aviso.setAttribute('role', 'status');
        cuerpo.appendChild(aviso);

        if (q.atras) pie.appendChild(boton('Atrás', 'mono-atras', 'sec', q.atras));
        var espacio = elem('span', 'mono-espacio'); pie.appendChild(espacio);
        pie.appendChild(boton('Cancelar', 'mono-cancelar', 'sec', cerrar));
        if (q.puedeGenerar) {
            var g = boton('Generar con lo elegido', 'mono-generar-ya', 'sec', function () { resumen(); });
            g.disabled = false;
            pie.appendChild(g);
        }
        var sig = boton('Siguiente', 'mono-siguiente', 'pri', function () {
            var r = lista.querySelector('input:checked');
            if (r) q.siguiente(q.opciones[Number(r.value)]);
        });
        sig.disabled = !lista.querySelector('input:checked');
        pie.appendChild(sig);
        var primero = lista.querySelector('input:checked') || lista.querySelector('input');
        if (primero) primero.focus();
    }

    function avisar(texto, error) {
        var a = $('#mono-aviso');
        if (a) { a.textContent = texto || ''; a.className = 'mono-aviso' + (error ? ' mono-error' : ''); }
    }

    function bloquear(si, texto) {
        ocupado = si;
        var pie = $('#mono-pie');
        if (pie) Array.prototype.forEach.call(pie.querySelectorAll('button'), function (b) { if (b.id !== 'mono-cancelar') b.disabled = si; });
        if (si) avisar(texto || 'Aplicando en el visor…');
    }

    // Pregunta 1: escala
    function preguntaEscala() {
        estado.paso = 'escala'; estado.n = 1;
        pintarPregunta({
            titulo: '¿De qué escala quieres la monografía?',
            ayuda: 'El cuestionario recorre los mismos filtros del visor y aplica cada respuesta en pantalla.',
            opciones: ESCALAS.map(function (e) { return { valor: e.id, texto: e.etiqueta + ' — ' + e.ayuda }; }),
            actual: estado.escala ? { texto: estado.escala.etiqueta + ' — ' + estado.escala.ayuda } : null,
            siguiente: function (o) { elegirEscala(escalaPorId(o.valor)); }
        });
    }

    function elegirEscala(esc) {
        bloquear(true, 'Cargando los filtros de la escala ' + esc.etiqueta.toLowerCase() + '…');
        estado.escala = esc; estado.ubic = null; estado.modo = null; estado.params = []; estado.respondidos = [];
        if (typeof showSection === 'function') showSection('inicio');
        abrirPanel();
        // Se vacían los filtros antes de cargar la escala: así solo cuentan los <select> NUEVOS y no los de una carga anterior que
        // todavía esté a medio rehacerse (loadLayer vuelve a construirlos cuando llegan los datos).
        var filtros = document.getElementById('filter-buttons-container');
        if (filtros) filtros.textContent = '';
        loadLayer(esc.capa);
        esperar(function () {
            var s = $(esc.ubic);
            return s && opciones(s).length > (esc.id === 'nacional' ? 1 : 0);
        }, 15000).then(function (ok) {
            bloquear(false);
            if (!ok) { avisar('No se cargaron los filtros de esta escala. Vuelve a intentarlo o elige otra escala.', true); return; }
            preguntaUbicacion();
        });
    }

    // Pregunta 2: ubicación
    function preguntaUbicacion() {
        estado.paso = 'ubicacion'; estado.n = 2;
        var esc = estado.escala;
        pintarPregunta({
            titulo: '¿Qué ubicación geográfica?',
            ayuda: 'Al elegirla, el visor centra el mapa en ella y muestra sus datos duros.',
            opciones: opciones($(esc.ubic)),
            actual: estado.ubic,
            atras: preguntaEscala,
            siguiente: function (o) { elegirUbicacion(o); }
        });
    }

    function elegirUbicacion(o) {
        var esc = estado.escala;
        bloquear(true, 'Centrando el mapa…');
        estado.ubic = o; estado.modo = null; estado.params = []; estado.respondidos = [];
        aplicar($(esc.ubic), o);
        var porModo = esc.modo ? esperar(function () { return visible($(esc.modo)) && opciones($(esc.modo)).length > 0; }, 4000)
            : esperar(function () { return !!siguienteParametro(); }, 4000);
        Promise.all([porModo, esperarMapa(9000)]).then(function () {
            bloquear(false);
            if (esc.modo && visible($(esc.modo))) preguntaModo();
            else avanzarParametros();
        });
    }

    // Pregunta 3: tipo de análisis
    function preguntaModo() {
        estado.paso = 'modo'; estado.n = 3;
        var esc = estado.escala;
        pintarPregunta({
            titulo: '¿Qué tipo de análisis?',
            ayuda: 'Lo que quieras ver sobre la ubicación elegida.',
            opciones: opciones($(esc.modo)),
            actual: estado.modo,
            atras: preguntaUbicacion,
            puedeGenerar: false,
            siguiente: function (o) { elegirModo(o); }
        });
    }

    function elegirModo(o) {
        bloquear(true, 'Aplicando el análisis…');
        estado.modo = o; estado.params = []; estado.respondidos = [];
        aplicar($(estado.escala.modo), o);
        pausa(500).then(function () { return esperarMapa(9000); }).then(function () { bloquear(false); avanzarParametros(); });
    }

    // Preguntas 4…: filtros que el análisis todavía pide
    function etiquetaDe(sel) {
        var r = ROTULOS[sel.id] || null, ph = sel.options[0];
        if (!r && ph && ph.disabled) r = ph.textContent.replace(/^[\s\-–—]+|[\s\-–—]+$/g, '');   // «-- Grupo Industrial --» -> «Grupo Industrial»
        var s = sel.previousElementSibling;
        while (s && !r) { if (s.tagName === 'SMALL' && s.textContent.trim()) r = s.textContent.trim(); s = s.previousElementSibling; }
        return (r || 'Parámetro').replace(/:$/, '');
    }

    /** Primer <select> de los filtros que está a la vista, sin responder y con opciones para elegir. */
    function siguienteParametro() {
        var cont = document.getElementById('filter-buttons-container');
        if (!cont) return null;
        var ya = estado ? estado.respondidos : [];
        var esc = estado && estado.escala;
        return Array.prototype.filter.call(cont.querySelectorAll('select'), function (s) {
            if (esc && (s === $(esc.ubic) || (esc.modo && s === $(esc.modo)))) return false;
            return visible(s) && s.value === '' && ya.indexOf(s) < 0 && opciones(s).length > 0;
        })[0] || null;
    }

    function avanzarParametros() {
        var s = siguienteParametro();
        if (!s || estado.params.length >= 8) { resumen(); return; }
        preguntaParam(s, estado.params.length, null);
    }

    function preguntaParam(sel, idx, actual) {
        var esc = estado.escala, etiqueta = etiquetaDe(sel);
        estado.paso = 'param'; estado.n = (esc.modo ? 4 : 3) + idx;
        pintarPregunta({
            titulo: 'Elige: ' + etiqueta,
            ayuda: 'Puedes generar la monografía con lo elegido hasta aquí o afinar un parámetro más.',
            opciones: opciones(sel),
            actual: actual,
            atras: function () { if (idx > 0) retrocederParam(idx - 1); else if (esc.modo) preguntaModo(); else preguntaUbicacion(); },
            puedeGenerar: true,
            siguiente: function (o) {
                bloquear(true, 'Aplicando en el visor…');
                estado.params.length = idx; estado.respondidos.length = idx;     // si se volvió atrás, lo posterior se vuelve a preguntar
                estado.respondidos.push(sel);
                estado.params.push({ etiqueta: etiqueta, valor: o.valor, texto: o.texto, sel: sel });
                aplicar(sel, o);
                pausa(500).then(function () { return esperarMapa(9000); }).then(function () { bloquear(false); avanzarParametros(); });
            }
        });
    }

    function retrocederParam(idx) {
        var p = estado.params[idx];
        preguntaParam(p.sel, idx, { texto: p.texto });
    }

    // Resumen y generación
    function resumen() {
        estado.paso = 'resumen';
        var cuerpo = $('#mono-cuerpo'), pie = $('#mono-pie');
        cuerpo.textContent = ''; pie.textContent = '';
        cuerpo.appendChild(elem('h3', 'mono-pregunta', 'Lista para generar'));
        cuerpo.appendChild(elem('p', 'mono-ayuda', 'Se capturará el visor como está en pantalla y se armará el PDF de una hoja.'));
        var dl = elem('dl', 'mono-resumen'); dl.id = 'mono-resumen';
        var fila = function (k, v) { dl.appendChild(elem('dt', '', k)); dl.appendChild(elem('dd', '', v)); };
        fila('Escala', estado.escala.etiqueta);
        fila('Ubicación geográfica', estado.ubic ? estado.ubic.texto : '—');
        if (estado.escala.modo) fila('Tipo de análisis', estado.modo ? estado.modo.texto : 'Sin elegir');
        estado.params.forEach(function (p) { fila(p.etiqueta, p.texto); });
        cuerpo.appendChild(dl);
        var aviso = elem('p', 'mono-aviso'); aviso.id = 'mono-aviso'; aviso.setAttribute('role', 'status');
        cuerpo.appendChild(aviso);
        pie.appendChild(boton('Atrás', 'mono-atras', 'sec', function () {
            if (estado.params.length) retrocederParam(estado.params.length - 1);
            else if (estado.escala.modo) preguntaModo();
            else preguntaUbicacion();
        }));
        pie.appendChild(elem('span', 'mono-espacio'));
        pie.appendChild(boton('Cancelar', 'mono-cancelar', 'sec', cerrar));
        pie.appendChild(boton('Generar monografía (PDF)', 'mono-generar', 'pri', generar));
        $('#mono-generar').focus();
    }

    function generar() {
        var esc = estado.escala, ubic = estado.ubic, modo = estado.modo, params = estado.params.slice();
        var JsPdf = window.jspdf && window.jspdf.jsPDF;
        if (!JsPdf) { notificar('No se cargó la librería de PDF (jsPDF). Revisa la conexión a internet e inténtalo de nuevo.', true); return; }
        bloquear(true, 'Generando la monografía…');
        panelAbiertoAqui = false;      // solo se devuelve a su sitio el panel que abra ESTA generación, no uno que abrió el cuestionario o la persona
        var fecha = new Date();
        cerrar(true);
        mostrarProgreso('Generando la monografía…');
        abrirPanel().then(function () { return esperarMapa(9000); }).then(function () {
            return Promise.all([capturarPantalla(), capturarLeyenda(), cargarEntidades().catch(function () { return null; }),
                cargarFuentes().catch(function () { return null; }), AppUbicacion.cargar().catch(function () { return null; }), cargarLogos()]);
        }).then(function (r) {
            var cat = r[3] || { escalas: {}, plataforma: [] };
            var c = (typeof map !== 'undefined' && map) ? map.getCenter() : null;
            var datos = {
                escala: esc.id, escalaEtiqueta: esc.etiqueta, ubicacion: ubic.valor, ubicacionTexto: ubic.texto,
                tipoAnalisis: modo ? modo.texto : '', parametros: params, fecha: fecha,
                centro: c ? [c.lat, c.lng] : null, zoom: (typeof map !== 'undefined' && map) ? map.getZoom() : null, den: escalaDelVisor(),
                captura: r[0], leyenda: r[1], geo: r[2], logos: r[5],
                fuentes: ((cat.escalas && cat.escalas[esc.id]) || []).map(function (f) { return f.apa; }),
                loc: resolverLocalizacion(esc, ubic)
            };
            var doc = construirPdf(datos);
            var nombre = nombreDeArchivo(esc.etiqueta, datos.loc.titulo, fecha);
            doc.save(nombre);
            ocultarProgreso('Monografía generada: ' + nombre);
        }).catch(function (e) {
            console.error('No se pudo generar la monografía:', e);
            ocultarProgreso('No se pudo generar la monografía. Inténtalo de nuevo.', true);
        }).then(restaurarPanel);
    }

    /** Aviso para quien no está dentro del cuestionario: en la ventana si está abierta; si no, en el aviso flotante. */
    function notificar(texto, error) {
        if (modal && !modal.hidden) { avisar(texto, error); return; }
        mostrarProgreso(texto);
        ocultarProgreso(texto, error);
    }

    // ---- monografía directa: con lo que ya está elegido en el visor -------------------------------------------------

    /** La opción que tiene elegida un <select> visible (nunca el marcador «-- Selecciona --»), o null. */
    function opcionElegida(sel) {
        if (!sel || !visible(sel)) return null;
        return opciones(sel).filter(function (o) { return o.indice === sel.selectedIndex; })[0] || null;
    }

    /**
     * Lo que el visor tiene elegido ahora: { escala, ubic, modo, params, falta }. «falta» es null cuando se puede generar, o
     * 'escala' (la escala activa no tiene monografía, p. ej. Global) o 'ubicacion' (todavía no se elige).
     */
    function leerVista() {
        var esc = ESCALAS.filter(function (e) { return e.capa === window.currentScaleType; })[0] || null;
        if (!esc) return { escala: null, ubic: null, modo: null, params: [], falta: 'escala' };
        var ub = opcionElegida($(esc.ubic));
        if (!ub) return { escala: esc, ubic: null, modo: null, params: [], falta: 'ubicacion' };
        var modo = esc.modo ? opcionElegida($(esc.modo)) : null;
        var params = [], cont = document.getElementById('filter-buttons-container');
        if (cont) {
            Array.prototype.forEach.call(cont.querySelectorAll('select'), function (s) {
                if (s === $(esc.ubic) || (esc.modo && s === $(esc.modo))) return;
                var o = opcionElegida(s);
                if (o) params.push({ etiqueta: etiquetaDe(s), valor: o.valor, texto: o.texto, sel: s });
            });
        }
        return { escala: esc, ubic: ub, modo: modo, params: params, falta: null };
    }

    /**
     * Botón «Monografía»: genera el PDF con la vista actual, sin cuestionario y sin tocar los filtros. Si todavía falta la ubicación
     * (o la escala activa no tiene monografía) abre el cuestionario, ya en la pregunta que falta.
     */
    function generarActual() {
        if (ocupado) return;
        var v = leerVista();
        if (v.falta) { abrirDesdeVista(v); return; }
        estado = nuevoEstado();
        estado.escala = v.escala; estado.ubic = v.ubic; estado.modo = v.modo; estado.params = v.params;
        generar();
    }

    function abrirDesdeVista(v) {
        abrir();
        if (v.falta === 'ubicacion' && v.escala && opciones($(v.escala.ubic)).length > (v.escala.id === 'nacional' ? 1 : 0)) {
            estado.escala = v.escala;
            preguntaUbicacion();           // la escala ya es la activa: no se recarga ni se vuelve a preguntar
        }
    }

    // ---- avisos y ventana ------------------------------------------------------------------------------------------

    var aviso = null, avisoT = null;

    function mostrarProgreso(texto) {
        if (!aviso) { aviso = elem('div', 'mono-toast mono-ignorar'); aviso.setAttribute('role', 'status'); aviso.id = 'mono-toast'; document.body.appendChild(aviso); }
        clearTimeout(avisoT);
        aviso.textContent = texto; aviso.className = 'mono-toast mono-ignorar mono-toast-visible';
    }

    function ocultarProgreso(texto, error) {
        ocupado = false;
        if (!aviso) return;
        aviso.textContent = texto;
        aviso.className = 'mono-toast mono-ignorar mono-toast-visible' + (error ? ' mono-toast-error' : '');
        avisoT = setTimeout(function () { aviso.className = 'mono-toast mono-ignorar'; }, 5000);
    }

    function abrir() {
        if (ocupado) return;
        if (!modal) modal = crearModal();
        foco = document.activeElement;
        estado = nuevoEstado();
        modal.hidden = false;
        document.body.classList.add('mono-abierta');
        preguntaEscala();
    }

    function cerrar(sinFoco) {
        if (!modal || modal.hidden) return;
        modal.hidden = true;
        document.body.classList.remove('mono-abierta');
        if (sinFoco !== true && foco && foco.focus && document.contains(foco)) foco.focus();
        foco = null;
    }

    document.addEventListener('keydown', function (e) {
        if (!modal || modal.hidden) return;
        if (e.key === 'Escape' && !ocupado) { cerrar(); return; }
        if (e.key !== 'Tab') return;
        var items = Array.prototype.filter.call(modal.querySelectorAll('button, input'), function (b) { return !b.disabled; });
        if (!items.length) return;
        var primero = items[0], ultimo = items[items.length - 1];
        if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
        else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
    });

    window.AppMonografia = {
        generarActual: generarActual, leerVista: leerVista, abrir: abrir, cerrar: cerrar, construirPdf: construirPdf, nombreDeArchivo: nombreDeArchivo, escalaDelVisor: escalaDelVisor,
        escalas: ESCALAS, _resolverLocalizacion: resolverLocalizacion, _capturarPantalla: capturarPantalla
    };
})();
