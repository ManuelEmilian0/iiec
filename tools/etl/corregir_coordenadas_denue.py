#!/usr/bin/env python3
"""
Corrige coordenadas del DENUE enriquecido a las que les falta el punto decimal (p. ej. -106418003 -> -106.418003).

Regla (determinista y verificable): para una coordenada fuera del rango de Mexico se prueba insertar el punto
decimal tras 1, 2 o 3 digitos enteros; solo se corrige si EXACTAMENTE UN candidato cae dentro del rectangulo de
Mexico y, si se pasa --municipios, ademas dentro del poligono del municipio (cve_ent + cve_mun) del propio registro.
Cualquier otro caso se reporta y NO se toca. El archivo se edita a nivel de bytes (latin-1 <-> bytes identicos):
cambian unicamente las celdas corregidas.

Uso: python3 tools/etl/corregir_coordenadas_denue.py "datos/tablas/empresas/DENUE_Enriquecido.csv" --municipios datos/geo/limites/municipal/Limites_Municipales.geojson \
        --reporte datos/calidad/DAT-03_coordenadas_corregidas.csv [--aplicar]
"""
import argparse
import csv
import io
import json
import re
from pathlib import Path

BBOX = (-118.5, 14.0, -86.0, 33.5)     # lon_min, lat_min, lon_max, lat_max (Mexico continental e insular cercano)

ap = argparse.ArgumentParser()
ap.add_argument("csv")
ap.add_argument("--municipios")
ap.add_argument("--reporte", required=True)
ap.add_argument("--aplicar", action="store_true")
a = ap.parse_args()

raw = Path(a.csv).read_bytes().decode("latin-1")             # latin-1 conserva cada byte
filas = list(csv.reader(io.StringIO(raw, newline="")))
cab = filas[0]
ix = {c: i for i, c in enumerate(cab)}
need = ["id_ue", "latitud", "longitud", "Cve. Entidad", "Cve. Municipio", "Nombre de empresa"]
assert all(n in ix for n in need), [n for n in need if n not in ix]

polis = {}
if a.municipios:
    from shapely.geometry import shape, Point
    for f in json.loads(Path(a.municipios).read_text(encoding="utf-8"))["features"]:
        polis[f["properties"]["CVEGEO"]] = shape(f["geometry"])


def candidatos(valor, es_lon):
    s = valor.strip()
    m = re.fullmatch(r"(-?)(\d+)", s)
    if not m:
        return []
    signo, dig = m.groups()
    out = []
    for k in (1, 2, 3):
        if len(dig) > k:
            out.append(float(f"{signo}{dig[:k]}.{dig[k:]}"))
    return out


def en_mexico(lon, lat):
    return BBOX[0] <= lon <= BBOX[2] and BBOX[1] <= lat <= BBOX[3]


reporte, nuevas = [], raw
for fila in filas[1:]:
    if len(fila) < len(cab):
        continue
    try:
        lat = float(fila[ix["latitud"]])
        lon = float(fila[ix["longitud"]])
    except ValueError:
        continue
    if en_mexico(lon, lat):
        continue
    cvegeo = f"{int(fila[ix['Cve. Entidad']]):02d}{int(fila[ix['Cve. Municipio']]):03d}"
    cands = [c for c in candidatos(fila[ix["longitud"]], True) if en_mexico(c, lat)]
    if polis and cvegeo in polis:
        cands = [c for c in cands if polis[cvegeo].contains(Point(c, lat))]
    registro = dict(id_ue=fila[ix["id_ue"]], nombre=fila[ix["Nombre de empresa"]], cvegeo_mun=cvegeo, latitud=fila[ix["latitud"]],
                    longitud_original=fila[ix["longitud"]], longitud_corregida="", verificacion="", accion="")
    if len(cands) == 1:
        nuevo = repr(cands[0]) if "." in str(cands[0]) else str(cands[0])
        orig = fila[ix["longitud"]]
        patron = "," + orig + ","
        assert nuevas.count(patron) == 1, f"el valor {orig} no es unico en el archivo; correccion manual"
        nuevas = nuevas.replace(patron, "," + str(cands[0]) + ",")
        registro.update(longitud_corregida=str(cands[0]), accion="CORREGIDA",
                        verificacion="un unico candidato dentro de Mexico" + (" y dentro del municipio" if polis else ""))
    else:
        registro.update(accion="SIN_CAMBIO", verificacion=f"{len(cands)} candidatos validos: requiere revision manual")
    reporte.append(registro)

with open(a.reporte, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(reporte[0].keys())) if reporte else None
    if w:
        w.writeheader()
        w.writerows(reporte)
print(f"fuera de rango: {len(reporte)} | corregidas: {sum(r['accion']=='CORREGIDA' for r in reporte)}")
if a.aplicar and reporte:
    Path(a.csv).write_bytes(nuevas.encode("latin-1"))
    print("archivo actualizado (solo cambian las celdas corregidas)")
