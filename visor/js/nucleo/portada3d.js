/**
 * portada3d.js
 * Portada del visor: México en 3D con su límite nacional «encendido» y los insumos que importa y exporta.
 *
 * Datos (ninguna cifra se escribe a mano):
 *   - Contorno: datos/geo/limites/nacional/Contorno_nacional_simplificado.geojson (tools/etl/generar_contorno_nacional.py).
 *   - Flujos:   datos/geo/flujos/mundial.geojson, los de México como origen (exporta) o destino (importa).
 *               Valor en millones de dólares (MDD); Año 2022; Fuente citada por la escala Mundial del visor: OCDE (2026).
 *
 * Los socios comerciales se colocan por REGIÓN (América del Norte al norte, Europa al este, Asia-Pacífico al oeste),
 * no por distancia: es un esquema, y la portada lo dice. Cada arco sale del punto del contorno que mira hacia su socio.
 *
 * three.js r128 (CDN, fijado). Sin WebGL, sin la librería o sin datos devuelve false y el index.html cae a la portada
 * de partículas de antes.
 */
window.Portada3D = (function () {
    var RUTA_CONTORNO = 'datos/geo/limites/nacional/Contorno_nacional_simplificado.geojson';
    var RUTA_FLUJOS = 'datos/geo/flujos/mundial.geojson';
    var LON0 = -102.5, LAT0 = 23.4;
    var COS0 = Math.cos(LAT0 * Math.PI / 180);
    var ALTO_PLACA = 0.9;
    var CYAN = 0x00e5ff, ORO = 0xf5b82e;
    var NOMBRES = { USA: 'EE. UU.', CANADA: 'Canadá', CHINA: 'China', ALEMANIA: 'Alemania', JAPON: 'Japón', KOREA: 'Corea',
                    TAIWAN: 'Taiwán', VIETNAM: 'Vietnam', INDIA: 'India', INDONESIA: 'Indonesia', IRLANDA: 'Irlanda',
                    ITALIA: 'Italia', MALASIA: 'Malasia', TAILANDIA: 'Tailandia' };
    // Región de cada socio (continente; no es un dato del archivo). Un socio que no esté aquí no se dibuja.
    var REGION = { USA: 'N', CANADA: 'N', ALEMANIA: 'E', IRLANDA: 'E', ITALIA: 'E', CHINA: 'A', JAPON: 'A', KOREA: 'A',
                   TAIWAN: 'A', VIETNAM: 'A', INDIA: 'A', INDONESIA: 'A', MALASIA: 'A', TAILANDIA: 'A' };
    var SECTOR = { N: [-14, 14], E: [52, 100], A: [-100, -55] };       // azimut en grados desde el norte, sentido horario
    var TOP = 5;

    var est = null;           // { renderer, escena, camara, mundo, raf, ... }

    function sinAcentos(t) { return String(t).normalize('NFD').replace(/[̀-ͯ]/g, '').toUpperCase().trim(); }
    function nombreVisible(c) { return NOMBRES[sinAcentos(c)] || c; }
    function mdd(v) { return Math.round(v).toLocaleString('es-MX'); }
    function plano(lon, lat) { return new THREE.Vector3((lon - LON0) * COS0, 0, -(lat - LAT0)); }

    function webglDisponible() {
        try {
            var c = document.createElement('canvas');
            return !!(window.WebGLRenderingContext && (c.getContext('webgl') || c.getContext('experimental-webgl')));
        } catch (e) { return false; }
    }

    // ---------------------------------------------------------------- datos
    function agregarFlujos(features) {
        var exporta = {}, importa = {}, anio = null, nExp = 0, nImp = 0, totExp = 0, totImp = 0;
        features.forEach(function (f) {
            var p = f.properties, o = sinAcentos(p.Pais_Orige), d = sinAcentos(p.Pais_Desti), v = Number(p.Valor);
            if (!isFinite(v)) return;
            var anioF = p['Año'] !== undefined ? p['Año'] : p['Año'];
            if (o === 'MEXICO' && d !== 'MEXICO') { exporta[d] = (exporta[d] || 0) + v; totExp += v; if (anioF) anio = anioF; }
            else if (d === 'MEXICO' && o !== 'MEXICO') { importa[o] = (importa[o] || 0) + v; totImp += v; if (anioF) anio = anioF; }
        });
        nExp = Object.keys(exporta).length; nImp = Object.keys(importa).length;
        return { exporta: exporta, importa: importa, anio: anio, nExp: nExp, nImp: nImp, totExp: totExp, totImp: totImp };
    }

    function principales(mapa) {
        return Object.keys(mapa).map(function (k) { return { socio: k, valor: mapa[k] }; })
            .sort(function (a, b) { return b.valor - a.valor; }).slice(0, TOP);
    }

    // ---------------------------------------------------------------- geometría
    function texturaBrillo() {
        var c = document.createElement('canvas'); c.width = c.height = 64;
        var g = c.getContext('2d'), grad = g.createRadialGradient(32, 32, 0, 32, 32, 32);
        grad.addColorStop(0, 'rgba(255,255,255,1)'); grad.addColorStop(0.3, 'rgba(255,255,255,0.55)'); grad.addColorStop(1, 'rgba(255,255,255,0)');
        g.fillStyle = grad; g.fillRect(0, 0, 64, 64);
        return new THREE.CanvasTexture(c);
    }

    function remuestrear(puntos, paso) {
        var salida = [];
        for (var i = 0; i < puntos.length; i++) {
            var a = puntos[i], b = puntos[(i + 1) % puntos.length], largo = a.distanceTo(b), n = Math.max(1, Math.round(largo / paso));
            for (var k = 0; k < n; k++) salida.push(a.clone().lerp(b, k / n));
        }
        return salida;
    }

    function construirMexico(geo, brillo) {
        var grupo = new THREE.Group(), anillos = [];
        var polis = geo.features[0].geometry.coordinates;
        polis.forEach(function (poli) {
            var ring = poli[0].map(function (c) { return plano(c[0], c[1]); });
            if (ring.length > 1 && ring[0].equals(ring[ring.length - 1])) ring.pop();
            anillos.push(ring);
            var forma = new THREE.Shape(ring.map(function (v) { return new THREE.Vector2(v.x, -v.z); }));
            var geom = new THREE.ExtrudeGeometry(forma, { depth: ALTO_PLACA, bevelEnabled: false });
            geom.rotateX(-Math.PI / 2);
            grupo.add(new THREE.Mesh(geom, [
                new THREE.MeshBasicMaterial({ color: 0x0d4a78, transparent: true, opacity: 0.55, side: THREE.DoubleSide, depthWrite: false }),
                new THREE.MeshBasicMaterial({ color: 0x00a6c8, transparent: true, opacity: 0.4, side: THREE.DoubleSide, depthWrite: false })
            ]));
            var arriba = ring.map(function (v) { return new THREE.Vector3(v.x, ALTO_PLACA + 0.02, v.z); });
            var abajo = ring.map(function (v) { return new THREE.Vector3(v.x, 0.02, v.z); });
            var lineaArriba = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(arriba),
                new THREE.LineBasicMaterial({ color: CYAN, transparent: true, opacity: 1, blending: THREE.AdditiveBlending }));
            lineaArriba.userData.contorno = true;
            grupo.add(lineaArriba);
            grupo.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(abajo),
                new THREE.LineBasicMaterial({ color: 0x0277bd, transparent: true, opacity: 0.7, blending: THREE.AdditiveBlending })));
            var puntos = new THREE.Points(new THREE.BufferGeometry().setFromPoints(remuestrear(arriba, 0.4)),
                new THREE.PointsMaterial({ size: 0.5, map: brillo, color: 0x7ff3ff, transparent: true, opacity: 0.85, depthWrite: false, blending: THREE.AdditiveBlending }));
            puntos.userData.contorno = true;
            grupo.add(puntos);
        });
        var principal = anillos.reduce(function (a, b) { return b.length > a.length ? b : a; }, anillos[0]);
        return { grupo: grupo, anillo: principal };
    }

    // Punto del contorno que más "mira" hacia la dirección dada: de ahí sale el arco.
    function puntoDeSalida(anillo, dir) {
        var mejor = anillo[0], max = -Infinity;
        anillo.forEach(function (v) { var s = v.x * dir.x + v.z * dir.z; if (s > max) { max = s; mejor = v; } });
        return new THREE.Vector3(mejor.x, ALTO_PLACA, mejor.z);
    }

    function etiqueta(nombre, exp, imp) {
        var c = document.createElement('canvas'); c.width = 320; c.height = 128;
        var g = c.getContext('2d');
        g.font = '700 34px "Noto Sans", Arial, sans-serif'; g.textAlign = 'center'; g.shadowColor = 'rgba(0,0,0,0.9)'; g.shadowBlur = 6;
        g.fillStyle = '#ffffff'; g.fillText(nombre, 160, 40);
        g.font = '600 26px "Noto Sans", Arial, sans-serif';
        var y = 74;
        if (exp) { g.fillStyle = '#00e5ff'; g.fillText('↑ ' + mdd(exp) + ' MDD', 160, y); y += 32; }
        if (imp) { g.fillStyle = '#f5b82e'; g.fillText('↓ ' + mdd(imp) + ' MDD', 160, y); }
        var s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
        s.scale.set(8, 3.2, 1);
        return s;
    }

    function construirFlujos(datos, anillo, brillo) {
        var grupo = new THREE.Group(), animados = [];
        var exp = principales(datos.exporta), imp = principales(datos.importa);
        var socios = {};
        exp.forEach(function (e) { (socios[e.socio] = socios[e.socio] || {}).exp = e.valor; });
        imp.forEach(function (e) { (socios[e.socio] = socios[e.socio] || {}).imp = e.valor; });
        var maximo = Math.max.apply(null, exp.concat(imp).map(function (e) { return e.valor; }).concat([1]));

        // Cada región reparte a sus socios (de mayor a menor valor) a lo largo de su sector.
        var porRegion = { N: [], E: [], A: [] };
        Object.keys(socios).forEach(function (k) {
            var r = REGION[k];
            if (!r) { console.warn('Portada3D: socio sin región, no se dibuja:', k); return; }
            porRegion[r].push(k);
        });
        Object.keys(porRegion).forEach(function (r) {
            var lista = porRegion[r].sort(function (a, b) { return (socios[b].exp || 0) + (socios[b].imp || 0) - (socios[a].exp || 0) - (socios[a].imp || 0); });
            lista.forEach(function (k, i) {
                var s = SECTOR[r], az = lista.length === 1 ? (s[0] + s[1]) / 2 : s[0] + (s[1] - s[0]) * i / (lista.length - 1);
                var rad = az * Math.PI / 180, dir = new THREE.Vector3(Math.sin(rad), 0, -Math.cos(rad));
                // radio: justo fuera de la elipse que contiene a México (semiejes 15 y 9.5)
                var elipse = 1 / Math.sqrt(Math.pow(Math.sin(rad) / 15, 2) + Math.pow(Math.cos(rad) / 9.5, 2));
                var nodo = dir.clone().multiplyScalar(elipse + 6.5); nodo.y = 3;
                var punto = new THREE.Mesh(new THREE.SphereGeometry(0.38, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffffff }));
                punto.position.copy(nodo); grupo.add(punto);
                var halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo, color: 0xffffff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
                halo.scale.set(3, 3, 1); halo.position.copy(nodo); grupo.add(halo);
                var rot = etiqueta(nombreVisible(k), socios[k].exp, socios[k].imp);
                rot.position.copy(nodo).add(new THREE.Vector3(0, 2.6, 0)); grupo.add(rot);

                var salida = puntoDeSalida(anillo, dir), lateral = new THREE.Vector3(-dir.z, 0, dir.x).multiplyScalar(0.5);
                [['exp', CYAN, -1], ['imp', ORO, 1]].forEach(function (cfg) {
                    var valor = socios[k][cfg[0]];
                    if (!valor) return;
                    var a = salida.clone().add(lateral.clone().multiplyScalar(cfg[2])), b = nodo.clone().add(lateral.clone().multiplyScalar(cfg[2]));
                    var ctrl = a.clone().lerp(b, 0.5); ctrl.y += 6 + a.distanceTo(b) * 0.22;
                    var curva = new THREE.QuadraticBezierCurve3(a, ctrl, b), peso = Math.sqrt(valor / maximo);
                    grupo.add(new THREE.Mesh(new THREE.TubeGeometry(curva, 40, 0.05 + 0.16 * peso, 6, false),
                        new THREE.MeshBasicMaterial({ color: cfg[1], transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false })));
                    var n = 3 + Math.round(7 * peso), pos = new Float32Array(n * 3);
                    var gp = new THREE.BufferGeometry(); gp.setAttribute('position', new THREE.BufferAttribute(pos, 3));
                    var particulas = new THREE.Points(gp, new THREE.PointsMaterial({ size: 0.7 + 0.9 * peso, map: brillo, color: cfg[1], transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
                    grupo.add(particulas);
                    animados.push({ curva: curva, puntos: particulas, n: n, sentido: cfg[0] === 'exp' ? 1 : -1, fase: Math.random() });
                });
            });
        });
        return { grupo: grupo, animados: animados };
    }

    // ---------------------------------------------------------------- HUD y pie
    function llenarHud(datos) {
        function lista(id, titulo, color, arriba, total, n) {
            var el = document.getElementById(id);
            if (!el) return;
            var filas = arriba.map(function (e) { return '<li><span>' + nombreVisible(e.socio) + '</span><b>' + mdd(e.valor) + '</b></li>'; }).join('');
            el.innerHTML = '<h5 style="color:' + color + '">' + titulo + '</h5><ul>' + filas + '</ul>' +
                '<p>' + mdd(total) + ' MDD de ' + n + ' socios</p>';
        }
        lista('splash-hud-importa', '↓ Importa insumos de', '#f5b82e', principales(datos.importa), datos.totImp, datos.nImp);
        lista('splash-hud-exporta', '↑ Exporta insumos a', '#00e5ff', principales(datos.exporta), datos.totExp, datos.nExp);
        var pie = document.getElementById('splash-fuente');
        if (pie) {
            pie.textContent = 'Insumos de electrónica, eléctrica y servicios de TI para la industria automotriz · flujos ' + (datos.anio || '') +
                ' · millones de dólares (MDD) · Fuente: OCDE (2026). Los socios se ubican por región, no por distancia.';
        }
    }

    // ---------------------------------------------------------------- escena
    var ALTO_MINIMO = 170;         // alto mínimo (px) que se le deja a la escena sobre la caja de inicio
    var DESPLAZAR_Z = 6;           // la escena (socios y arcos arriba, México abajo) no es simétrica: se mueve la vista para centrarla
    var DIST_MINIMA = 41;          // distancia mínima de la cámara: con la escena en el espacio libre de arriba, la escena llena ~85 % de su alto

    /** v0.4.1: la caja de inicio va abajo; la escena 3D ocupa solo el espacio libre de arriba para que no se encimen. */
    function reservarCaja(cont) {
        var caja = document.querySelector('#splash-screen .splash-content');
        if (!caja) { cont.style.bottom = ''; return; }
        var mb = parseFloat(window.getComputedStyle(caja).marginBottom) || 0;
        var pie = Math.round(caja.offsetHeight + mb + 14);
        cont.style.bottom = Math.max(0, Math.min(pie, window.innerHeight - ALTO_MINIMO)) + 'px';
    }

    function ajustar() {
        if (!est) return;
        var cont = est.contenedor;
        reservarCaja(cont);
        var w = cont.clientWidth || window.innerWidth, h = cont.clientHeight || window.innerHeight;
        est.renderer.setSize(w, h, false);
        est.camara.aspect = w / h;
        var semiAncho = 25, fov = est.camara.fov * Math.PI / 180;
        var dist = Math.max(DIST_MINIMA, semiAncho / (Math.tan(fov / 2) * est.camara.aspect) * 1.05);
        var incl = 0.78;                                         // ~45 grados sobre el horizonte
        est.camara.position.set(0, Math.sin(incl) * dist, Math.cos(incl) * dist - DESPLAZAR_Z);
        est.camara.lookAt(0, 0, -DESPLAZAR_Z);
        est.camara.updateProjectionMatrix();
        if (est.reducido && est.listo) cuadro(0);
    }

    function cuadro(t) {
        if (!est) return;
        var reducido = est.reducido;
        est.mundo.rotation.y = reducido ? 0.25 : Math.sin(t * 0.00018) * 0.3;
        var pulso = 0.7 + 0.3 * Math.sin(t * 0.003);
        est.mundo.traverse(function (o) { if (o.userData && o.userData.contorno && o.material) o.material.opacity = o.isPoints ? 0.55 + 0.4 * pulso : 0.6 + 0.4 * pulso; });
        est.flujos.forEach(function (f) {
            var arr = f.puntos.geometry.attributes.position.array;
            for (var i = 0; i < f.n; i++) {
                var u = reducido ? (i + 0.5) / f.n : ((i / f.n) + f.fase + t * 0.00018) % 1;
                var p = f.curva.getPoint(f.sentido > 0 ? u : 1 - u);
                arr[i * 3] = p.x; arr[i * 3 + 1] = p.y; arr[i * 3 + 2] = p.z;
            }
            f.puntos.geometry.attributes.position.needsUpdate = true;
        });
        // destello que recorre el límite nacional
        if (est.barrido && est.anillo) {
            var n = est.anillo.length, base = Math.floor(((t * 0.00005) % 1) * n);
            for (var k = 0; k < 3; k++) {
                var v = est.anillo[(base + k * 2) % n];
                est.barrido.geometry.attributes.position.setXYZ(k, v.x, ALTO_PLACA + 0.08, v.z);
            }
            est.barrido.geometry.attributes.position.needsUpdate = true;
        }
        est.renderer.render(est.escena, est.camara);
        if (!reducido) est.raf = window.requestAnimationFrame(cuadro);
    }

    function iniciar() {
        var cont = document.getElementById('splash-3d');
        if (!cont || !window.THREE || !webglDisponible()) return false;
        try {
            var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
            renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
            renderer.setClearColor(0x000000, 0);
            cont.appendChild(renderer.domElement);
            var escena = new THREE.Scene(), camara = new THREE.PerspectiveCamera(34, 1, 0.1, 400), mundo = new THREE.Group();
            escena.add(mundo);
            var rejilla = new THREE.GridHelper(90, 45, 0x15324d, 0x0d2033);
            rejilla.position.y = -0.05; rejilla.material.transparent = true; rejilla.material.opacity = 0.55;
            escena.add(rejilla);
            est = { renderer: renderer, escena: escena, camara: camara, mundo: mundo, contenedor: cont, flujos: [], anillo: null, barrido: null, raf: 0,
                    reducido: !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) };
            ajustar();
            window.addEventListener('resize', ajustar);
            var cajaInicio = document.querySelector('#splash-screen .splash-content');
            if (cajaInicio && window.ResizeObserver) {            // la caja cambia de alto al cargar la tipografía o al reacomodar el texto
                est.observador = new ResizeObserver(function () { ajustar(); });
                est.observador.observe(cajaInicio);
            }
            var brillo = texturaBrillo();

            Promise.all([AppData.load(RUTA_CONTORNO), AppData.load(RUTA_FLUJOS)]).then(function (r) {
                if (!est) return;
                var mexico = construirMexico(r[0], brillo);
                mundo.add(mexico.grupo);
                est.anillo = remuestrear(mexico.anillo.map(function (v) { return new THREE.Vector3(v.x, ALTO_PLACA, v.z); }), 0.4);
                var datos = agregarFlujos(r[1].features);
                var f = construirFlujos(datos, mexico.anillo, brillo);
                mundo.add(f.grupo); est.flujos = f.animados;
                var gb = new THREE.BufferGeometry(); gb.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
                est.barrido = new THREE.Points(gb, new THREE.PointsMaterial({ size: 2.2, map: brillo, color: 0xffffff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
                mundo.add(est.barrido);
                llenarHud(datos);
                est.listo = true;
                document.getElementById('splash-screen').classList.add('splash-3d-listo');
                if (est.reducido) cuadro(0);
            }).catch(function (e) {
                console.warn('Portada3D: sin datos, se usa la portada de partículas:', e);
                detener();
                var splash = document.getElementById('splash-screen');
                if (splash) splash.classList.add('splash-sin-3d');
                if (typeof window.iniciarParticulasSplash === 'function') window.iniciarParticulasSplash();
            });
            est.raf = window.requestAnimationFrame(cuadro);
            return true;
        } catch (e) {
            console.warn('Portada3D: no se pudo iniciar WebGL:', e);
            detener();
            return false;
        }
    }

    function detener() {
        if (!est) return;
        window.cancelAnimationFrame(est.raf);
        window.removeEventListener('resize', ajustar);
        if (est.observador) est.observador.disconnect();
        try {
            est.escena.traverse(function (o) {
                if (o.geometry) o.geometry.dispose();
                if (o.material) [].concat(o.material).forEach(function (m) { if (m.map) m.map.dispose(); m.dispose(); });
            });
            est.renderer.dispose();
            if (est.renderer.domElement.parentNode) est.renderer.domElement.parentNode.removeChild(est.renderer.domElement);
        } catch (e) { /* ya liberado */ }
        est = null;
    }

    return { iniciar: iniciar, detener: detener, activa: function () { return !!est; }, _agregarFlujos: agregarFlujos };
})();
