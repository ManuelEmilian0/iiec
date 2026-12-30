#!/usr/bin/env python3
"""Genera dos dibujos esquematicos de Mexico a partir de las entidades:
  - datos/geo/limites/nacional/Contorno_nacional_simplificado.geojson   el contorno de Mexico, para la portada 3D
  - datos/geo/limites/nacional/Entidades_simplificadas.geojson          las 32 entidades, para el mapa de localizacion de la monografia en PDF

El contorno se obtiene así:

Los poligonos salen de las 32 entidades de datos/geo/limites/nacional/Region_nacional_2026.geojson:
  1. union de las entidades (queda el limite nacional; las fronteras entre entidades desaparecen),
  2. se descartan los huecos interiores y las islas de menos de MIN_AREA grados cuadrados,
  3. se simplifica con tolerancia TOLERANCIA grados (conserva la topologia) y se redondean las coordenadas.

Es un dibujo esquematico para la animacion de la portada (unos 50 KB en vez de los 17 MB de las entidades);
no sustituye al marco geoestadistico para ningun analisis.

Uso:  python3 tools/etl/generar_contorno_nacional.py [--raiz RUTA] [--verificar]
Requiere shapely.
"""
import argparse
import json
import pathlib
import sys

from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.ops import unary_union

REL_ENTIDADES = "datos/geo/limites/nacional/Region_nacional_2026.geojson"
REL_SALIDA = "datos/geo/limites/nacional/Contorno_nacional_simplificado.geojson"
REL_SALIDA_ENTIDADES = "datos/geo/limites/nacional/Entidades_simplificadas.geojson"
TOLERANCIA_ENTIDADES = 0.04   # grados (unos 4 km)
TOLERANCIA = 0.03      # grados (unos 3 km)
MIN_AREA = 0.02        # grados cuadrados (unos 230 km2): deja fuera islotes
DECIMALES = 3


def construir(raiz):
    ent = json.loads((raiz / REL_ENTIDADES).read_text(encoding="utf-8"))
    union = unary_union([shape(f["geometry"]).buffer(0) for f in ent["features"]])
    partes = list(union.geoms) if isinstance(union, MultiPolygon) else [union]
    partes = [Polygon(p.exterior) for p in partes if p.area >= MIN_AREA]
    simple = MultiPolygon([p.simplify(TOLERANCIA, preserve_topology=True) for p in partes])
    geom = json.loads(json.dumps(mapping(simple)))

    def redondea(c):
        return [round(c[0], DECIMALES), round(c[1], DECIMALES)] if isinstance(c[0], (int, float)) else [redondea(x) for x in c]

    geom["coordinates"] = redondea(geom["coordinates"])
    return {
        "type": "FeatureCollection",
        "name": "Contorno_nacional_simplificado",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": [{
            "type": "Feature",
            "properties": {
                "descripcion": "Contorno esquematico de Mexico para la portada 3D del visor; no es cartografia de analisis",
                "fuente": REL_ENTIDADES, "generado_con": "tools/etl/generar_contorno_nacional.py",
                "tolerancia_grados": TOLERANCIA, "area_minima_grados2": MIN_AREA,
            },
            "geometry": geom,
        }],
    }


def construir_entidades(raiz):
    """Las 32 entidades simplificadas (cada una conserva al menos su poligono mayor y los de mas de MIN_AREA grados2)."""
    ent = json.loads((raiz / REL_ENTIDADES).read_text(encoding="utf-8"))
    fe = []
    for f in ent["features"]:
        g = shape(f["geometry"]).buffer(0)
        partes = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
        grandes = [p for p in partes if p.area >= MIN_AREA] or [max(partes, key=lambda p: p.area)]
        simple = MultiPolygon([Polygon(p.exterior).simplify(TOLERANCIA_ENTIDADES, preserve_topology=True) for p in grandes])
        geom = json.loads(json.dumps(mapping(simple)))

        def redondea(c):
            return [round(c[0], DECIMALES), round(c[1], DECIMALES)] if isinstance(c[0], (int, float)) else [redondea(x) for x in c]

        geom["coordinates"] = redondea(geom["coordinates"])
        fe.append({"type": "Feature", "properties": {"CVEGEO": str(f["properties"]["CVEGEO"]).zfill(2), "NOMGEO": f["properties"]["NOMGEO"]}, "geometry": geom})
    return {
        "type": "FeatureCollection",
        "name": "Entidades_simplificadas",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "metadata": {"descripcion": "Entidades federativas simplificadas para mapas de localizacion; no es cartografia de analisis",
                     "fuente": REL_ENTIDADES, "generado_con": "tools/etl/generar_contorno_nacional.py",
                     "tolerancia_grados": TOLERANCIA_ENTIDADES, "area_minima_grados2": MIN_AREA},
        "features": fe,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raiz", default=str(pathlib.Path(__file__).resolve().parents[2]))
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()
    raiz = pathlib.Path(a.raiz)
    obras = [(REL_SALIDA, construir(raiz)), (REL_SALIDA_ENTIDADES, construir_entidades(raiz))]
    if a.verificar:
        distintos = [rel for rel, nuevo in obras if json.loads((raiz / rel).read_text(encoding="utf-8")) != nuevo]
        if distintos:
            print("DIFERENTE: regenera con tools/etl/generar_contorno_nacional.py ->", ", ".join(distintos))
            return 1
        print("OK: contorno nacional y entidades simplificadas al dia")
        return 0
    for rel, nuevo in obras:
        salida = raiz / rel
        salida.write_text(json.dumps(nuevo, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"Escribi {rel}: {salida.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
