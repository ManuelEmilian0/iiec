#!/usr/bin/env python3
"""Genera datos/tablas/referencia/ubicaciones.json: caja envolvente (bbox) de cada entidad federativa
y de cada zona metropolitana del visor.

El visor la usa para centrar el mapa en la ubicacion elegida sin descargar los poligonos pesados
(17 MB las entidades, 9 MB los municipios) ni depender de un servidor externo.

Fuentes (ambas del repositorio, no se inventa ningun valor):
  - Entidades:  datos/geo/limites/nacional/Region_nacional_2026.geojson  (32 entidades, campo CVEGEO)
  - Zonas metropolitanas: el catalogo CATALOGO_ZONAS_METROPOLITANAS de
    visor/js/escalas/global/escala_global.js, resuelto con
    datos/geo/limites/municipal/Limite_municipal_opt.geojson (campos cve_ent y cve_umun).

Uso:  python3 tools/etl/generar_ubicaciones.py [--raiz RUTA] [--verificar]
  --verificar  no escribe: compara el JSON existente contra lo que saldria de los poligonos.
"""
import argparse
import json
import pathlib
import re
import sys

REL_ENTIDADES = "datos/geo/limites/nacional/Region_nacional_2026.geojson"
REL_MUNICIPIOS = "datos/geo/limites/municipal/Limite_municipal_opt.geojson"
REL_CATALOGO_JS = "visor/js/escalas/global/escala_global.js"
REL_SALIDA = "datos/tablas/referencia/ubicaciones.json"
DECIMALES = 4


def _coords(geom):
    """Itera todos los pares [lon, lat] de una geometria Polygon o MultiPolygon."""
    t = geom["type"]
    if t == "Polygon":
        anillos = geom["coordinates"]
    elif t == "MultiPolygon":
        anillos = [a for poli in geom["coordinates"] for a in poli]
    else:
        raise ValueError(f"geometria no soportada: {t}")
    for anillo in anillos:
        for par in anillo:
            yield par[0], par[1]


def bbox_de(geometrias):
    oeste = sur = float("inf")
    este = norte = float("-inf")
    for g in geometrias:
        for lon, lat in _coords(g):
            oeste, este = min(oeste, lon), max(este, lon)
            sur, norte = min(sur, lat), max(norte, lat)
    if oeste == float("inf"):
        raise ValueError("sin geometrias")
    return [round(oeste, DECIMALES), round(sur, DECIMALES), round(este, DECIMALES), round(norte, DECIMALES)]


def bbox_principal(geom, margen=1.0):
    """Caja de la parte principal de una entidad: el poligono mayor y todo lo que toca su caja ampliada `margen` grados.

    Deja fuera las islas oceanicas lejanas (p. ej. el archipielago de Revillagigedo, de Colima, a mas de 10 grados),
    que estiraban la caja y dejaban a la entidad diminuta al centrar el mapa. Las islas cercanas a la costa se conservan.
    """
    polis = [geom["coordinates"]] if geom["type"] == "Polygon" else list(geom["coordinates"])
    cajas = [bbox_de([{"type": "Polygon", "coordinates": pol}]) for pol in polis]
    principal = max(cajas, key=lambda c: (c[2] - c[0]) * (c[3] - c[1]))
    ampliada = [principal[0] - margen, principal[1] - margen, principal[2] + margen, principal[3] + margen]
    cercanas = [c for c in cajas if not (c[2] < ampliada[0] or c[0] > ampliada[2] or c[3] < ampliada[1] or c[1] > ampliada[3])]
    return [min(c[0] for c in cercanas), min(c[1] for c in cercanas), max(c[2] for c in cercanas), max(c[3] for c in cercanas)]


def centro_de(bbox):
    """[lat, lon] del centro de la caja (el orden que usa Leaflet)."""
    return [round((bbox[1] + bbox[3]) / 2, DECIMALES), round((bbox[0] + bbox[2]) / 2, DECIMALES)]


def leer_catalogo_zm(raiz):
    """Extrae {nombre: [claves]} del objeto CATALOGO_ZONAS_METROPOLITANAS del JavaScript del visor."""
    js = (raiz / REL_CATALOGO_JS).read_text(encoding="utf-8")
    m = re.search(r"CATALOGO_ZONAS_METROPOLITANAS\s*=\s*\{(.*?)\n\};", js, re.S)
    if not m:
        raise SystemExit("No encontre CATALOGO_ZONAS_METROPOLITANAS en " + REL_CATALOGO_JS)
    catalogo = {}
    for nombre, lista in re.findall(r'"([^"]+)"\s*:\s*\[([^\]]*)\]', m.group(1)):
        catalogo[nombre] = re.findall(r'"(\d+)"', lista)
    return catalogo


def construir(raiz):
    ent = json.loads((raiz / REL_ENTIDADES).read_text(encoding="utf-8"))
    entidades = []
    for f in ent["features"]:
        p = f["properties"]
        caja = bbox_principal(f["geometry"])
        entidades.append({"cve": str(p["CVEGEO"]).zfill(2), "nombre": p["NOMGEO"], "bbox": caja, "centro": centro_de(caja)})
    entidades.sort(key=lambda e: e["cve"])
    por_cve = {e["cve"]: e for e in entidades}

    mun = json.loads((raiz / REL_MUNICIPIOS).read_text(encoding="utf-8"))
    zonas = []
    for nombre, claves in leer_catalogo_zm(raiz).items():
        geoms = []
        for f in mun["features"]:
            p = f["properties"]
            if str(p.get("cve_umun")) in claves or str(p.get("cve_ent")) in claves:
                geoms.append(f["geometry"])
        if not geoms:                       # una clave de 2 digitos que el archivo municipal no trae: usa la entidad
            geoms = [{"type": "Polygon", "coordinates": [[[por_cve[c]["bbox"][0], por_cve[c]["bbox"][1]], [por_cve[c]["bbox"][2], por_cve[c]["bbox"][1]],
                                                          [por_cve[c]["bbox"][2], por_cve[c]["bbox"][3]], [por_cve[c]["bbox"][0], por_cve[c]["bbox"][3]],
                                                          [por_cve[c]["bbox"][0], por_cve[c]["bbox"][1]]]]} for c in claves if c in por_cve]
        caja = bbox_de(geoms)
        zonas.append({"nombre": nombre, "claves": claves, "bbox": caja, "centro": centro_de(caja)})

    return {
        "descripcion": "Caja envolvente de cada entidad federativa y zona metropolitana del visor, para centrar el mapa en la ubicacion elegida.",
        "formato_bbox": "[oeste, sur, este, norte] en grados decimales, EPSG:4326 (CRS84)",
        "criterio_entidades": "caja de la parte principal: poligono mayor y los que tocan su caja ampliada 1 grado; se excluyen islas oceanicas lejanas",
        "formato_centro": "[latitud, longitud] (orden de Leaflet); es el centro de la caja, no el centroide del poligono",
        "fuentes": {
            "entidades": REL_ENTIDADES,
            "zonas_metropolitanas": REL_MUNICIPIOS + " + CATALOGO_ZONAS_METROPOLITANAS en " + REL_CATALOGO_JS,
        },
        "generado_con": "tools/etl/generar_ubicaciones.py",
        "entidades": entidades,
        "zonas_metropolitanas": zonas,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz", default=str(pathlib.Path(__file__).resolve().parents[2]))
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()
    raiz = pathlib.Path(a.raiz)
    nuevo = construir(raiz)
    salida = raiz / REL_SALIDA
    if a.verificar:
        actual = json.loads(salida.read_text(encoding="utf-8"))
        if actual != nuevo:
            print("DIFERENTE: regenera con tools/etl/generar_ubicaciones.py")
            return 1
        print(f"OK: {len(nuevo['entidades'])} entidades y {len(nuevo['zonas_metropolitanas'])} zonas metropolitanas")
        return 0
    salida.write_text(json.dumps(nuevo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Escribi {REL_SALIDA}: {len(nuevo['entidades'])} entidades, {len(nuevo['zonas_metropolitanas'])} zonas metropolitanas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
