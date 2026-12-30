/**
 * indicadores.js
 * Sección «Indicadores» del login institucional: el visor «Desenvolvimiento y articulación de los núcleos dinámicos de México»
 * (industria automotriz y SEIT) dentro de un marco, sin modificar su código.
 *
 * Página  : visor/tableros/nucleos/index.html   (autónoma: dash-runtime.js, vz-*.js y d3 locales)
 * Datos   : datos/tablas/nucleos/*.json         (12 conjuntos {rows, meta})
 * Botón   : #nav-indicadores en la barra superior (index.html), con la clase .auth-hidden: checkAuthUI (auth.js) lo muestra solo con sesión
 * Entrada : showSection('indicadores') (escala_global.js) exige sesión y llama a AppIndicadores.iniciar()
 *
 * El marco se llena la primera vez que se abre la sección y ahí se queda (los filtros del visor viven en el hash de su propia URL).
 */
(function () {
    'use strict';

    var estado = { cargado: false };

    function marco() {
        return document.getElementById('indicadores-marco');
    }

    /** Pone la dirección del visor en el marco la primera vez; las siguientes no hace nada. */
    function iniciar() {
        var f = marco();
        if (!f || estado.cargado) return;
        estado.cargado = true;
        f.src = f.getAttribute('data-src');
    }

    window.AppIndicadores = { iniciar: iniciar, estado: estado };
})();
