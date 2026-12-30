#!/usr/bin/env python3
"""
Genera datos/tablas/referencia/poblacion_estatal.json: población de las 32 entidades (POB_TOTAL de datos/geo/limites/nacional/Region_nacional_2026.geojson)
más las zonas metropolitanas que ya trae el archivo, todas con la clave de claveEntidad() de escala_global.js
(mayúsculas, sin acentos, sin «de Zaragoza», «de Ocampo» ni «de Ignacio de la Llave»).

El visor lee este archivo para la tarjeta de población de las escalas estatal y metropolitana. Se detiene sin escribir si una
entidad que el archivo ya traía difiere de la cifra del GeoJSON. Las zonas metropolitanas no salen del GeoJSON: se conservan.

Uso: python3 tools/etl/poblacion_estatal.py [--raiz .]
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

ALIAS = {"MEXICO": "ESTADO DE MEXICO", "CDMX": "CIUDAD DE MEXICO", "DISTRITO FEDERAL": "CIUDAD DE MEXICO"}


def clave_entidad(nombre):
    sin_acentos = "".join(c for c in unicodedata.normalize("NFD", nombre.upper()) if unicodedata.category(c) != "Mn")
    clave = re.sub(r" DE (ZARAGOZA|OCAMPO|IGNACIO DE LA LLAVE|ARTEAGA)$", "", sin_acentos.strip())
    return ALIAS.get(clave, clave)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--raiz", default=".", type=Path)
    raiz = ap.parse_args().raiz
    ruta = raiz / "datos" / "tablas" / "referencia" / "poblacion_estatal.json"

    actual = {clave_entidad(k): v for k, v in json.loads(ruta.read_text(encoding="utf-8")).items()}
    entidades = {}
    for f in json.loads((raiz / "datos" / "geo" / "limites" / "nacional" / "Region_nacional_2026.geojson").read_text(encoding="utf-8"))["features"]:
        entidades[clave_entidad(f["properties"]["NOMGEO"])] = int(f["properties"]["POB_TOTAL"])
    if len(entidades) != 32:
        raise SystemExit(f"Region_nacional_2026 trae {len(entidades)} entidades distintas, no 32")
    difieren = {k: (actual[k], v) for k, v in entidades.items() if k in actual and actual[k] != v}
    if difieren:
        raise SystemExit(f"cifras distintas entre poblacion_estatal.json y Region_nacional_2026: {difieren}")

    zonas = {k: v for k, v in actual.items() if k not in entidades}
    salida = {**dict(sorted(entidades.items())), **dict(sorted(zonas.items()))}
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(f"{len(entidades)} entidades y {len(zonas)} zonas metropolitanas en {ruta}")


if __name__ == "__main__":
    main()
