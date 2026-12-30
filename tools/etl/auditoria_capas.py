#!/usr/bin/env python3
"""
Inventario y control de calidad de capas GeoJSON (ISO 19157-1: consistencia topologica, completitud).

Uso:  python3 tools/etl/auditoria_capas.py <carpeta_o_archivos...> --out datos/calidad/capas_inventario.csv
Mide por capa: tamano, entidades, tipos de geometria, geometrias nulas, geometrias invalidas (y %),
decimales maximos de coordenadas y numero de propiedades. NO modifica ningun archivo.
Dependencias: shapely>=2.
"""
import argparse
import csv
import json
import os
import sys
from shapely.geometry import shape
from shapely.validation import explain_validity


def decimales(coords, tope=200):
    """Maximo de decimales en una muestra de coordenadas."""
    m, n = 0, 0
    stack = [coords]
    while stack and n < tope:
        c = stack.pop()
        if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
            for v in c[:2]:
                s = repr(float(v))
                if "." in s and "e" not in s:
                    m = max(m, len(s.split(".")[1].rstrip("0")))
            n += 1
        elif isinstance(c, (list, tuple)):
            stack.extend(c[:20])
    return m


def auditar(ruta):
    with open(ruta, encoding="utf-8") as fh:
        gj = json.load(fh)
    feats = gj.get("features", [])
    tipos, nulos, invalidos, motivos, dec = {}, 0, 0, {}, 0
    props = set()
    for f in feats:
        g = f.get("geometry")
        props.update((f.get("properties") or {}).keys())
        if not g:
            nulos += 1
            continue
        tipos[g["type"]] = tipos.get(g["type"], 0) + 1
        try:
            sh = shape(g)
            if not sh.is_valid:
                invalidos += 1
                k = explain_validity(sh).split("[")[0].strip()
                motivos[k] = motivos.get(k, 0) + 1
        except Exception as e:                           # geometria no interpretable
            invalidos += 1
            motivos["error: " + type(e).__name__] = motivos.get("error: " + type(e).__name__, 0) + 1
        if dec < 12:
            dec = max(dec, decimales(g.get("coordinates", [])))
    con_geom = len(feats) - nulos
    return dict(archivo=os.path.basename(ruta), mb=round(os.path.getsize(ruta) / 1e6, 2), entidades=len(feats),
                geom_nulas=nulos, tipos=";".join(f"{k}:{v}" for k, v in sorted(tipos.items())),
                invalidas=invalidos, pct_invalidas=round(100 * invalidos / con_geom, 1) if con_geom else 0,
                motivos_principales=";".join(f"{k}:{v}" for k, v in sorted(motivos.items(), key=lambda x: -x[1])[:3]),
                decimales_max=dec, n_propiedades=len(props))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rutas", nargs="+")
    ap.add_argument("--out", default="datos/calidad/capas_inventario.csv")
    a = ap.parse_args()
    archivos = []
    for r in a.rutas:
        if os.path.isdir(r):
            archivos += sorted(os.path.join(r, f) for f in os.listdir(r) if f.lower().endswith(".geojson"))
        else:
            archivos.append(r)
    filas = []
    for p in archivos:
        try:
            filas.append(auditar(p))
            print("OK ", filas[-1]["archivo"], filas[-1]["mb"], "MB", filas[-1]["pct_invalidas"], "% invalidas", flush=True)
        except Exception as e:
            print("ERR", p, e, file=sys.stderr)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)
    print("->", a.out)


if __name__ == "__main__":
    main()
