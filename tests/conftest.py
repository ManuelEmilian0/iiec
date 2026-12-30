"""
Fixtures de pruebas del Geovisualizador IIEc.

- Sirve el repositorio (o GEOVIZ_SITE) por HTTP local; no hay build.
- Las capas pesadas (AGEB regionales, limites municipales: 17-55 MB) se sustituyen por
  maquetas minimas para que la prueba sea rapida y determinista. Los archivos pequeños
  (armadoras, poligonos de armadoras, tablas) se sirven REALES.
- Variables de entorno:
    GEOVIZ_SITE        carpeta raiz del sitio (por defecto: raiz del repo)
    GEOVIZ_VENDOR_DIR  carpeta con node_modules de las librerias de CDN (modo sin red)
"""
import functools
import http.server
import json
import os
import pathlib
import re
import threading
import pytest

RAIZ = pathlib.Path(os.environ.get("GEOVIZ_SITE", pathlib.Path(__file__).resolve().parents[1]))
VENDOR = os.environ.get("GEOVIZ_VENDOR_DIR")
CVES = ["01", "02", "05", "09", "11", "14", "15", "17", "19", "21", "24", "26"]
CENTRO = {"01": (-102.28, 21.80), "02": (-116.7, 32.5), "05": (-100.97, 25.51), "09": (-99.13, 19.43), "11": (-101.4, 20.95),
          "14": (-103.25, 20.53), "15": (-99.6, 19.29), "17": (-99.17, 18.91), "19": (-100.0, 25.75), "21": (-98.25, 19.12),
          "24": (-100.86, 21.97), "26": (-110.92, 29.01)}

CDN = {
    "leaflet@1.9.4/dist/leaflet.css": "leaflet/dist/leaflet.css",
    "leaflet@1.9.4/dist/leaflet.js": "leaflet/dist/leaflet.js",
    "leaflet-geoman.css": "@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css",
    "leaflet-geoman.min.js": "@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.min.js",
    "npm/chart.js": "chart.js/dist/chart.umd.js",
    "chartjs-plugin-datalabels.min.js": "chartjs-plugin-datalabels/dist/chartjs-plugin-datalabels.min.js",
    "html2canvas.min.js": "html2canvas/dist/html2canvas.min.js",
    "turf.min.js": "@turf/turf/turf.min.js",
    "three.js/r128/three.min.js": "three/build/three.min.js",
    "jspdf/2.5.1/jspdf.umd.min.js": "jspdf/dist/jspdf.umd.min.js",
}


def _cuadro(lon, lat, d):
    return {"type": "Polygon", "coordinates": [[[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]]}


def _stub_region():
    fe = []
    for i, cve in enumerate(CVES):
        lon, lat = CENTRO[cve]
        fe.append({"type": "Feature", "geometry": _cuadro(lon, lat, 0.02),
                   "properties": {"CVEGEO": f"{cve}001000000{i:02d}"[:13], "CVE_ENT": cve, "G_INDICE": "Alto", "g_espacial": "Medio",
                                  "g_urbano": "Bajo", "g_socioeco": "Alto", "POB1_x": 1000, "DISC1": 10, "EDU46": 20, "ECO4": 300}})
    fe[0]["properties"].update(DISC1=-6, EDU46=None, ECO4=0)       # clave de valor ausente, vacio y un cero que si es dato
    return {"type": "FeatureCollection", "features": fe}


def _stub_munis():
    fe = []
    for cve in CVES:
        lon, lat = CENTRO[cve]
        fe.append({"type": "Feature", "geometry": _cuadro(lon, lat, 0.2),
                   "properties": {"cve_ent": cve, "cve_umun": cve + "001", "nom_mun": "Municipio " + cve, "CVEGEO": cve, "NOMGEO": "Estado " + cve}})
    return {"type": "FeatureCollection", "features": fe}


def _stub_entidades():
    """32 entidades como rectangulos con su caja real (datos/tablas/referencia/ubicaciones.json): permite probar el resalte sin los 17 MB."""
    tabla = json.loads((RAIZ / "datos" / "tablas" / "referencia" / "ubicaciones.json").read_text(encoding="utf-8"))
    fe = []
    for e in tabla["entidades"]:
        o, su, es, n = e["bbox"]
        fe.append({"type": "Feature", "geometry": {"type": "MultiPolygon", "coordinates": [[[[o, su], [es, su], [es, n], [o, n], [o, su]]]]},
                   "properties": {"CVEGEO": e["cve"], "NOMGEO": e["nombre"], "POB_TOTAL": 1000, "REGION": "Region de prueba"}})
    return {"type": "FeatureCollection", "features": fe}


VACIA = {"type": "FeatureCollection", "features": []}
STUBS = [
    (re.compile(r"datos/geo/limites/ageb/(region_(Norte|Centro|Occidente)|CDMX)\.geojson$"), _stub_region()),
    (re.compile(r"datos/geo/limites/municipal/Limite_municipal_(opt|CDMX)\.geojson$"), _stub_munis()),
    (re.compile(r"datos/geo/limites/nacional/Region_nacional_2026\.geojson$"), _stub_entidades()),
    (re.compile(r"datos/geo/(limites/municipal/Limites_Municipales.*|flujos/nacional|analisis/isocronas|empresas/denue|empresas/Vinculacion_empresas_DENUE_2026)\.geojson$"), VACIA),
]


@pytest.fixture(scope="session")
def base_url():
    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a, **k):
            pass
    h = functools.partial(Silencioso, directory=str(RAIZ))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="session")
def pw():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        yield p


def _ruta(base_url, reales=()):
    """`reales`: fragmentos de ruta (p. ej. "empresas/denue") que se sirven con el archivo REAL en vez de la maqueta."""
    def handler(route):
        u = route.request.url
        if u.startswith(base_url):
            if any(r in u for r in reales):
                return route.continue_()
            for rx, body in STUBS:
                if rx.search(u):
                    return route.fulfill(status=200, content_type="application/json", body=json.dumps(body))
            return route.continue_()
        if VENDOR:
            for k, v in CDN.items():
                if k in u:
                    ct = "text/css" if v.endswith(".css") else "application/javascript"
                    return route.fulfill(path=os.path.join(VENDOR, "node_modules", v), content_type=ct)
            return route.fulfill(status=204, body="")      # teselas, fuentes, GitHub raw: vacio
        return route.continue_()
    return handler


def _anotar_consola(errores):
    """Devuelve el manejador que guarda en `errores` los avisos y errores de la consola del navegador."""

    def _al_recibir(mensaje):
        # «GPU stall due to ReadPixels» y «willReadFrequently» son avisos de rendimiento del Chromium sin GPU de las pruebas (la portada 3D
        # se compone por software y html2canvas/jsPDF leen lienzos); no son errores del visor.
        if mensaje.type in ("error", "warning") and "ReadPixels" not in mensaje.text and "willReadFrequently" not in mensaje.text:
            errores.append(f"console.{mensaje.type}: {mensaje.text[:200]}")

    return _al_recibir


@pytest.fixture
def nueva_pagina(pw, base_url):
    """Fabrica de paginas: nueva_pagina(ancho, alto, reales=(), args=()) -> (page, errores): excepciones de la pagina y avisos o errores de consola."""
    abiertos = []

    def _fab(ancho=1280, alto=800, reales=(), args=()):
        b = pw.chromium.launch(args=list(args))
        p = b.new_page(viewport={"width": ancho, "height": alto})
        errores = []
        p.on("pageerror", lambda e: errores.append(str(e)[:200]))
        p.on("console", _anotar_consola(errores))
        p.route("**/*", _ruta(base_url, reales))
        abiertos.append(b)
        return p, errores
    yield _fab
    for b in abiertos:
        b.close()


def iniciar_visor(page, base_url):
    """Abre el visor, pulsa Iniciar y cierra el manual guiado si aparece."""
    page.goto(base_url + "/index.html")
    page.wait_for_selector("#btn-iniciar", timeout=15000)
    page.click("#btn-iniciar")
    page.wait_for_selector("#sidebar-toggle-tab", timeout=15000)
    page.wait_for_timeout(1800)
    if page.query_selector("#onboarding-cta"):
        page.click("#onboarding-cta")
        page.wait_for_timeout(500)


def abrir_escala_municipal(page, nombre_estado):
    """Abre el panel, entra a la escala Municipal y elige la entidad."""
    if page.evaluate("document.getElementById('left-sidebar-container').classList.contains('hidden-panel')"):
        page.click("#sidebar-toggle-tab")
        page.wait_for_timeout(600)
    page.click("#btn-municipio")
    page.wait_for_selector("#filter-buttons-container select", timeout=10000)
    page.select_option("#filter-buttons-container select >> nth=0", label=nombre_estado)
    page.wait_for_timeout(2500)


# WebGL por software (SwiftShader): la portada 3D lo necesita y el Chromium sin cabeza no siempre lo trae.
WEBGL_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
