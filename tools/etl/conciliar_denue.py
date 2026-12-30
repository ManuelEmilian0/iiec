#!/usr/bin/env python3
"""
Concilia las versiones del directorio de unidades economicas (DAT-01) SIN modificar ninguna.

Compara 'datos/tablas/empresas/DENUE_Enriquecido.csv' (maestro con id_ue; lo usa el modelo de red) contra 'datos/geo/empresas/denue.geojson'
(capa del visor; es identico byte a byte a Vinculacion_empresas_DENUE_2026.geojson). Llave de cruce:
NOMBRE|RAZON SOCIAL|SCIAN|lat(4 dec)|lon(4 dec). Produce un renglon por unidad con su estado:
  EN_AMBOS | SOLO_ENRIQUECIDO | SOLO_GEOJSON | SIN_GEOMETRIA   (+ bandera CLAVE_DUPLICADA)
Los duplicados NO se fusionan: se envian a revision humana (regla ETL E7).
Uso: python3 tools/etl/conciliar_denue.py "datos/tablas/empresas/DENUE_Enriquecido.csv" datos/geo/empresas/denue.geojson --salida datos/calidad/DAT-01_conciliacion_denue.csv
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("csv")
ap.add_argument("geojson")
ap.add_argument("--salida", required=True)
ap.add_argument("--duplicado", help="otro geojson que se espera identico (p. ej. Vinculacion_empresas_DENUE_2026.geojson)")
a = ap.parse_args()

csvd = pd.read_csv(a.csv, dtype=str, encoding="cp1252")
gj = json.loads(Path(a.geojson).read_text(encoding="utf-8"))["features"]
g = pd.DataFrame([dict(**f["properties"], _lon=(f["geometry"] or {}).get("coordinates", [None, None])[0],
                       _lat=(f["geometry"] or {}).get("coordinates", [None, None])[1], _idx=i) for i, f in enumerate(gj)])
for d in (csvd, g):
    d["_scian"] = (d["SCIAN"] if "SCIAN" in d else d["Clave SCIA"]).astype(str).str.strip()
csvd["_lat"] = pd.to_numeric(csvd.latitud)
csvd["_lon"] = pd.to_numeric(csvd.longitud)
# longitudes sin punto decimal (DAT-03): se normalizan SOLO para poder cruzar; la correccion real la hace corregir_coordenadas_denue.py
mal = csvd._lon.abs() > 180
csvd.loc[mal, "_lon"] = csvd.loc[mal, "_lon"].apply(lambda v: -float(str(int(abs(v)))[:3] + "." + str(int(abs(v)))[3:]))
def mk(d):
    return (d["Nombre de empresa"].fillna("").str.strip().str.upper() + "|" + d["Razón Social"].fillna("").str.strip().str.upper() + "|" + d._scian +
            "|" + d._lat.round(4).astype(str) + "|" + d._lon.round(4).astype(str))


csvd["_k"] = mk(csvd)
g["_k"] = mk(g)
g_geo = g[g._lat.notna()]
k_csv, k_geo = set(csvd._k), set(g_geo._k)
def limpio(s):
    return s.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)


def huella(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()[:16]


filas = []
for _, r in csvd.iterrows():
    filas.append(dict(origen="enriquecido", id_ue=r.id_ue, idx_geojson="", nombre=r["Nombre de empresa"], razon_social=r["Razón Social"], scian=r._scian,
                      entidad=" ".join(str(r["Entidad"]).split()), municipio=r["Municipio"], lat=r._lat, lon=r._lon,
                      estado="EN_AMBOS" if r._k in k_geo else "SOLO_ENRIQUECIDO", clave=r._k))
for _, r in g.iterrows():
    if pd.isna(r._lat):
        filas.append(dict(origen="geojson", id_ue="", idx_geojson=r._idx, nombre=r.get("Nombre de empresa"), razon_social=r.get("Razón Social"), scian=r._scian,
                          entidad=" ".join(str(r.get("Entidad", "")).split()), municipio=r.get("Municipio"), lat="", lon="", estado="SIN_GEOMETRIA", clave=""))
    elif r._k not in k_csv:
        filas.append(dict(origen="geojson", id_ue="", idx_geojson=r._idx, nombre=r.get("Nombre de empresa"), razon_social=r.get("Razón Social"), scian=r._scian,
                          entidad=" ".join(str(r.get("Entidad", "")).split()), municipio=r.get("Municipio"), lat=r._lat, lon=r._lon, estado="SOLO_GEOJSON", clave=r._k))
out = pd.DataFrame(filas)
dup = out[out.clave != ""].groupby(["origen", "clave"]).size()
dup_claves = {(o, k) for (o, k), n in dup.items() if n > 1}
out["clave_duplicada"] = [((o, k) in dup_claves) for o, k in zip(out.origen, out.clave)]
os.makedirs(os.path.dirname(a.salida) or ".", exist_ok=True)
out.drop(columns=["clave"]).to_csv(a.salida, index=False, encoding="utf-8")
res = out.groupby(["origen", "estado"]).size().to_dict()
print("renglones", len(out), "| csv", len(csvd), "| geojson", len(g), "(con geometria", len(g_geo), ") |", res)
print("claves duplicadas: enriquecido", int(((out.origen == "enriquecido") & out.clave_duplicada).sum()), "renglones;",
      "geojson", int(((out.origen == "geojson") & out.clave_duplicada).sum()), "renglones")
print("entidad del geojson con espacios sobrantes:", int((g["Entidad"].astype(str) != g["Entidad"].astype(str).str.strip()).sum()))
if a.duplicado and os.path.exists(a.duplicado):
    print("duplicado byte a byte:", huella(a.geojson) == huella(a.duplicado))
