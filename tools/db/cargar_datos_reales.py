#!/usr/bin/env python3
"""
Carga de humo con los DATOS REALES del proyecto en el esquema PostgreSQL (db/migraciones). No inventa nada: todo valor sale de un archivo
del repositorio; si un dato no cabe en el modelo, la carga FALLA y el fallo es un hallazgo de calidad (se reporta, no se esconde).

  python3 tools/db/cargar_datos_reales.py --psql "psql -h ... -d iiec_prueba" --repo <raiz1> [--repo <raiz2> ...] [--sin-postgis]

Los archivos se buscan en cada --repo en orden (el primero que exista gana). Orden de carga: archivos -> geo -> scian -> UE -> tier -> correcciones
-> OEM -> poligonos -> corrida legada y enlaces. Todo en UNA transaccion: o entra completo o no entra nada.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

import pandas as pd
from shapely.geometry import shape

ap = argparse.ArgumentParser()
ap.add_argument("--psql", required=True)
ap.add_argument("--repo", action="append", required=True)
ap.add_argument("--sin-postgis", action="store_true")
a = ap.parse_args()
RAICES = [pathlib.Path(r) for r in a.repo]
TMP = pathlib.Path(tempfile.mkdtemp(prefix="iiec_carga_"))

def ruta(rel):
    for r in RAICES:
        if (r / rel).exists():
            return r / rel
    sys.exit(f"No encuentro {rel} en {[str(r) for r in RAICES]}")


PUNTO = "ROW(lon,lat)::public.geometry" if a.sin_postgis else "ST_SetSRID(ST_MakePoint(lon,lat),4326)"
POLI = "ROW(cx,cy)::public.geometry" if a.sin_postgis else "ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(gj),4326))"
sql = []                                 # script psql completo


def stage(nombre, df, tipos):
    """Crea tabla temporal, vuelca df a CSV y emite \\copy."""
    f = TMP / f"{nombre}.csv"
    df.to_csv(f, index=False, na_rep="")
    cols = ", ".join(f"{c} {tipos[c]}" for c in df.columns)
    sql.append(f"CREATE TEMP TABLE {nombre} ({cols}) ON COMMIT DROP;")
    sql.append(f"\\copy {nombre} FROM '{f}' WITH (FORMAT csv, HEADER true, NULL '')")


def nn(v):
    return None if (v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == "") else v


def con_columnas(df, columnas):
    """df con las columnas que falten, vacias: son opcionales mientras el dato no pase por una decision humana (V011)."""
    return df.reindex(columns=[*df.columns, *(c for c in columnas if c not in df)])


den = pd.read_csv(ruta("datos/tablas/empresas/DENUE_Enriquecido.csv"), dtype=str, encoding="cp1252")
reg = pd.read_csv(ruta("datos/tablas/referencia/REGIONES.csv"), dtype=str)
mun = json.loads(ruta("datos/geo/limites/municipal/Limites_Municipales.geojson").read_text(encoding="utf-8"))["features"]
base = pd.read_csv(ruta("datos/tablas/armadoras/armadoras_base_normalizada.csv"), dtype=str)
enl = pd.read_csv(ruta("datos/tablas/armadoras/armadoras_enlace_poligonos.csv"), dtype=str)
base = con_columnas(base, ("verificacion_nota", "verificado_por", "verificado_en"))
enl = con_columnas(enl, ("decidido_por", "decidido_en", "decision_nota"))
cat_oem = pd.read_csv(ruta("datos/modelos/tablas/cat_oem.csv"), dtype=str)
red = pd.read_csv(ruta("datos/tablas/red_proveeduria/red_proveeduria_estimada_v2.csv"))
pol = json.loads(ruta("datos/geo/empresas/armadoras_poligonos.geojson").read_text(encoding="utf-8"))["features"]
cor = pd.read_csv(ruta("datos/calidad/DAT-03_coordenadas_corregidas.csv"), dtype=str)
inegi = pd.read_excel(ruta("datos/tablas/empresas/INEGI_DENUE_14092026.xlsx"), sheet_name="INEGI_DENUE_14092026", dtype=str)

# A. catalogo de archivos (DAT-01: una huella por version)
rels = ["datos/tablas/empresas/DENUE_Enriquecido.csv", "datos/tablas/referencia/REGIONES.csv", "datos/geo/limites/municipal/Limites_Municipales.geojson", "datos/tablas/armadoras/armadoras_base_normalizada.csv",
        "datos/tablas/armadoras/armadoras_enlace_poligonos.csv", "datos/modelos/tablas/cat_oem.csv", "datos/tablas/red_proveeduria/red_proveeduria_estimada_v2.csv", "datos/geo/empresas/armadoras_poligonos.geojson",
        "datos/calidad/DAT-03_coordenadas_corregidas.csv", "datos/tablas/empresas/INEGI_DENUE_14092026.xlsx"]
arch = []
for r in rels:
    p = ruta(r)
    b = p.read_bytes()
    arch.append(dict(ruta=r, nombre=p.name, formato=p.suffix.lstrip("."), sha256=hashlib.sha256(b).hexdigest(), bytes=len(b), estado="por_confirmar"))
sql.append("INSERT INTO meta.archivo_datos (ruta, nombre, formato, sha256, bytes, estado) VALUES")
sql.append(",\n".join("('%s','%s','%s','%s',%d,'%s')" % (x["ruta"], x["nombre"].replace("'", "''"), x["formato"], x["sha256"], x["bytes"], x["estado"]) for x in arch) + ";")

# B. geo
regiones = sorted(reg["Región"].unique())                       # id estable = orden alfabetico
rid = {n: i + 1 for i, n in enumerate(regiones)}
sql.append("INSERT INTO geo.region (region_id, nombre) VALUES " + ",".join(f"({i},'{n}')" for n, i in rid.items()) + ";")
ent = reg.assign(cve=reg.CVE_ENT.str.zfill(2), rid=reg["Región"].map(rid))
sql.append("INSERT INTO geo.entidad (cve_ent, nombre, region_id) VALUES " + ",".join("('%s','%s',%d)" % (r.cve, r.Estado.replace("'", "''"), r.rid) for r in ent.itertuples()) + ";")
m = pd.DataFrame([dict(cvegeo_mun=f["properties"]["CVEGEO"], nombre=f["properties"]["NOMMUN"]) for f in mun])
m["cve_ent"] = m.cvegeo_mun.str[:2]
m["cve_mun"] = m.cvegeo_mun.str[2:]
stage("stg_mun", m[["cvegeo_mun", "cve_ent", "cve_mun", "nombre"]], dict(cvegeo_mun="text", cve_ent="text", cve_mun="text", nombre="text"))
sql.append("INSERT INTO geo.municipio (cvegeo_mun, cve_ent, cve_mun, nombre) SELECT cvegeo_mun, cve_ent, cve_mun, nombre FROM stg_mun;")

# C. SCIAN (solo clases con nombre en las fuentes; sin inventar ancestros)
nombres = dict(zip(den.SCIAN, den["Nombre SCIAN"]))
for c, n in zip(inegi["Código de la clase de actividad SCIAN"], inegi["Nombre de clase de la actividad"]):
    nombres.setdefault(c, n)
sc = pd.DataFrame(sorted(nombres.items()), columns=["codigo", "nombre"])
stage("stg_scian", sc, dict(codigo="text", nombre="text"))
sql.append("INSERT INTO cat.scian_nodo (codigo, nivel, nombre) SELECT codigo, 'clase', nombre FROM stg_scian;")

# D. unidades economicas
est = {"0 a 5 personas": 1, "6 a 10 personas": 2, "11 a 30 personas": 3, "31 a 50 personas": 4, "51 a 100 personas": 5, "101 a 250 personas": 6, "251 y más personas": 7}
clee_base = {int(r.id_ue): nn(r.clee) for r in base.itertuples()}
ue = pd.DataFrame(dict(
    id_ue=den.id_ue.astype(int), clee=den.id_ue.astype(int).map(clee_base), nombre=den["Nombre de empresa"].str.strip(), razon_social=den["Razón Social"].str.strip(),
    scian=den.SCIAN, estrato_id=den.Estrato.map(est), cvegeo_mun=den["Cve. Entidad"].astype(int).map("{:02d}".format) + den["Cve. Municipio"].astype(int).map("{:03d}".format),
    cve_loc=den["Cve. Localidad"].astype(int).map("{:04d}".format), lon=den.longitud.astype(float), lat=den.latitud.astype(float),
    coord_corregida=den.id_ue.astype(int).isin(cor.id_ue.astype(int)),
    industria_agrupada=den.iloc[:, 17].str.replace(r"\.0$", "", regex=True), act_seit=den["act_e SEIT"],
    score_inst_parcial=den.score_inst_parcial.astype(int), nivel_inst_parcial=den.nivel_inst_parcial, origen="DENUE_ENRIQUECIDO", id_archivo_origen="datos/tablas/empresas/DENUE_Enriquecido.csv"))
ids_dir = set(ue.id_ue)
# Plantas de la base que NO estan en el directorio (ids 1991-2001): origen FDM, con los huecos que tengan
ix = inegi.set_index("Clee")
fuera = []
for r in base.itertuples():
    i = int(r.id_ue)
    if i in ids_dir:
        continue
    nom = nn(r.clee_nombre_inegi) or nn(r.nombre_unidad_narrativa) or nn(r.marca)
    cl = nn(r.clee)
    sci = nn(r.scian)
    if sci and sci not in nombres:
        sci = None
    e = est.get(ix.loc[cl, "Descripcion estrato personal ocupado"]) if cl in ix.index else None
    fuera.append(dict(id_ue=i, clee=cl, nombre=nom, razon_social=nn(r.clee_razon_social_inegi), scian=sci, estrato_id=e, cvegeo_mun=nn(r.cvegeo_mun),
                      cve_loc=None, lon=nn(r.lon), lat=nn(r.lat), coord_corregida=False, industria_agrupada=None, act_seit=None, score_inst_parcial=None,
                      nivel_inst_parcial=None, origen="FDM", id_archivo_origen="datos/tablas/armadoras/armadoras_base_normalizada.csv"))
ue = pd.concat([ue, pd.DataFrame(fuera)], ignore_index=True)
ue["estrato_id"] = ue.estrato_id.astype("Int64")
ue["score_inst_parcial"] = ue.score_inst_parcial.astype("Int64")
T = dict(id_ue="int", clee="text", nombre="text", razon_social="text", scian="text", estrato_id="int", cvegeo_mun="text", cve_loc="text", lon="float8", lat="float8",
         coord_corregida="bool", industria_agrupada="text", act_seit="text", score_inst_parcial="int", nivel_inst_parcial="text", origen="text", id_archivo_origen="text")
stage("stg_ue", ue, T)
sql.append(f"""INSERT INTO emp.unidad_economica (id_ue, clee, nombre, razon_social, scian, estrato_id, cvegeo_mun, cve_loc, geom, coord_corregida, industria_agrupada, act_seit,
  score_inst_parcial, nivel_inst_parcial, origen, id_archivo_origen)
 SELECT id_ue, clee, nombre, razon_social, scian, estrato_id, cvegeo_mun, cve_loc, CASE WHEN lon IS NULL OR lat IS NULL THEN NULL ELSE {PUNTO} END, coord_corregida,
        industria_agrupada, act_seit, score_inst_parcial, nivel_inst_parcial, origen, id_archivo_origen FROM stg_ue;""")

# E. tier principal y correcciones (DAT-03)
tmap = {"Tier 1": 1, "Tier 2": 2, "Tier 3": 3, "Sin información": 9}
tt = pd.DataFrame(dict(id_ue=den.id_ue.astype(int), tier_id=den["Clasificación en proveeduría"].map(tmap)))
stage("stg_tier", tt, dict(id_ue="int", tier_id="int"))
sql.append("INSERT INTO emp.ue_tier (id_ue, tier_id, es_principal, fuente) SELECT id_ue, tier_id, true, 'Clasificacion en proveeduria (DENUE Enriquecido)' FROM stg_tier;")
cc = pd.DataFrame(dict(id_ue=cor.id_ue.astype(int), campo="longitud", valor_original=cor.longitud_original, valor_corregido=cor.longitud_corregida,
                       regla="punto decimal faltante: unico candidato dentro de Mexico y del municipio (corregir_coordenadas_denue.py)",
                       id_archivo_reporte="datos/calidad/DAT-03_coordenadas_corregidas.csv"))
stage("stg_cor", cc, dict(id_ue="int", campo="text", valor_original="text", valor_corregido="text", regla="text", id_archivo_reporte="text"))
sql.append("INSERT INTO emp.ue_correccion (id_ue, campo, valor_original, valor_corregido, regla, id_archivo_reporte) SELECT * FROM stg_cor;")

# F. plantas OEM (union de la base de armadoras y cat_oem)
TIPO = {"ALMACÉN/LOGÍSTICA": "ALMACEN_LOGISTICA", "CENTRO DE CAPACITACIÓN": "CENTRO_CAPACITACION", "FUERA DE CATÁLOGO": "FUERA_DE_CATALOGO"}
ENOEM = {"SÍ": "SI", "NO": "NO", "NO / POR_CONFIRMAR": "POR_CONFIRMAR"}
filas = {}
for r in cat_oem.itertuples():
    filas[int(r.id_unidad)] = dict(id_ue=int(r.id_unidad), segmento=nn(r.segmento), oem_grupo=nn(r.oem_grupo), es_planta_ensamble=(r.es_planta_ensamble == "True"),
                                   en_resumen_2026=(r.en_resumen_2026 == "True"), planta_inegi_cercana=nn(r.planta_inegi_cercana), dist_planta_inegi_km=nn(r.dist_planta_inegi_km))
for r in base.itertuples():
    d = filas.setdefault(int(r.id_ue), dict(id_ue=int(r.id_ue), en_resumen_2026=False))
    d.update(marca=nn(r.marca), tipo_instalacion=TIPO.get(nn(r.tipo_instalacion), nn(r.tipo_instalacion)), en_oem_planta=ENOEM.get(nn(r.en_oem_planta_original)),
             inicio_operaciones=nn(r.inicio_operaciones), pais_origen=nn(r.pais_origen), marca_nota=nn(r.marca_nota), nombre_unidad_narrativa=nn(r.nombre_unidad_narrativa),
             clee_nota=nn(r.clee_nota), alerta_identidad=nn(r.alerta_identidad), alerta_identidad_nivel=nn(r.alerta_identidad_nivel),
             verificacion_nota=nn(r.verificacion_nota), verificado_por=nn(r.verificado_por), verificado_en=nn(r.verificado_en))
cols_oem = ["id_ue", "marca", "oem_grupo", "segmento", "tipo_instalacion", "es_planta_ensamble", "en_oem_planta", "en_resumen_2026", "inicio_operaciones", "pais_origen",
            "planta_inegi_cercana", "dist_planta_inegi_km", "marca_nota", "nombre_unidad_narrativa", "clee_nota", "alerta_identidad", "alerta_identidad_nivel",
            "verificacion_nota", "verificado_por", "verificado_en"]
oem = pd.DataFrame([{c: f.get(c) for c in cols_oem} for f in filas.values()])
oem["inicio_operaciones"] = pd.to_numeric(oem.inicio_operaciones).astype("Int64")
stage("stg_oem", oem, dict(id_ue="int", marca="text", oem_grupo="text", segmento="text", tipo_instalacion="text", es_planta_ensamble="bool", en_oem_planta="text", en_resumen_2026="bool",
                           inicio_operaciones="int", pais_origen="text", planta_inegi_cercana="text", dist_planta_inegi_km="numeric", marca_nota="text", nombre_unidad_narrativa="text",
                           clee_nota="text", alerta_identidad="text", alerta_identidad_nivel="text", verificacion_nota="text", verificado_por="text", verificado_en="date"))
sql.append(f"INSERT INTO oem.oem_planta ({', '.join(cols_oem)}) SELECT {', '.join(cols_oem)} FROM stg_oem;")

# G. poligonos y su cruce con plantas
pp = []
for f in pol:
    p = f["properties"]
    c = shape(f["geometry"]).centroid
    pp.append(dict(fid_poligono=int(p["fid_poligono"]), cve_ent=p["cve_ent"], marca=p["marca"], centro_nombre=nn(p.get("centro_nombre")), centro_tipo=nn(p.get("centro_tipo")),
                   area_ha_declarada=nn(p.get("area_ha")), area_ha_calc=p["area_ha_calc"], fecha_sat=nn(p.get("fecha_sat")), satelite=nn(p.get("satelite")),
                   fuente_geometria=p["fuente_geometria"], gj=json.dumps(f["geometry"]), cx=c.x, cy=c.y))
pp = pd.DataFrame(pp)
stage("stg_pol", pp, dict(fid_poligono="int", cve_ent="text", marca="text", centro_nombre="text", centro_tipo="text", area_ha_declarada="numeric", area_ha_calc="numeric",
                          fecha_sat="text", satelite="text", fuente_geometria="text", gj="text", cx="float8", cy="float8"))
sql.append(f"""INSERT INTO oem.poligono_planta (fid_poligono, cve_ent, marca, centro_nombre, centro_tipo, area_ha_declarada, area_ha_calc, fecha_sat, satelite, geom, fuente_geometria, id_archivo_origen)
 SELECT fid_poligono, cve_ent, marca, centro_nombre, centro_tipo, area_ha_declarada, area_ha_calc, fecha_sat, satelite, {POLI}, fuente_geometria, 'datos/geo/empresas/armadoras_poligonos.geojson' FROM stg_pol;""")
ep = enl[enl.fid_poligono.notna() & (enl.estado_enlace != "SIN_POLIGONO")]
epd = pd.DataFrame(dict(id_ue=ep.id_ue.astype(int), fid_poligono=ep.fid_poligono.astype(float).astype(int), metodo=ep.metodo, dist_m=ep.dist_m, estado_enlace=ep.estado_enlace,
                        poligono_compartido=(ep.poligono_compartido == "True"),
                        revisado_por=ep.decidido_por.map(nn), revisado_en=ep.decidido_en.map(nn), decision_nota=ep.decision_nota.map(nn)))
stage("stg_pp", epd, dict(id_ue="int", fid_poligono="int", metodo="text", dist_m="numeric", estado_enlace="text", poligono_compartido="bool",
                          revisado_por="text", revisado_en="date", decision_nota="text"))
sql.append("INSERT INTO oem.planta_poligono (id_ue, fid_poligono, metodo, dist_m, estado_enlace, poligono_compartido, revisado_por, revisado_en, decision_nota) SELECT * FROM stg_pp;")

# H. corrida legada y enlaces
sql.append("INSERT INTO red.corrida_modelo (nombre, estado, notas) VALUES ('v2_legado','legado_sin_parametros','Importada de red_proveeduria_estimada_v2.csv. No guarda parametros, version de codigo ni hash de insumos (auditoria v2, prueba 13): no es reproducible. Distancias de 209 aristas calculadas con una longitud erronea (DAT-03).');")
red = red.assign(conf=red.confiabilidad_nodal.str.split(" ").str[0])
rd = red[["id_proveedor", "id_comprador", "tier_proveedor", "tier_comprador", "distancia_km", "flujo_estimado", "conf"]]
stage("stg_red", rd, dict(id_proveedor="int", id_comprador="int", tier_proveedor="int", tier_comprador="int", distancia_km="numeric", flujo_estimado="numeric", conf="text"))
sql.append("""INSERT INTO red.enlace_inferido (id_corrida, id_proveedor, id_comprador, tier_proveedor, tier_comprador, distancia_km, flujo_estimado, confiabilidad_nodal)
 SELECT (SELECT id_corrida FROM red.corrida_modelo WHERE nombre='v2_legado'), id_proveedor, id_comprador, tier_proveedor, tier_comprador, distancia_km, flujo_estimado, conf FROM stg_red;""")

script = TMP / "carga.sql"
script.write_text("\n".join(sql), encoding="utf-8")
cmd = a.psql.split() + ["-v", "ON_ERROR_STOP=1", "-X", "-q", "--single-transaction", "-f", str(script)]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode != 0:
    print("LA CARGA FALLO (hallazgo de calidad: un dato real no cabe en el modelo):\n" + r.stderr.strip()[-1800:])
    sys.exit(1)
print("carga completa en una transaccion")
