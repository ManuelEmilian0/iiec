#!/usr/bin/env python3
"""
Aplica las migraciones SQL de db/migraciones (V<numero>__<descripcion>.sql) en orden, cada una en una transaccion,
y registra version y checksum en meta.migracion. Las migraciones aplicadas son INMUTABLES: si cambia el checksum de una ya
aplicada, el script se detiene (para cambiar el esquema se crea una migracion nueva).

  python3 tools/db/aplicar_migraciones.py --psql "psql -h /tmp/pgsock -U postgres -d iiec_prueba" [--dir db/migraciones] [--sin-postgis]

--sin-postgis: SOLO para pruebas donde PostGIS no esta instalado. Sustituye geometry(...) por un tipo compuesto (x,y) y gist por btree,
               de modo que se prueban tablas, llaves, CHECK y vistas; la geometria real se prueba en CI con PostGIS.
"""
import argparse
import hashlib
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile

ap = argparse.ArgumentParser()
ap.add_argument("--psql", required=True, help='comando psql con la conexion, p. ej. "psql -h host -U usuario -d base"')
ap.add_argument("--dir", default="db/migraciones")
ap.add_argument("--sin-postgis", action="store_true")
ap.add_argument("--hasta", help="aplicar hasta esta version (inclusive), p. ej. V006")
a = ap.parse_args()
psql = shlex.split(a.psql)

SHIM = """
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname='geometry') THEN
  CREATE TYPE public.geometry AS (x double precision, y double precision);
  CREATE FUNCTION public.st_x(public.geometry) RETURNS double precision LANGUAGE sql IMMUTABLE AS 'SELECT ($1).x';
  CREATE FUNCTION public.st_y(public.geometry) RETURNS double precision LANGUAGE sql IMMUTABLE AS 'SELECT ($1).y';
  CREATE FUNCTION public.st_isvalid(public.geometry) RETURNS boolean LANGUAGE sql IMMUTABLE AS 'SELECT $1 IS NOT NULL';
  CREATE DOMAIN public.geom_point_4326 AS public.geometry;
  CREATE DOMAIN public.geom_polygon_4326 AS public.geometry;
  CREATE DOMAIN public.geom_multipolygon_4326 AS public.geometry;
END IF; END $$;
"""

def run(sql=None, archivo=None, capturar=False):
    cmd = psql + ["-v", "ON_ERROR_STOP=1", "-X", "-q", "-t", "-A"] + (["--single-transaction", "-f", archivo] if archivo else ["-c", sql])
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ERROR al ejecutar {'archivo ' + archivo if archivo else sql[:60]}:\n{r.stderr.strip()}")
    return r.stdout.strip() if capturar else None

def transformar(texto):
    if not a.sin_postgis:
        return texto
    texto = re.sub(r"CREATE EXTENSION IF NOT EXISTS postgis;\s*", "", texto)
    texto = re.sub(r"geometry\((\w+),\s*(\d+)\)", lambda m: f"public.geom_{m.group(1).lower()}_{m.group(2)}", texto)
    return texto.replace("USING gist", "USING btree")

if a.sin_postgis:
    run(SHIM)
archivos = sorted(pathlib.Path(a.dir).glob("V[0-9][0-9][0-9]__*.sql"))
if not archivos:
    sys.exit(f"No hay migraciones en {a.dir}")
def tiene_tabla():
    return run("SELECT to_regclass('meta.migracion') IS NOT NULL", capturar=True) == "t"


aplicadas = {}
if tiene_tabla():
    for fila in run("SELECT version || '|' || checksum FROM meta.migracion", capturar=True).splitlines():
        v, c = fila.split("|")
        aplicadas[v] = c
pendientes_registro = []
for f in archivos:
    version = f.name.split("__")[0]
    desc = f.stem.split("__", 1)[1].replace("_", " ")
    crudo = f.read_text(encoding="utf-8")
    checksum = hashlib.sha256(crudo.encode("utf-8")).hexdigest()
    if version in aplicadas:
        if aplicadas[version] != checksum:
            sys.exit(f"{version} ya estaba aplicada y su contenido cambio. Las migraciones son inmutables: crea una nueva (V0xx).")
        print(f"= {version} ya aplicada")
        continue
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as t:
        t.write(transformar(crudo))
        ruta = t.name
    run(archivo=ruta)
    pendientes_registro.append((version, desc, checksum))
    if tiene_tabla():
        for v, d, c in pendientes_registro:
            run(f"INSERT INTO meta.migracion(version, descripcion, checksum) VALUES ('{v}', '{d.replace(chr(39), '')}', '{c}') ON CONFLICT DO NOTHING")
        pendientes_registro = []
    print(f"+ {version} aplicada ({desc})")
    if a.hasta and version == a.hasta:
        break
print("migraciones al dia")
