/**
 * manual_operativo.js
 * Manual operativo guiado: oscurece la pantalla, deja encendido solo el componente que se explica y cada clic pasa al siguiente paso.
 * Un botón «Omitir manual», igual al «Entendido» de la guía rápida (onboarding.js), lo cierra en cualquier momento.
 *
 * Dos rutas:
 *   monografia  : cómo generar la monografía en PDF con la vista actual (monografia.js)
 *   infografia  : cómo ver y descargar la infografía de una planta armadora (infografias_armadoras.js)
 * Los dos botones que explican (Monografía e Infografía) están sobre el minimapa: #mapa-btn-monografia y #mapa-btn-infografia.
 * Sin ruta, el manual empieza preguntando cuál de las dos.
 *
 * Teclado: clic en cualquier parte, el botón «Siguiente» o → avanzan; ← retrocede; Esc omite.
 * API: window.ManualOperativo = { iniciar(ruta), cerrar(), activo(), rutas }
 */
(function () {
    'use strict';

    var RELLENO = 8;                 // aire alrededor del componente encendido
    var estado = null;               // { ruta, paso, capa, foco, tarjeta, omitir, retorno, onResize }

    function $(sel) { return document.querySelector(sel); }
    function pausa(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
    function visible(el) { return !!el && el.offsetParent !== null && el.getBoundingClientRect().width > 0; }

    function elem(tag, clase, texto) {
        var e = document.createElement(tag);
        if (clase) e.className = clase;
        if (texto !== undefined) e.textContent = texto;
        return e;
    }

    // ---- preparar la pantalla para cada paso ----------------------------------------------------------------------

    function irAlMapa() {
        if (typeof showSection === 'function') showSection('inicio');
    }

    function abrirPanel() {
        irAlMapa();
        var p = document.getElementById('left-sidebar-container'), t = document.getElementById('sidebar-toggle-tab');
        if (p && t && p.classList.contains('hidden-panel')) { t.click(); return pausa(700); }
        return Promise.resolve();
    }

    function entrarAMunicipal() {
        return abrirPanel().then(function () {
            if (typeof loadLayer === 'function' && window.currentScaleType !== 'municipio') loadLayer('municipio');
            return new Promise(function (resolve) {
                var t0 = Date.now();
                (function revisa() {
                    if ($('#municipal-estado-select') || Date.now() - t0 > 8000) return resolve();
                    setTimeout(revisa, 150);
                })();
            });
        });
    }

    /** Región central del mapa, a la derecha del panel lateral: el mapa ocupa toda la pantalla y un foco de ese tamaño no oscurecería nada. */
    function regionDelMapa() {
        var panel = document.getElementById('left-sidebar-container');
        var izq = panel && !panel.classList.contains('hidden-panel') ? panel.getBoundingClientRect().right + 40 : 60;
        var arriba = (document.getElementById('nav-bar') ? document.getElementById('nav-bar').offsetHeight : 40) + 70;
        return { left: izq, top: arriba, width: Math.max(160, window.innerWidth - izq - 90), height: Math.max(120, window.innerHeight - arriba - 110) };
    }

    // ---- rutas -----------------------------------------------------------------------------------------------------
    // objetivo: selector (o lista: el primero visible) | rect(): región a medida | null: tarjeta al centro, sin foco.
    // lado: dónde se prefiere la tarjeta respecto del foco ('derecha', 'izquierda', 'abajo', 'arriba', 'dentro').

    var RUTAS = {
        monografia: {
            titulo: 'Manual operativo · Monografía',
            pasos: [
                { objetivo: '#mapa-btn-monografia', lado: 'izquierda', preparar: irAlMapa, titulo: 'Empieza aquí',
                    texto: 'El botón Monografía, sobre el minimapa, genera un PDF de una hoja con lo que tienes elegido en el visor, sin volver a preguntarte. Primero deja el mapa como lo quieres ver; los pasos siguientes te dicen cómo.' },
                { objetivo: '#scale-box', lado: 'derecha', preparar: abrirPanel, titulo: 'Paso 1 · Escala',
                    texto: 'Elige la escala: Nacional, Estatal, Zona metropolitana o Municipal. La monografía toma la escala que esté activa.' },
                { objetivo: '#filter-container-box', lado: 'derecha', titulo: 'Paso 2 · Ubicación, tipo de análisis y filtros',
                    texto: 'Elige la ubicación geográfica, el tipo de análisis y los filtros que pida (grupo, subsector, municipio, índice…). Todo lo que quede elegido aquí va al PDF tal cual; lo que dejes sin elegir no se aplica.' },
                { rect: regionDelMapa, lado: 'dentro', titulo: 'La captura',
                    texto: 'La monografía captura la pantalla completa tal como esté: mapa, panel y gráficas. Si quieres un encuadre distinto, muévelo antes de generarla; el panel lateral se abre solo si estaba plegado.' },
                { objetivo: ['#legend-overlay', '#left-sidebar-container'], lado: 'derecha', titulo: 'Simbología y localización',
                    texto: 'La simbología activa va en una franja del PDF, junto a un mapa de México con la entidad federativa resaltada.' },
                { objetivo: '#mapa-btn-monografia', lado: 'izquierda', titulo: 'Paso 3 · Genera el PDF',
                    texto: 'Pulsa Monografía y se descarga el PDF: título, escala, filtros, fecha, captura, simbología, localización y fuentes en APA 7. Si todavía no has elegido la ubicación, se abre un cuestionario corto que te la pide.',
                    cta: { texto: 'Generar con la vista actual', accion: function () { if (window.AppMonografia) window.AppMonografia.generarActual(); } } }
            ]
        },
        infografia: {
            titulo: 'Manual operativo · Infografía',
            pasos: [
                { objetivo: '#mapa-btn-infografia', lado: 'izquierda', preparar: irAlMapa, titulo: 'Botón Infografía',
                    texto: 'El botón Infografía, sobre el minimapa, abre la lista de las plantas armadoras: eliges una y puedes verla en pantalla o descargar su PDF.',
                    cta: { texto: 'Abrir la lista de plantas', accion: function () { if (window.InfografiasArmadoras) window.InfografiasArmadoras.abrirSelector(); } } },
                { objetivo: '#btn-municipio', lado: 'derecha', preparar: abrirPanel, titulo: 'También en la escala Municipal',
                    texto: 'Las plantas también se consultan en la escala Municipal, sobre su polígono. El manual la abre por ti para mostrarte el camino.' },
                { objetivo: '#municipal-estado-select', lado: 'derecha', preparar: entrarAMunicipal, titulo: 'Elige la entidad',
                    texto: 'Elige una entidad con plantas armadoras (por ejemplo Puebla o Aguascalientes). En el mapa aparecen los polígonos de las plantas.' },
                { rect: regionDelMapa, lado: 'dentro', titulo: 'Haz clic en un polígono',
                    texto: 'Cada polígono cian es una planta armadora. Al hacer clic, la ventana muestra su ficha técnica y dos botones: «Ver infografía» y «Descargar PDF».' },
                { objetivo: ['#legend-overlay', '#left-sidebar-container'], lado: 'derecha', titulo: 'Capa de plantas en la simbología',
                    texto: 'Desde la simbología puedes encender o apagar los polígonos de las plantas si te estorban en el mapa.' },
                { objetivo: '.nav-button.auth-hidden', lado: 'abajo', titulo: 'También por fabricante (OEM)',
                    texto: 'Con la sesión iniciada, en Institucional › Red de proveeduría puedes elegir un fabricante (OEM): aparecen las fichas de todas sus plantas con los mismos botones.' },
                { objetivo: '#mapa-btn-monografia', lado: 'izquierda', titulo: '¿Y la monografía?',
                    texto: 'La infografía es el PDF de UNA planta. Para un PDF de lo que estás viendo (escala, ubicación y análisis), usa el botón Monografía, junto a Infografía.',
                    cta: { texto: 'Ver el manual de la monografía', accion: function () { iniciar('monografia'); } } }
            ]
        }
    };

    // ---- dibujo ----------------------------------------------------------------------------------------------------

    function crear() {
        var capa = elem('div', 'manual-capa');
        capa.setAttribute('role', 'dialog');
        capa.setAttribute('aria-modal', 'true');
        capa.setAttribute('aria-label', 'Manual operativo');
        var foco = elem('div', 'manual-foco');
        foco.setAttribute('aria-hidden', 'true');
        var tarjeta = elem('div', 'manual-tarjeta');
        var omitir = elem('button', 'manual-omitir', 'Omitir manual');
        omitir.type = 'button'; omitir.id = 'manual-omitir';
        omitir.addEventListener('click', function (e) { e.stopPropagation(); cerrar(); });
        capa.appendChild(foco); capa.appendChild(tarjeta);
        capa.addEventListener('click', function () { if (estado && !estado.ocupado) siguiente(); });
        document.body.appendChild(capa);
        document.body.appendChild(omitir);
        return { capa: capa, foco: foco, tarjeta: tarjeta, omitir: omitir };
    }

    function resolver(paso) {
        if (paso.rect) { var r = paso.rect(); return { left: r.left, top: r.top, width: r.width, height: r.height, el: null }; }
        if (!paso.objetivo) return null;
        var lista = Array.isArray(paso.objetivo) ? paso.objetivo : [paso.objetivo], el = null;
        for (var i = 0; i < lista.length && !el; i++) { var c = $(lista[i]); if (visible(c)) el = c; }
        if (!el) return null;
        if (el.scrollIntoView) { try { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); } catch (e) { /* sin desplazamiento */ } }
        var r2 = el.getBoundingClientRect();
        return { left: r2.left, top: r2.top, width: r2.width, height: r2.height, el: el };
    }

    function colocar() {
        if (!estado || !estado.vista) return;
        var vw = window.innerWidth, vh = window.innerHeight;
        var paso = estado.vista.paso, t = resolver(paso), foco = estado.foco, tj = estado.tarjeta;
        if (t) {
            foco.style.display = 'block';
            foco.style.left = Math.max(0, t.left - RELLENO) + 'px';
            foco.style.top = Math.max(0, t.top - RELLENO) + 'px';
            foco.style.width = Math.min(vw, t.width + 2 * RELLENO) + 'px';
            foco.style.height = Math.min(vh, t.height + 2 * RELLENO) + 'px';
            foco.classList.remove('manual-foco-sin');
        } else {
            foco.style.display = 'block';
            foco.style.left = '50%'; foco.style.top = '50%'; foco.style.width = '0px'; foco.style.height = '0px';
            foco.classList.add('manual-foco-sin');
        }
        var w = tj.offsetWidth, h = tj.offsetHeight, x, y, m = 14, g = 18;
        if (!t) { x = (vw - w) / 2; y = (vh - h) / 2; }
        else {
            var orden = { derecha: ['derecha', 'izquierda', 'abajo', 'arriba'], izquierda: ['izquierda', 'derecha', 'abajo', 'arriba'],
                abajo: ['abajo', 'arriba', 'derecha', 'izquierda'], arriba: ['arriba', 'abajo', 'derecha', 'izquierda'],
                dentro: ['dentro'] }[paso.lado || 'derecha'];
            var fx = t.left - RELLENO, fy = t.top - RELLENO, fw = t.width + 2 * RELLENO, fh = t.height + 2 * RELLENO, puesto = false;
            for (var i = 0; i < orden.length && !puesto; i++) {
                var lado = orden[i];
                if (lado === 'derecha' && fx + fw + g + w <= vw - m) { x = fx + fw + g; y = fy; puesto = true; }
                else if (lado === 'izquierda' && fx - g - w >= m) { x = fx - g - w; y = fy; puesto = true; }
                else if (lado === 'abajo' && fy + fh + g + h <= vh - 60) { x = fx; y = fy + fh + g; puesto = true; }
                else if (lado === 'arriba' && fy - g - h >= m) { x = fx; y = fy - g - h; puesto = true; }
                else if (lado === 'dentro') { x = fx + (fw - w) / 2; y = fy + (fh - h) / 2; puesto = true; }
            }
            if (!puesto) { x = fx + (fw - w) / 2; y = fy + (fh - h) / 2; }
        }
        tj.style.left = Math.round(Math.min(Math.max(m, x), vw - w - m)) + 'px';
        tj.style.top = Math.round(Math.min(Math.max(m, y), vh - h - 60)) + 'px';
    }

    function pintarTarjeta(vista) {
        var tj = estado.tarjeta;
        tj.textContent = '';
        var cab = elem('div', 'manual-cab', vista.ruta.titulo);
        var n = elem('div', 'manual-n', vista.total ? 'Paso ' + (vista.indice + 1) + ' de ' + vista.total : 'Elige una ruta');
        var h = elem('h3', 'manual-titulo', vista.paso.titulo);
        h.id = 'manual-titulo';
        var p = elem('p', 'manual-texto', vista.paso.texto);
        tj.appendChild(cab); tj.appendChild(n); tj.appendChild(h); tj.appendChild(p);
        if (vista.paso.opciones) {
            var lista = elem('div', 'manual-rutas');
            vista.paso.opciones.forEach(function (o) {
                var b = elem('button', 'manual-ruta', o.texto);
                b.type = 'button'; b.setAttribute('data-ruta', o.ruta);
                b.addEventListener('click', function (e) { e.stopPropagation(); iniciar(o.ruta); });
                lista.appendChild(b);
            });
            tj.appendChild(lista);
        } else {
            var pie = elem('div', 'manual-pie');
            if (vista.indice > 0) {
                var atras = elem('button', 'manual-sec', '‹ Atrás'); atras.type = 'button'; atras.id = 'manual-atras';
                atras.addEventListener('click', function (e) { e.stopPropagation(); anterior(); });
                pie.appendChild(atras);
            }
            pie.appendChild(elem('span', 'manual-espacio'));
            if (vista.paso.cta) {
                var cta = elem('button', 'manual-cta', vista.paso.cta.texto); cta.type = 'button'; cta.id = 'manual-cta';
                cta.addEventListener('click', function (e) { e.stopPropagation(); var f = vista.paso.cta.accion; cerrar(true); f(); });
                pie.appendChild(cta);
            }
            var sig = elem('button', 'manual-sig', vista.indice === vista.total - 1 ? 'Terminar' : 'Siguiente ›');
            sig.type = 'button'; sig.id = 'manual-sig';
            sig.addEventListener('click', function (e) { e.stopPropagation(); siguiente(); });
            pie.appendChild(sig);
            tj.appendChild(pie);
            tj.appendChild(elem('div', 'manual-pista', 'Haz clic en cualquier parte para continuar'));
        }
    }

    function mostrar(indice) {
        var ruta = estado.ruta;
        var pasos = ruta.pasos;
        var paso = pasos[indice];
        estado.ocupado = true;
        estado.tarjeta.classList.add('manual-oculta');
        Promise.resolve(paso.preparar ? paso.preparar() : null).then(function () {
            if (!estado) return;
            estado.paso = indice;
            estado.vista = { ruta: ruta, paso: paso, indice: indice, total: pasos.length };
            pintarTarjeta(estado.vista);
            estado.tarjeta.classList.remove('manual-oculta');
            estado.ocupado = false;
            colocar();
            var s = $('#manual-sig') || $('.manual-ruta');
            if (s && s.focus) s.focus({ preventScroll: true });
        });
    }

    function siguiente() {
        if (!estado || !estado.ruta || estado.ocupado) return;
        if (!estado.ruta.pasos || estado.paso >= estado.ruta.pasos.length - 1) { cerrar(); return; }
        mostrar(estado.paso + 1);
    }

    function anterior() {
        if (!estado || estado.ocupado || estado.paso <= 0) return;
        mostrar(estado.paso - 1);
    }

    function iniciar(ruta) {
        // Al pasar de la pantalla de rutas a una ruta el botón pulsado desaparece: el foco debe volver a donde estaba al abrir el manual.
        var retorno = estado ? estado.retorno : document.activeElement;
        if (estado) cerrar(true);
        if (window.AppMonografia) window.AppMonografia.cerrar(true);
        estado = { retorno: retorno, paso: 0, ocupado: false, vista: null };
        var partes = crear();
        estado.capa = partes.capa; estado.foco = partes.foco; estado.tarjeta = partes.tarjeta; estado.omitir = partes.omitir;
        document.body.classList.add('manual-activo');
        estado.onResize = function () { colocar(); };
        window.addEventListener('resize', estado.onResize);
        irAlMapa();
        if (ruta && RUTAS[ruta]) {
            estado.ruta = RUTAS[ruta];
            mostrar(0);
        } else {
            estado.ruta = {
                titulo: 'Manual operativo',
                pasos: [{
                    titulo: '¿Qué quieres aprender?', texto: 'Elige una ruta. El manual oscurece la pantalla y te va mostrando, componente por componente, cómo hacerlo.',
                    opciones: [{ ruta: 'monografia', texto: 'Generar una monografía (PDF de una hoja)' }, { ruta: 'infografia', texto: 'Ver y descargar la infografía de una planta' }]
                }]
            };
            estado.paso = 0;
            estado.vista = { ruta: estado.ruta, paso: estado.ruta.pasos[0], indice: 0, total: 0 };
            pintarTarjeta(estado.vista);
            colocar();
            var primero = $('.manual-ruta');
            if (primero) primero.focus({ preventScroll: true });
        }
    }

    function cerrar(sinFoco) {
        if (!estado) return;
        window.removeEventListener('resize', estado.onResize);
        [estado.capa, estado.omitir].forEach(function (e) { if (e && e.parentNode) e.parentNode.removeChild(e); });
        document.body.classList.remove('manual-activo');
        var r = estado.retorno;
        estado = null;
        if (sinFoco !== true && r && r.focus && document.contains(r)) r.focus();
    }

    document.addEventListener('keydown', function (e) {
        if (!estado) return;
        if (e.key === 'Escape') { e.preventDefault(); cerrar(); }
        else if (e.key === 'ArrowRight') { e.preventDefault(); siguiente(); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); anterior(); }
        else if (e.key === 'Tab') {
            var items = Array.prototype.slice.call(document.querySelectorAll('.manual-tarjeta button, .manual-omitir'));
            if (!items.length) return;
            var primero = items[0], ultimo = items[items.length - 1];
            if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
            else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
        }
    });

    window.ManualOperativo = { iniciar: iniciar, cerrar: cerrar, activo: function () { return !!estado; }, rutas: RUTAS };
})();
