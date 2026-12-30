/**
 * infografias_armadoras.js
 * Infografías PDF de las plantas armadoras: ficha técnica de la capa y botones «Ver infografía» y «Descargar PDF».
 *
 * Catálogo : datos/tablas/armadoras/infografias_indice.json   (lo genera tools/etl/indexar_infografias.py)
 * PDF      : datos/documentos/infografias_armadoras/<Marca>_ID<id_ue>.pdf
 * Capa     : datos/geo/empresas/armadoras_poligonos.geojson   (superficie, imagen satelital y vínculo de cada polígono)
 *
 * Se usa desde tres lugares:
 *   - el botón «Infografía» sobre el minimapa (v0.4.1): abrirSelector(), una lista con las plantas del catálogo, con Ver y Descargar
 *   - el popup de un polígono de planta armadora (escala Municipal): bloqueDePoligono(ids_ue)
 *   - la sección «Red de proveeduría» del visor institucional, al elegir un fabricante (OEM): listaDePlantas(grupo) y botones(id_ue)
 *
 * Si el catálogo no carga o una planta no tiene infografía, no se escribe nada en su lugar: el resto del visor sigue igual.
 */
(function () {
    'use strict';

    var RUTA_INDICE = 'datos/tablas/armadoras/infografias_indice.json';
    var RUTA_POLIGONOS = 'datos/geo/empresas/armadoras_poligonos.geojson';
    var PARTICULAS = { de: 1, del: 1, la: 1, las: 1, los: 1, y: 1 };

    var carpeta = '';
    var porUe = {};          // id_ue -> fila del catálogo
    var poligonos = {};      // fid_poligono -> propiedades del polígono
    var catalogo = [];
    var promesa = null;
    var modal = null;
    var foco = null;
    var selector = null;           // ventana del botón «Infografía»: elegir una planta y verla o descargarla
    var focoSelector = null;

    function esc(s) { return AppUtils.escapar(s); }

    function cargar() {
        if (promesa) return promesa;
        promesa = Promise.all([AppData.load(RUTA_INDICE), AppData.load(RUTA_POLIGONOS)]).then(function (r) {
            carpeta = r[0].carpeta;
            catalogo = r[0].infografias || [];
            catalogo.forEach(function (i) { porUe[i.id_ue] = i; });
            (r[1].features || []).forEach(function (f) { poligonos[f.properties.fid_poligono] = f.properties; });
            return true;
        }).catch(function (e) {
            console.warn('Infografías de armadoras no disponibles:', e);
            promesa = null;           // permite reintentar en la siguiente consulta
            return false;
        });
        return promesa;
    }

    function hayInfografia(idUe) { return !!porUe[idUe]; }

    function ruta(i) { return carpeta + '/' + encodeURIComponent(i.archivo); }

    // Dos plantas de la misma marca y municipio (Nissan en Aguascalientes) se distinguen por su ID, el mismo que lleva el PDF.
    function rotulo(i) { return i.titulo + ' · ID ' + i.id_ue; }

    function nombrePropio(texto) {
        return String(texto).toLowerCase().split(' ').map(function (p, k) {
            return k > 0 && PARTICULAS[p] ? p : p.charAt(0).toUpperCase() + p.slice(1);
        }).join(' ');
    }

    function botones(idUe) {
        var i = porUe[idUe];
        if (!i) return '';
        var que = esc(rotulo(i));
        return '<span class="infog-botones">' +
            '<button type="button" class="infog-btn infog-ver" data-infografia-ver="' + esc(i.id_ue) + '" aria-label="Ver infografía de ' + que + '">Ver infografía</button>' +
            '<a class="infog-btn infog-descargar" href="' + esc(ruta(i)) + '" download="' + esc(i.archivo) + '" aria-label="Descargar PDF de ' + que + '">Descargar PDF</a>' +
            '</span>';
    }

    function vinculo(p) {
        var e = p.enlace_estado || '';
        if (e.indexOf('PROBABLE_REVISAR') >= 0) return '<span class="infog-aviso">Por confirmar</span>';
        return e === 'SIN_UE_VINCULADA' ? null : '<span class="infog-ok">Verificado</span>';
    }

    /** Datos técnicos de la planta: ubicación (catálogo) y atributos de su polígono (capa), sin filas vacías. */
    function filasTecnicas(i) {
        var p = i.fid_poligono ? poligonos[i.fid_poligono] : null;
        var imagen = p ? [p.satelite, p.fecha_sat].filter(AppUtils.hayDato).join(' · ') : '';
        var ha = p ? AppUtils.numero(p.area_ha, { maximumFractionDigits: 1 }) : null;
        var pares = [
            ['Entidad', AppUtils.hayDato(i.entidad) ? esc(nombrePropio(i.entidad)) : null],
            ['Municipio', esc(i.municipio)],
            ['Superficie del polígono', ha === null ? null : esc(ha + ' ha')],
            ['Tipo de asentamiento', p ? esc(p.centro_tipo_norm) : null],
            ['Imagen satelital', esc(imagen)],
            ['Vínculo con la base', p ? vinculo(p) : null]
        ];
        return AppUtils.conDato(pares).map(function (par) {
            return '<div class="infog-dato"><span>' + par[0] + '</span><b>' + par[1] + '</b></div>';
        }).join('');
    }

    function ficha(i) {
        return '<div class="infog-ficha"><div class="infog-titulo">' + esc(rotulo(i)) + '</div>' +
            filasTecnicas(i) + botones(i.id_ue) + '</div>';
    }

    /** Renglones con botones para las plantas de un polígono; ids es el campo ids_ue del polígono («1862, 1864»). */
    function bloqueDePoligono(ids) {
        var plantas = String(ids === null || ids === undefined ? '' : ids).split(/[,;\s]+/).filter(hayInfografia);
        if (!plantas.length) return '';
        return '<div class="infog-bloque"><div class="infog-encabezado">' + (plantas.length > 1 ? 'Infografías de las plantas' : 'Infografía de la planta') + '</div>' +
            plantas.map(function (ue) {
                return '<div class="infog-fila"><span class="infog-nombre">' + esc(rotulo(porUe[ue])) + '</span>' + botones(ue) + '</div>';
            }).join('') + '</div>';
    }

    /** Fichas técnicas de las plantas del fabricante elegido (grupo = valor del filtro OEM); sin grupo, las de todas las plantas. */
    function listaDePlantas(grupo) {
        var plantas = catalogo.filter(function (i) { return !grupo || i.grupo_oem === grupo; });
        if (!plantas.length) return '';
        var titulo = grupo ? 'Infografías de las plantas de ' + esc(grupo) : 'Infografías de plantas armadoras';
        return '<details class="infog-lista"' + (grupo ? ' open' : '') + '><summary>' + titulo + ' (' + plantas.length + ')</summary>' +
            plantas.map(ficha).join('') + '</details>';
    }

    // ---- visor PDF -------------------------------------------------------------------------------------------------

    function crearModal() {
        var m = document.createElement('div');
        m.className = 'infog-modal';
        m.setAttribute('role', 'dialog');
        m.setAttribute('aria-modal', 'true');
        m.setAttribute('aria-labelledby', 'infog-modal-titulo');
        m.hidden = true;
        m.innerHTML =
            '<div class="infog-modal-caja">' +
            '<div class="infog-modal-barra">' +
            '<span id="infog-modal-titulo" class="infog-modal-titulo"></span>' +
            '<a class="infog-btn infog-descargar" data-infog="descargar" href="#">Descargar PDF</a>' +
            '<a class="infog-btn" data-infog="pestana" href="#" target="_blank" rel="noopener">Abrir en pestaña</a>' +
            '<button type="button" class="infog-btn infog-cerrar" data-infog="cerrar" aria-label="Cerrar">&times;</button>' +
            '</div>' +
            '<div class="infog-modal-cuerpo"></div>' +
            '</div>';
        m.addEventListener('click', function (e) { if (e.target === m) cerrar(); });
        m.querySelector('[data-infog="cerrar"]').addEventListener('click', cerrar);
        document.body.appendChild(m);
        return m;
    }

    function ver(idUe) {
        var i = porUe[idUe];
        if (!i) return;
        var origen = selector && !selector.hidden ? focoSelector : document.activeElement;   // desde la lista, el foco vuelve al botón del mapa
        cerrarSelector(true);
        if (!modal) modal = crearModal();
        var url = ruta(i);
        foco = origen;
        modal.querySelector('.infog-modal-titulo').textContent = rotulo(i);
        var bajar = modal.querySelector('[data-infog="descargar"]');
        bajar.href = url;
        bajar.setAttribute('download', i.archivo);
        modal.querySelector('[data-infog="pestana"]').href = url;
        // Primero se muestra la ventana y despues se inserta el PDF: un <object> creado dentro de un contenedor oculto puede quedar en blanco.
        modal.hidden = false;
        // <object> muestra el visor PDF del navegador y, si este no puede mostrarlo (p. ej. en un teléfono), el enlace de descarga.
        modal.querySelector('.infog-modal-cuerpo').innerHTML =
            '<object class="infog-pdf" data="' + esc(url) + '#navpanes=0&view=FitH" type="application/pdf" aria-label="Infografía de ' + esc(rotulo(i)) + '">' +
            '<p class="infog-sin-visor">Este navegador no puede mostrar el PDF aquí. <a href="' + esc(url) + '" download="' + esc(i.archivo) + '">Descargar PDF</a></p></object>';
        modal.querySelector('[data-infog="cerrar"]').focus();
    }

    function cerrar() {
        if (!modal || modal.hidden) return;
        modal.hidden = true;
        modal.querySelector('.infog-modal-cuerpo').innerHTML = '';     // detiene la descarga y libera el visor PDF
        if (foco && foco.focus && document.contains(foco)) foco.focus();
        foco = null;
    }

    // ---- selector de planta (botón «Infografía» sobre el minimapa) --------------------------------------------------

    function opcionesDePlantas() {
        var porMarca = {};
        catalogo.forEach(function (i) { (porMarca[i.marca] = porMarca[i.marca] || []).push(i); });
        return Object.keys(porMarca).sort().map(function (marca) {
            var plantas = porMarca[marca].slice().sort(function (a, b) { return a.titulo.localeCompare(b.titulo, 'es') || a.id_ue - b.id_ue; });
            return '<optgroup label="' + esc(marca) + '">' + plantas.map(function (i) {
                return '<option value="' + esc(i.id_ue) + '">' + esc(i.titulo + ' · ' + nombrePropio(i.entidad) + ' (ID ' + i.id_ue + ')') + '</option>';
            }).join('') + '</optgroup>';
        }).join('');
    }

    function crearSelector() {
        var m = document.createElement('div');
        m.className = 'infog-selector';
        m.id = 'infog-selector';
        m.setAttribute('role', 'dialog');
        m.setAttribute('aria-modal', 'true');
        m.setAttribute('aria-labelledby', 'infog-selector-titulo');
        m.hidden = true;
        m.innerHTML =
            '<div class="infog-modal-caja infog-selector-caja">' +
            '<div class="infog-modal-barra">' +
            '<span id="infog-selector-titulo" class="infog-modal-titulo infog-selector-titulo">Infografía de planta armadora</span>' +
            '<button type="button" class="infog-btn infog-selector-cerrar" data-infog="cerrar-selector" aria-label="Cerrar">&times;</button>' +
            '</div>' +
            '<div class="infog-selector-cuerpo">' +
            '<p class="infog-selector-ayuda">Elige una planta para ver su infografía en pantalla o descargarla en PDF. Las infografías también están en la escala Municipal: haz clic en el polígono de una planta.</p>' +
            '<label class="infog-selector-etiqueta" for="infog-selector-planta">Planta armadora</label>' +
            '<select id="infog-selector-planta" class="infog-selector-select"><option value="" selected disabled>-- Elige una planta --</option>' + opcionesDePlantas() + '</select>' +
            '<div class="infog-botones infog-selector-botones">' +
            '<button type="button" class="infog-btn infog-ver" id="infog-selector-ver" disabled>Ver infografía</button>' +
            '<a class="infog-btn infog-descargar infog-deshabilitado" id="infog-selector-descargar" href="#" aria-disabled="true" tabindex="-1">Descargar PDF</a>' +
            '</div>' +
            '</div>' +
            '</div>';
        m.addEventListener('click', function (e) { if (e.target === m) cerrarSelector(); });
        m.querySelector('[data-infog="cerrar-selector"]').addEventListener('click', function () { cerrarSelector(); });
        var sel = m.querySelector('#infog-selector-planta'), ver_ = m.querySelector('#infog-selector-ver'), bajar = m.querySelector('#infog-selector-descargar');
        sel.addEventListener('change', function () {
            var i = porUe[sel.value];
            ver_.disabled = !i;
            ver_.setAttribute('data-infografia-ver', i ? String(i.id_ue) : '');
            bajar.classList.toggle('infog-deshabilitado', !i);
            bajar.setAttribute('aria-disabled', i ? 'false' : 'true');
            bajar.tabIndex = i ? 0 : -1;
            if (i) { bajar.href = ruta(i); bajar.setAttribute('download', i.archivo); } else { bajar.href = '#'; bajar.removeAttribute('download'); }
        });
        bajar.addEventListener('click', function (e) { if (bajar.getAttribute('aria-disabled') === 'true') e.preventDefault(); });
        document.body.appendChild(m);
        return m;
    }

    var avisoEl = null, avisoT = null;
    function avisoFlotante(texto) {
        if (!avisoEl) { avisoEl = document.createElement('div'); avisoEl.className = 'infog-aviso-flotante'; avisoEl.setAttribute('role', 'status'); document.body.appendChild(avisoEl); }
        avisoEl.textContent = texto; avisoEl.hidden = false;
        clearTimeout(avisoT);
        avisoT = setTimeout(function () { avisoEl.hidden = true; }, 6000);
    }

    /** Abre la ventana para elegir una planta (31 en el catálogo). Devuelve una promesa: false si el catálogo no se pudo cargar. */
    function abrirSelector() {
        return cargar().then(function (ok) {
            if (!ok || !catalogo.length) { avisoFlotante('Las infografías no están disponibles ahora. Revisa la conexión e inténtalo de nuevo.'); return false; }
            if (!selector) selector = crearSelector();
            focoSelector = document.activeElement;
            selector.hidden = false;
            selector.querySelector('#infog-selector-planta').focus();
            return true;
        });
    }

    function cerrarSelector(sinFoco) {
        if (!selector || selector.hidden) return;
        selector.hidden = true;
        if (sinFoco !== true && focoSelector && focoSelector.focus && document.contains(focoSelector)) focoSelector.focus();
        focoSelector = null;
    }

    document.addEventListener('click', function (e) {
        var b = e.target.closest ? e.target.closest('[data-infografia-ver]') : null;
        if (!b) return;
        e.preventDefault();
        ver(b.getAttribute('data-infografia-ver'));
    });

    document.addEventListener('keydown', function (e) {
        if (selector && !selector.hidden && (!modal || modal.hidden)) {
            if (e.key === 'Escape') { cerrarSelector(); return; }
            if (e.key !== 'Tab') return;
            var xs = Array.prototype.filter.call(selector.querySelectorAll('select, button, a[href]'), function (n) { return !n.disabled && n.getAttribute('aria-disabled') !== 'true'; });
            if (!xs.length) return;
            var p0 = xs[0], u0 = xs[xs.length - 1];
            if (e.shiftKey && document.activeElement === p0) { e.preventDefault(); u0.focus(); }
            else if (!e.shiftKey && document.activeElement === u0) { e.preventDefault(); p0.focus(); }
            return;
        }
        if (!modal || modal.hidden) return;
        if (e.key === 'Escape') { cerrar(); return; }
        if (e.key !== 'Tab') return;
        var items = Array.prototype.slice.call(modal.querySelectorAll('a[href], button'));
        var primero = items[0], ultimo = items[items.length - 1];
        if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
        else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
    });

    window.InfografiasArmadoras = {
        cargar: cargar, hayInfografia: hayInfografia, botones: botones, bloqueDePoligono: bloqueDePoligono,
        listaDePlantas: listaDePlantas, ver: ver, cerrar: cerrar, abrirSelector: abrirSelector, cerrarSelector: cerrarSelector,
        titulo: function (idUe) { return porUe[idUe] ? rotulo(porUe[idUe]) : ''; }
    };
})();
