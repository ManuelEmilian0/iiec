#!/usr/bin/env python3
"""
Repara geometrias invalidas y reduce el peso de capas GeoJSON SIN cambiar su significado.

  1. Geometrias invalidas -> make_valid (con respaldos), conservando solo partes poligonales
     (Polygon/MultiPolygon). Si el resultado queda vacio se CONSERVA la original y se registra.
  2. Precision reducida a --decimales con shapely.set_precision (6 = ~0.11 m; imperceptible) en
     modo valid_output: el redondeo nunca deja geometrias invalidas.
  3. JSON compacto (sin espacios). Orden de entidades y propiedades intactos.
  4. Bitacora por entidad reparada (CSV): id, motivo, area antes/despues, accion.

Uso:  python3 tools/etl/reparar_capas.py entrada.geojson salida.geojson --id cve_umun [--decimales 6]
No sobrescribe: si salida == entrada, aborta (usar git para versionar el reemplazo).
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

from shapely.geometry import shape, mapping, MultiPolygon
from shapely import set_precision
from shapely.validation import explain_validity, make_valid


def redondear(c, d):
    if isinstance(c, (list, tuple)):
        if c and isinstance(c[0], (int, float)):
            return [round(v, d) for v in c]
        return [redondear(x, d) for x in c]
    return c


def solo_poligonos(g):
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type == "MultiPolygon":
        return list(g.geoms)
    if g.geom_type == "GeometryCollection":
        out = []
        for p in g.geoms:
            out += solo_poligonos(p)
        return out
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada")
    ap.add_argument("salida")
    ap.add_argument("--id", default="CVEGEO", help="propiedad que identifica cada entidad en la bitacora")
    ap.add_argument("--decimales", type=int, default=6)
    ap.add_argument("--solo-precision", action="store_true", help="no repara, solo redondea y compacta")
    ap.add_argument("--bitacora")
    a = ap.parse_args()
    if os.path.abspath(a.entrada) == os.path.abspath(a.salida):
        sys.exit("salida == entrada: no se permite sobrescribir directamente")
    gj = json.loads(Path(a.entrada).read_text(encoding="utf-8"))
    cuadricula = 10 ** (-a.decimales)
    log, n_rep, n_inv_tras = [], 0, 0

    def reparar(sh):
        """make_valid con respaldos (buffer(0), metodo 'structure') para anillos degenerados."""
        for intento in (lambda: make_valid(sh), lambda: sh.buffer(0), lambda: make_valid(sh, method="structure")):
            try:
                partes = [p for p in solo_poligonos(intento()) if not p.is_empty and p.area > 0]
                if partes:
                    return partes
            except Exception:
                continue
        return []

    for i, f in enumerate(gj["features"]):
        g = f.get("geometry")
        if not g:
            continue
        orig = g
        sh = shape(g)
        era_valida = sh.is_valid
        motivo = None if era_valida else explain_validity(sh).split("[")[0].strip()
        area_a = sh.area if era_valida else None
        if not era_valida and a.solo_precision:
            continue                                   # modo solo-precision: no toca las invalidas
        partes = [sh] if era_valida else reparar(sh)
        if not partes:
            log.append(dict(indice=i, id=(f.get("properties") or {}).get(a.id), motivo=motivo, area_antes=None, area_despues=None,
                            cambio_pct=None, accion="CONSERVADA_ORIGINAL_SIN_PARTES_VALIDAS"))
            continue
        base = MultiPolygon(partes) if len(partes) > 1 else partes[0]
        if area_a is None:
            area_a = base.area             # area de referencia = la de la version reparada sin redondear
        # reduccion de precision que conserva validez (mode valid_output)
        red = set_precision(base, cuadricula)
        partes2 = [p for p in solo_poligonos(red) if not p.is_empty and p.area > 0]
        if not partes2:
            log.append(dict(indice=i, id=(f.get("properties") or {}).get(a.id), motivo=motivo or "colapsa al redondear", area_antes=area_a,
                            area_despues=None, cambio_pct=None, accion="CONSERVADA_ORIGINAL_SIN_PARTES_VALIDAS"))
            continue
        nuevo = MultiPolygon(partes2) if (orig["type"] == "MultiPolygon" or len(partes2) > 1) else partes2[0]
        nuevo_json = mapping(nuevo)
        nuevo_json["coordinates"] = redondear(nuevo_json["coordinates"], a.decimales)
        f["geometry"] = nuevo_json
        if (not era_valida) or (not shape(nuevo_json).is_valid) or abs(nuevo.area / area_a - 1) > 1e-6:
            if not era_valida:
                n_rep += 1
            log.append(dict(indice=i, id=(f.get("properties") or {}).get(a.id), motivo=motivo or "valida; cambio por precision",
                            area_antes=area_a, area_despues=nuevo.area, cambio_pct=round(100 * (nuevo.area / area_a - 1), 5),
                            accion=("REPARADA" if not era_valida else "AJUSTADA_POR_PRECISION") +
                                   ("" if nuevo.geom_type == orig["type"] else f" (tipo {orig['type']}->{nuevo.geom_type})")))
    # verificacion final
    for f in gj["features"]:
        if f.get("geometry") and not shape(f["geometry"]).is_valid:
            n_inv_tras += 1
    with open(a.salida, "w", encoding="utf-8") as fh:
        json.dump(gj, fh, ensure_ascii=False, separators=(",", ":"))
    b = a.bitacora or os.path.splitext(a.salida)[0] + "_reparacion.csv"
    if log:
        with open(b, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(log[0].keys()))
            w.writeheader()
            w.writerows(log)
    mb0, mb1 = os.path.getsize(a.entrada) / 1e6, os.path.getsize(a.salida) / 1e6
    mx = max((abs(r["cambio_pct"]) for r in log if r["cambio_pct"] is not None), default=0)
    print(f"{os.path.basename(a.entrada)}: {mb0:.2f} -> {mb1:.2f} MB ({100*(mb1/mb0-1):+.1f}%) | reparadas {n_rep} | "
          f"invalidas tras reparar {n_inv_tras} | max |cambio de area| {mx:.4f}% | sin_partes {sum(1 for r in log if 'SIN_PARTES' in r['accion'])}")


if __name__ == "__main__":
    main()
