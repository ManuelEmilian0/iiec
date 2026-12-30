#!/usr/bin/env python3
"""
Genera el diccionario de datos (Markdown + CSV) y los diagramas entidad-relacion (Mermaid) DESDE el catalogo de la base ya migrada.
Asi la documentacion no se desfasa del esquema: si cambia una migracion, se regenera.
  python3 tools/db/generar_diccionario.py --psql "psql -h ... -d iiec_prueba" --salida db/docs
"""
import argparse
import csv
import json
import pathlib
import re
import subprocess
import sys
ap = argparse.ArgumentParser()
ap.add_argument("--psql", required=True)
ap.add_argument("--salida", required=True)
a = ap.parse_args()
SCH = ("geo", "cat", "emp", "oem", "red", "doc", "meta", "app")
_TIPOS = {"point": "Point", "polygon": "Polygon", "multipolygon": "MultiPolygon"}
def tipo_pg(t):
    """En una base sin PostGIS (pruebas) los dominios geom_<tipo>_<srid> se muestran como geometry(<Tipo>,<srid>), igual que en produccion."""
    m = re.fullmatch(r"(?:public\.)?geom_(\w+?)_(\d+)", t)
    return f"geometry({_TIPOS.get(m.group(1), m.group(1))},{m.group(2)})" if m else t
def consulta(sql):
    r = subprocess.run(a.psql.split() + ["-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-c", f"select coalesce(json_agg(t), '[]'::json) from ({sql}) t"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr)
    datos = json.loads(r.stdout)
    for fila in datos:
        if isinstance(fila, dict) and "tipo" in fila and isinstance(fila["tipo"], str) and "columna" in fila:
            fila["tipo"] = tipo_pg(fila["tipo"])
    return datos
lista = ",".join(f"'{s}'" for s in SCH)
tablas = consulta(f"""select n.nspname esquema, c.relname tabla, c.oid::int oid, obj_description(c.oid) comentario, c.relkind
  from pg_class c join pg_namespace n on n.oid=c.relnamespace where c.relkind in ('r','v') and n.nspname in ({lista}) order by 1,2""")
cols = consulta(f"""select n.nspname esquema, c.relname tabla, a.attnum, a.attname columna, format_type(a.atttypid,a.atttypmod) tipo, not a.attnotnull nulo,
  pg_get_expr(d.adbin,d.adrelid) defecto, a.attgenerated gen, a.attidentity ident, col_description(c.oid,a.attnum) comentario
  from pg_attribute a join pg_class c on c.oid=a.attrelid join pg_namespace n on n.oid=c.relnamespace left join pg_attrdef d on d.adrelid=a.attrelid and d.adnum=a.attnum
  where a.attnum>0 and not a.attisdropped and c.relkind in ('r','v') and n.nspname in ({lista}) order by 1,2,3""")
cons = consulta(f"""select n.nspname esquema, c.relname tabla, k.conname nombre, k.contype tipo, pg_get_constraintdef(k.oid) definicion,
  (select array_agg(a.attname order by x.ord) from unnest(k.conkey) with ordinality x(attnum,ord) join pg_attribute a on a.attrelid=k.conrelid and a.attnum=x.attnum) columnas,
  rn.nspname ref_esquema, rc.relname ref_tabla
  from pg_constraint k join pg_class c on c.oid=k.conrelid join pg_namespace n on n.oid=c.relnamespace left join pg_class rc on rc.oid=k.confrelid left join pg_namespace rn on rn.oid=rc.relnamespace
  where n.nspname in ({lista}) order by 1,2,4,3""")
idx = consulta(f"select schemaname esquema, tablename tabla, indexname nombre, indexdef definicion from pg_indexes where schemaname in ({lista}) order by 1,2,3")
vistas = {(t["esquema"], t["tabla"]) for t in tablas if t["relkind"] == "v"}
def por(lst, e, t):
    return [x for x in lst if x["esquema"] == e and x["tabla"] == t]


sal = pathlib.Path(a.salida)
sal.mkdir(parents=True, exist_ok=True)

# diccionario Markdown + CSV
md = ["# Diccionario de datos del geovisualizador IIEc", "",
      "Generado automaticamente desde el catalogo de PostgreSQL (`tools/db/generar_diccionario.py`). **No editar a mano**: se modifica la migracion y se regenera.", "",
      f"- Tablas: {sum(1 for t in tablas if t['relkind']=='r')} · Vistas: {len(vistas)} · Llaves foraneas: {sum(1 for c in cons if c['tipo']=='f')} · Restricciones CHECK: {sum(1 for c in cons if c['tipo']=='c')}",
      "- Convenciones: claves INEGI como texto con ceros; geometrias EPSG:4326 (lon, lat); areas y distancias metricas en EPSG:6372; fechas con zona horaria.", ""]
filas_csv = []
for esquema in SCH:
    ts = [t for t in tablas if t["esquema"] == esquema]
    if not ts:
        continue
    md += [f"## Esquema `{esquema}`", ""]
    for t in ts:
        es_vista = (esquema, t["tabla"]) in vistas
        md += [f"### {'Vista' if es_vista else 'Tabla'} `{esquema}.{t['tabla']}`", "", (t["comentario"] or "_Sin descripcion_"), ""]
        cs = por(cols, esquema, t["tabla"])
        ks = por(cons, esquema, t["tabla"])
        pk = {c for k in ks if k["tipo"] == "p" for c in k["columnas"]}
        uq = {c for k in ks if k["tipo"] == "u" and len(k["columnas"]) == 1 for c in k["columnas"]}
        fk = {k["columnas"][0]: f"{k['ref_esquema']}.{k['ref_tabla']}" for k in ks if k["tipo"] == "f" and len(k["columnas"]) == 1}
        md += ["| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |", "|---|---|---|---|---|---|"]
        for c in cs:
            clave = ", ".join(x for x in ["PK" if c["columna"] in pk else "", "UK" if c["columna"] in uq else "", f"FK→{fk[c['columna']]}" if c["columna"] in fk else ""] if x)
            gen = "GENERADA" if c["gen"] == "s" else ("IDENTIDAD" if c["ident"] else (c["defecto"] or ""))
            md.append(f"| `{c['columna']}` | {c['tipo']} | {'Si' if c['nulo'] else 'No'} | {clave} | {gen} | {(c['comentario'] or '').replace('|', '/')} |")
            reglas_col = "; ".join(re.sub(r"^CHECK \(\((.*)\)\)$", r"\1", k["definicion"]) for k in ks if k["tipo"] == "c" and k["columnas"] == [c["columna"]])
            filas_csv.append([esquema, t["tabla"], "vista" if es_vista else "tabla", c["columna"], c["tipo"], "Si" if c["nulo"] else "No", clave, gen, c["comentario"] or "", reglas_col])
        reglas = [k for k in ks if k["tipo"] in ("c", "u", "f") and not (k["tipo"] == "f" and len(k["columnas"]) == 1 and False)]
        if reglas:
            md += ["", "Reglas de integridad:", ""]
            for k in reglas:
                etiqueta = {"c": "CHECK", "u": "UNICA", "f": "FK"}[k["tipo"]]
                md.append(f"- **{etiqueta}** `{k['nombre']}`: `{k['definicion']}`")
        ixs = [i for i in por(idx, esquema, t["tabla"]) if not i["nombre"].endswith(("_pkey", "_key"))]
        if ixs:
            md += ["", "Indices:", ""] + [f"- `{i['nombre']}`: `{i['definicion'].split(' USING ')[-1]}`" for i in ixs]
        md.append("")
(sal / "DER_Diccionario_de_datos.md").write_text("\n".join(md), encoding="utf-8")
with open(sal / "DER_Diccionario_de_datos.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["esquema", "tabla", "objeto", "columna", "tipo", "nulo", "clave", "defecto_generada", "descripcion", "reglas_de_columna"])
    w.writerows(filas_csv)

# reglas de integridad de tabla (CHECK de varias columnas, UNIQUE, PK compuestas) y relaciones, para hojas de calculo
with open(sal / "DER_Reglas.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["esquema", "tabla", "tipo", "nombre", "columnas", "definicion"])
    for k in cons:
        if (k["esquema"], k["tabla"]) in vistas or k["tipo"] == "f":
            continue
        if k["tipo"] == "c" and len(k["columnas"] or []) == 1:
            continue
        w.writerow([k["esquema"], k["tabla"], {"p": "PK", "u": "UNICA", "c": "CHECK"}[k["tipo"]], k["nombre"], ",".join(k["columnas"] or []), k["definicion"]])
def _card(k, hijo_ks):
    cs = [c for c in por(cols, k["esquema"], k["tabla"]) if c["columna"] in k["columnas"]]
    pk = {c for x in hijo_ks if x["tipo"] == "p" for c in x["columnas"]}
    uno = set(k["columnas"]) == pk or any(x["tipo"] == "u" and set(x["columnas"]) == set(k["columnas"]) for x in hijo_ks)
    return ("0..1" if any(c["nulo"] for c in cs) else "1") + (":0..1" if uno else ":N")
with open(sal / "DER_Relaciones.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["tabla_padre", "cardinalidad", "tabla_hija", "llave", "nombre_fk"])
    for k in cons:
        if k["tipo"] == "f":
            w.writerow([f"{k['ref_esquema']}.{k['ref_tabla']}", _card(k, por(cons, k["esquema"], k["tabla"])), f"{k['esquema']}.{k['tabla']}", ", ".join(k["columnas"]), k["nombre"]])

# Mermaid ER (desde las FK reales)
def entidad(e, t):
    return f"{e}_{t}"
def cardinalidad(k, hijo_ks):
    cols = set(k["columnas"])
    pk_hijo = {c for x in hijo_ks if x["tipo"] == "p" for c in x["columnas"]}
    nulo = any(c["nulo"] for c in cols_hijo(k))
    uno_a_uno = cols == pk_hijo or any(x["tipo"] == "u" and set(x["columnas"]) == cols for x in hijo_ks)
    padre = "|o" if nulo else "||"
    return f"{padre}--o|" if uno_a_uno else f"{padre}--o{{"
def cols_hijo(k):
    return [c for c in por(cols, k["esquema"], k["tabla"]) if c["columna"] in k["columnas"]]
GRUPOS = {"A_nucleo_geo_cat_emp": ("geo", "cat", "emp"), "B_oem": ("oem",), "C_red_proveeduria": ("red",), "D_documentacion_metadatos_app": ("doc", "meta", "app")}
mm = ["# Diagramas entidad-relacion (generados)", "", "Generado desde las llaves foraneas reales de la base. Las tablas de otros esquemas aparecen solo con sus llaves. Regenerar con `tools/db/generar_diccionario.py`.", ""]
fks = [k for k in cons if k["tipo"] == "f"]
for nombre, esq in GRUPOS.items():
    propias = {(t["esquema"], t["tabla"]) for t in tablas if t["esquema"] in esq and t["relkind"] == "r"}
    rel = [k for k in fks if (k["esquema"], k["tabla"]) in propias and (k["ref_esquema"], k["ref_tabla"]) in {(t["esquema"], t["tabla"]) for t in tablas}]
    externas = {(k["ref_esquema"], k["ref_tabla"]) for k in rel} - propias
    mm += [f"## {nombre.replace('_', ' ')}", "", "```mermaid", "erDiagram"]
    for (e, t) in sorted(propias | externas):
        ks = por(cons, e, t)
        pk = {c for k in ks if k["tipo"] == "p" for c in k["columnas"]}
        fkc = {c for k in ks if k["tipo"] == "f" for c in k["columnas"]}
        mostrar = [c for c in por(cols, e, t) if c["columna"] in pk or (c["columna"] in fkc and (e, t) in propias) or (c["tipo"].startswith("geometry") and (e, t) in propias)]
        mm.append(f"    {entidad(e, t)} {{")
        for c in mostrar:
            tag = ", ".join(x for x in (["PK"] if c["columna"] in pk else []) + (["FK"] if c["columna"] in fkc else []))
            mm.append(f"        {c['tipo'].split('(')[0].replace(' ', '_')} {c['columna']} {tag}".rstrip())
        mm.append("    }")
    visto = set()
    for k in rel:
        hijo_ks = por(cons, k["esquema"], k["tabla"])
        clave = (k["esquema"], k["tabla"], k["ref_esquema"], k["ref_tabla"], tuple(k["columnas"]))
        if clave in visto:
            continue
        visto.add(clave)
        mm.append(f"    {entidad(k['ref_esquema'], k['ref_tabla'])} {cardinalidad(k, hijo_ks)} {entidad(k['esquema'], k['tabla'])} : \"{'+'.join(k['columnas'])}\"")
    mm += ["```", ""]
(sal / "DER_Mermaid.md").write_text("\n".join(mm), encoding="utf-8")
print(f"diccionario: {len(tablas)} objetos, {len(filas_csv)} columnas; ER: {len(fks)} llaves foraneas")
