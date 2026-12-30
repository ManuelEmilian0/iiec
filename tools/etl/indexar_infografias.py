#!/usr/bin/env python3
"""
Genera datos/tablas/armadoras/infografias_indice.json: el catalogo que usa el visor para mostrar y descargar la infografia PDF
de cada planta armadora (visor/js/modulos/infografias_armadoras.js).

Cada PDF de datos/documentos/infografias_armadoras/ se llama <Marca>_ID<id_ue>.pdf; id_ue es la llave de la Base Nacional de
Armadoras (datos/tablas/armadoras/armadoras_base_normalizada.csv). El indice agrega, por planta: marca, entidad, municipio, titulo
del PDF, polígono vinculado (de armadoras_poligonos.geojson), grupo del filtro OEM de la red de proveeduria, tamano, paginas y sha256.

Se detiene sin escribir si un PDF no sigue el nombre esperado, su id_ue no esta en la base, el poligono de la base no coincide con
el del GeoJSON o hay dos PDF para la misma planta.

Uso: python3 tools/etl/indexar_infografias.py [--raiz .]
"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

CARPETA = "datos/documentos/infografias_armadoras"
# Marca de la Base Nacional de Armadoras -> opcion del filtro "Fabricante (OEM)" de la red de proveeduria (oem_grupo).
# Las marcas que no estan aqui (Honda, Mazda, Audi, VinFast, Grech Motors, Dae Han, Angstrom) no tienen red calculada y no aparecen en ese filtro.
GRUPO_OEM = {
    "BMW": "BMW", "FORD": "Ford", "GENERAL MOTORS": "General Motors", "JAC": "JAC", "KIA": "KIA / Hyundai",
    "NISSAN": "Nissan", "STELLANTIS": "Stellantis", "TOYOTA": "Toyota", "VOLKSWAGEN": "Volkswagen",
}


def sha256(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def poligono_de_cada_ue(raiz):
    """id_ue -> fid_poligono, segun el campo ids_ue de cada poligono."""
    resultado = {}
    gj = json.loads((raiz / "datos/geo/empresas/armadoras_poligonos.geojson").read_text(encoding="utf-8"))
    for f in gj["features"]:
        for ue in re.split(r"[,; ]+", f["properties"]["ids_ue"] or ""):
            if ue:
                resultado[ue] = f["properties"]["fid_poligono"]
    return resultado


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--raiz", default=".", type=Path)
    raiz = ap.parse_args().raiz

    with (raiz / "datos/tablas/armadoras/armadoras_base_normalizada.csv").open(encoding="utf-8", newline="") as f:
        base = {r["id_ue"]: r for r in csv.DictReader(f)}
    poligono = poligono_de_cada_ue(raiz)

    filas, errores, vistos = [], [], {}
    for pdf in sorted((raiz / CARPETA).glob("*.pdf")):
        m = re.fullmatch(r"(.+)_ID(\d+)\.pdf", pdf.name)
        if not m:
            errores.append(f"{pdf.name}: el nombre no es <Marca>_ID<id_ue>.pdf")
            continue
        ue = m.group(2)
        if ue not in base:
            errores.append(f"{pdf.name}: id_ue {ue} no esta en la Base Nacional de Armadoras")
            continue
        if ue in vistos:
            errores.append(f"{pdf.name}: la planta {ue} ya tiene {vistos[ue]}")
            continue
        vistos[ue] = pdf.name
        b = base[ue]
        if b["id_poligono"] and poligono.get(ue) != int(float(b["id_poligono"])):
            errores.append(f"{pdf.name}: la base vincula el poligono {b['id_poligono']} y el GeoJSON {poligono.get(ue)}")
        lector = PdfReader(str(pdf))
        titulo = (lector.metadata.title or "").removeprefix("Monografía - ").strip() or m.group(1).replace("_", " ")
        filas.append({
            "id_ue": int(ue), "marca": b["marca"] or m.group(1).replace("_", " "), "titulo": titulo,
            "entidad": b["entidad"], "municipio": b["municipio"], "cvegeo_mun": b["cvegeo_mun"],
            "fid_poligono": poligono.get(ue), "grupo_oem": GRUPO_OEM.get(b["marca"]),
            "archivo": pdf.name, "paginas": len(lector.pages), "bytes": pdf.stat().st_size, "sha256": sha256(pdf),
        })
    if errores:
        raise SystemExit("No se escribio el indice:\n  " + "\n  ".join(errores))

    filas.sort(key=lambda r: (r["marca"], r["id_ue"]))
    salida = raiz / "datos/tablas/armadoras/infografias_indice.json"
    salida.write_text(json.dumps({"carpeta": CARPETA, "infografias": filas}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    con_grupo = sum(1 for r in filas if r["grupo_oem"])
    print(f"{salida}: {len(filas)} infografias, {con_grupo} con grupo en el filtro OEM, {sum(1 for r in filas if r['fid_poligono'])} con poligono")


if __name__ == "__main__":
    main()
