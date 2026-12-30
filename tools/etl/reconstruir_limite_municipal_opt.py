#!/usr/bin/env python3
"""
Reconstruye o amplia datos/geo/limites/municipal/Limite_municipal_opt.geojson a partir de datos/geo/limites/municipal/Limites_Municipales.geojson (fuente completa y valida).

Por que existe: la version anterior de la capa tenia 92.9 % de geometrias invalidas y municipios colapsados a anillos de
5 puntos (Tlalpan quedaba en ~4 km2). Reparar no recupera lo perdido; se genera de nuevo desde la fuente.

Metodo: shapely.coverage_simplify (topologia compartida entre vecinos) y set_precision a --decimales. Esquema que lee el visor:
  cve_ent, nom_mun, cve_umun, CVEGEO (= clave de entidad), NOMGEO (= nombre de entidad)
El nombre de entidad sale de la fuente; si un registro lo trae vacio se toma el de otro municipio de la misma entidad.

Dos modos:
  * Reconstruccion completa (por omision): mismo universo (cve_umun) que opt_actual, todo se simplifica otra vez.
    Con los parametros del commit e356717 (tol 0.0005, 5 decimales) no reproduce byte a byte la capa versionada
    (9.38 frente a 9.44 MB, otra version de GEOS o de shapely); por eso para agregar municipios se usa el modo siguiente.
  * Ampliacion (--agregar CVE1,CVE2,...): las geometrias de opt_actual se conservan SIN CAMBIO y solo se simplifican y
    suman los municipios indicados. La bitacora existente se conserva y se le anexan las filas nuevas. Las costuras con
    vecinos ya simplificados pueden diferir hasta ~--tol grados (0.0005 = ~55 m); se imprime el traslape medido.
Se detiene sin escribir nada si alguna geometria nueva resulta invalida.

Uso: python3 tools/etl/reconstruir_limite_municipal_opt.py fuente.geojson opt_actual.geojson salida.geojson
         [--tol 0.0005] [--decimales 5] [--bitacora archivo.csv] [--agregar 02006,02007,...]
"""
import argparse
import csv
import json
import math
from pathlib import Path

import shapely
from shapely import set_precision
from shapely.geometry import MultiPolygon, mapping, shape

CAMPOS_BITACORA = ["cve_umun", "nom_mun", "area_fuente_km2", "cambio_area_pct", "puntos"]
KM_POR_GRADO = 111.0


def redondear(c, d):
    if isinstance(c, (list, tuple)):
        return [round(v, d) for v in c] if c and isinstance(c[0], (int, float)) else [redondear(x, d) for x in c]
    return c


def poligonos(g):
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for x in g.geoms for p in poligonos(x)]
    return []


def km2(area_grados, lat):
    return area_grados * KM_POR_GRADO**2 * math.cos(math.radians(lat))


def leer_json(ruta):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def nombres_de_entidad(src):
    nombres = {}
    for f in src:
        p = f["properties"]
        if p.get("NOM_ENT"):
            nombres.setdefault(p["CVEGEO"][:2], p["NOM_ENT"])
    return nombres


def construir(i, por_id, simplificada, nombres, decimales):
    """Feature, fila de bitacora y geometria final del municipio i."""
    f = por_id[i]
    p = f["properties"]
    original = shape(f["geometry"])
    g = set_precision(simplificada[i], 10 ** (-decimales))
    partes = [x for x in poligonos(g) if not x.is_empty and x.area > 0] or poligonos(original)   # respaldo: sin simplificar
    final = MultiPolygon(partes)
    geo = mapping(final)
    geo["coordinates"] = redondear(geo["coordinates"], decimales)
    feature = {"type": "Feature",
               "properties": {"cve_ent": i[:2], "nom_mun": p["NOMMUN"], "cve_umun": i, "CVEGEO": i[:2],
                              "NOMGEO": p.get("NOM_ENT") or nombres[i[:2]]},
               "geometry": geo}
    fila = {"cve_umun": i, "nom_mun": p["NOMMUN"], "area_fuente_km2": round(km2(original.area, original.centroid.y), 3),
            "cambio_area_pct": round(100 * (final.area / original.area - 1), 4),
            "puntos": sum(len(r) for poligono in geo["coordinates"] for r in poligono)}
    return feature, fila, final


def validar_universo(agregar, ids_actuales):
    if len(set(ids_actuales)) != len(ids_actuales):
        raise SystemExit("opt_actual trae cve_umun repetidos")
    repetidos = sorted(set(agregar) & set(ids_actuales))
    if repetidos:
        raise SystemExit(f"--agregar: ya estan en opt_actual: {repetidos}")


def reconstruccion(nuevos):
    """Modo completo: la capa y la bitacora salen solo de lo recien construido."""
    return [feature for feature, _, _ in nuevos.values()], [fila for _, fila, _ in nuevos.values()]


def ampliacion(actual, nuevos, ruta_bitacora, tol, por_id):
    """Modo --agregar: conserva sin cambio las geometrias y la bitacora existentes y anexa los municipios nuevos."""
    if not ruta_bitacora.exists():
        raise SystemExit(f"--agregar necesita la bitacora existente: {ruta_bitacora}")
    with open(ruta_bitacora, encoding="utf-8", newline="") as f:
        bitacora = list(csv.DictReader(f))
    vecinos_actuales = [(f["properties"]["cve_umun"], shape(f["geometry"])) for f in actual]
    for i, (_, _, g) in nuevos.items():
        vecinos = [v for _, v in vecinos_actuales if v.intersects(g.buffer(2 * tol))]
        traslape = km2(sum(g.intersection(v).area for v in vecinos), g.centroid.y)
        print(f"  {i} {por_id[i]['properties']['NOMMUN']}: {len(vecinos)} vecinos en opt | traslape con ellos {traslape:.4f} km2")
    return actual + [feature for feature, _, _ in nuevos.values()], bitacora + [fila for _, fila, _ in nuevos.values()]


def escribir_capa(ruta, features):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": features}, f, ensure_ascii=False, separators=(",", ":"))


def escribir_bitacora(ruta, filas):
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_BITACORA)
        w.writeheader()
        w.writerows(filas)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("fuente", type=Path)
    ap.add_argument("opt_actual", type=Path)
    ap.add_argument("salida", type=Path)
    ap.add_argument("--tol", type=float, default=0.0005)
    ap.add_argument("--decimales", type=int, default=5)
    ap.add_argument("--bitacora", type=Path)
    ap.add_argument("--agregar", default="")
    a = ap.parse_args()

    src = leer_json(a.fuente)["features"]
    actual = leer_json(a.opt_actual)["features"]
    agregar = sorted({x.strip() for x in a.agregar.split(",") if x.strip()})
    ids_actuales = [f["properties"]["cve_umun"] for f in actual]
    validar_universo(agregar, ids_actuales)

    por_id = {f["properties"]["CVEGEO"]: f for f in src}
    a_construir = agregar if agregar else sorted(ids_actuales)
    faltan = [i for i in a_construir if i not in por_id]
    if faltan:
        raise SystemExit(f"faltan en la fuente: {faltan}")

    simp = shapely.coverage_simplify([shape(f["geometry"]) for f in src], a.tol, simplify_boundary=True)
    simplificada = {f["properties"]["CVEGEO"]: g for f, g in zip(src, simp)}
    nombres = nombres_de_entidad(src)

    ruta_bitacora = a.bitacora or a.salida.with_name(a.salida.stem + "_reconstruccion.csv")
    nuevos = {i: construir(i, por_id, simplificada, nombres, a.decimales) for i in a_construir}
    invalidas = sorted(i for i, (_, _, g) in nuevos.items() if not g.is_valid)
    if invalidas:
        raise SystemExit(f"geometrias invalidas tras simplificar: {invalidas}")

    salida, bitacora = ampliacion(actual, nuevos, ruta_bitacora, a.tol, por_id) if agregar else reconstruccion(nuevos)
    salida.sort(key=lambda f: f["properties"]["cve_umun"])
    bitacora.sort(key=lambda r: r["cve_umun"])

    escribir_capa(a.salida, salida)
    escribir_bitacora(ruta_bitacora, bitacora)
    maximo = max(abs(float(r["cambio_area_pct"])) for r in bitacora)
    print(f"{'ampliacion' if agregar else 'reconstruccion'} | agregados {len(agregar)} | escritos {len(salida)} | "
          f"max |cambio area| {maximo:.3f}% | {a.opt_actual.stat().st_size / 1e6:.2f} -> {a.salida.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
