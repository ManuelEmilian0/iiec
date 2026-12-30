/**
 * infografias_armadoras.js
 * Infografías PDF de las plantas armadoras: ficha técnica de la capa y botones «Ver infografía» y «Descargar PDF».
 *
 * Catálogo : datos/tablas/armadoras/infografias_indice.json   (lo genera tools/etl/indexar_infografias.py)
 * PDF      : datos/documentos/infografias_armadoras/<Marca>_ID<id_ue>.pdf
 * Capa     : datos/geo/empresas/armadoras_poligonos.geojson   (superficie, imagen satelital y vínculo de cada polígono)
 *
 * Se usa desde dos lugares:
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
    var geometriaPoligonos = {}; // fid_poligono -> geometría del polígono
    var catalogo = [];
    var promesa = null;
    var modal = null;
    var foco = null;

    function esc(s) { return AppUtils.escapar(s); }

    function cargar() {
        if (promesa) return promesa;
        promesa = Promise.all([AppData.load(RUTA_INDICE), AppData.load(RUTA_POLIGONOS)]).then(function (r) {
            carpeta = r[0].carpeta;
            catalogo = r[0].infografias || [];
            catalogo.forEach(function (i) { porUe[i.id_ue] = i; });
            (r[1].features || []).forEach(function (f) {
                poligonos[f.properties.fid_poligono] = f.properties;
                geometriaPoligonos[f.properties.fid_poligono] = f.geometry;
            });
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

    function normalizarNombre(texto) {
        return String(texto || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '')
            .toUpperCase().replace(/[^A-Z0-9]+/g, ' ').trim();
    }

    /** Bloque para el popup de una armadora dibujada a escala Nacional.
     *  Une el punto con el catálogo por marca y municipio; si el municipio no
     *  coincide exactamente, usa entidad como respaldo y conserva todas las
     *  plantas coincidentes (por ejemplo, los dos sitios Nissan de Aguascalientes). */
    function centroideGeometria(geometria) {
        var coordenadas = [];
        function recorrer(valor) {
            if (!Array.isArray(valor)) return;
            if (valor.length >= 2 && typeof valor[0] === 'number' && typeof valor[1] === 'number') {
                coordenadas.push(valor);
                return;
            }
            valor.forEach(recorrer);
        }
        recorrer(geometria && geometria.coordinates);
        if (!coordenadas.length) return null;
        var sumaLon = 0, sumaLat = 0;
        coordenadas.forEach(function (punto) {
            sumaLon += punto[0];
            sumaLat += punto[1];
        });
        return [sumaLon / coordenadas.length, sumaLat / coordenadas.length];
    }

    function bloqueDeArmadora(p, geometriaPunto) {
        p = p || {};
        var marca = normalizarNombre(p.Empresa || p.NOMBRE || p.Nombre || p.marca);
        var municipio = normalizarNombre(p.Municipio || p.municipio);
        var entidad = normalizarNombre(p.Estado || p.ESTADO || p.entidad);
        if (!marca) return '';

        var marcasEquivalentes = { 'VOLSWAGEN': 'VOLKSWAGEN', 'VOLKSWAGEN': 'VOLKSWAGEN' };
        marca = marcasEquivalentes[marca] || marca;
        var plantas = catalogo.filter(function (i) {
            var marcaCatalogo = marcasEquivalentes[normalizarNombre(i.marca)] || normalizarNombre(i.marca);
            return marcaCatalogo === marca;
        });
        if (!plantas.length) return '';

        var exactas = municipio ? plantas.filter(function (i) {
            return normalizarNombre(i.municipio) === municipio;
        }) : [];
        if (exactas.length) plantas = exactas;
        else if (entidad) {
            var deEntidad = plantas.filter(function (i) {
                return normalizarNombre(i.entidad) === entidad;
            });
            if (deEntidad.length) plantas = deEntidad;
        }

        if (plantas.length > 1 && geometriaPunto && geometriaPunto.type === 'Point') {
            var punto = geometriaPunto.coordinates;
            var menorDistancia = Infinity;
            var plantaMasCercana = null;
            plantas.forEach(function (i) {
                var centroide = i.fid_poligono ? centroideGeometria(geometriaPoligonos[i.fid_poligono]) : null;
                if (!centroide) return;
                var distancia = Math.pow(punto[0] - centroide[0], 2) + Math.pow(punto[1] - centroide[1], 2);
                if (distancia < menorDistancia) {
                    menorDistancia = distancia;
                    plantaMasCercana = i;
                }
            });
            if (plantaMasCercana) plantas = [plantaMasCercana];
        }

        if (!plantas.length) return '';
        return '<div class="infog-bloque"><div class="infog-encabezado">' + (plantas.length > 1 ? 'Infografías de las plantas' : 'Infografía de la planta') + '</div>' +
            plantas.map(function (i) {
                return '<div class="infog-fila"><span class="infog-nombre">' + esc(rotulo(i)) + '</span>' + botones(i.id_ue) + '</div>';
            }).join('') + '</div>';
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
        if (!modal) modal = crearModal();
        var url = ruta(i);
        foco = document.activeElement;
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

    document.addEventListener('click', function (e) {
        var b = e.target.closest ? e.target.closest('[data-infografia-ver]') : null;
        if (!b) return;
        e.preventDefault();
        ver(b.getAttribute('data-infografia-ver'));
    });

    document.addEventListener('keydown', function (e) {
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
        bloqueDeArmadora: bloqueDeArmadora, listaDePlantas: listaDePlantas, ver: ver, cerrar: cerrar,
        titulo: function (idUe) { return porUe[idUe] ? rotulo(porUe[idUe]) : ''; }
    };
})();
