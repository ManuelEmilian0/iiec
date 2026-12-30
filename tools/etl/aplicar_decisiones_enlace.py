#!/usr/bin/env python3
"""
Aplica las decisiones humanas sobre los cruces planta-poligono de datos/tablas/armadoras/armadoras_decisiones_enlace.csv.

Efecto, sin tocar ninguna geometria:
  1. datos/tablas/armadoras/armadoras_enlace_poligonos.csv: estado_enlace pasa a estado_nuevo y se registran decidido_por, decidido_en y decision_nota.
  2. datos/geo/empresas/armadoras_poligonos.geojson y datos/geo/empresas/armadoras_poligonos/*.geojson: se actualiza la propiedad enlace_estado de los poligonos.
     Es la union ordenada, separada por '; ', de los estados de sus unidades vinculadas, o SIN_UE_VINCULADA si no tiene ninguna.

Los GeoJSON salen del controlador GDAL; se reemplaza solo el texto de enlace_estado para no reformatear nada mas.
Se detiene sin escribir si cambiaria el estado de un poligono que ninguna decision menciona. Es idempotente.

Uso: python3 tools/etl/aplicar_decisiones_enlace.py [--raiz .]
"""
import argparse
import csv
import json
import re
from pathlib import Path

ESTADOS = {"CONFIRMADO", "CONFIRMADO_ESPACIAL", "PROBABLE_REVISAR"}
COLUMNAS_DECISION = ("decidido_por", "decidido_en", "decision_nota")


def leer_csv(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def escribir_csv(ruta, campos, filas):
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, lineterminator="\n")
        w.writeheader()
        w.writerows(filas)


def fid_de(fila):
    """fid_poligono de un cruce como entero, o None si el cruce no tiene poligono (el CSV lo guarda como flotante: '12.0')."""
    return int(float(fila["fid_poligono"])) if fila["fid_poligono"] else None


def estado_poligono(filas, fid):
    estados = {r["estado_enlace"] for r in filas if fid_de(r) == fid and r["estado_enlace"] != "SIN_POLIGONO"}
    return "; ".join(sorted(estados)) or "SIN_UE_VINCULADA"


def aplicar_decisiones(filas, decisiones):
    """Modifica filas en su lugar; devuelve los cruces cuyo estado cambio como (id_ue, antes, despues)."""
    por_id = {int(r["id_ue"]): r for r in filas}
    cambios = []
    for d in decisiones:
        if d["estado_nuevo"] not in ESTADOS:
            raise SystemExit(f"estado_nuevo invalido para id_ue {d['id_ue']}: {d['estado_nuevo']}")
        fila = por_id.get(int(d["id_ue"]))
        if fila is None:
            raise SystemExit(f"id_ue {d['id_ue']} no esta en el enlace")
        if fid_de(fila) != int(d["fid_poligono"]):
            raise SystemExit(f"id_ue {d['id_ue']}: el cruce actual es con el poligono {fila['fid_poligono']!r}, no con {d['fid_poligono']}")
        if fila["estado_enlace"] != d["estado_nuevo"]:
            cambios.append((d["id_ue"], fila["estado_enlace"], d["estado_nuevo"]))
            fila["estado_enlace"] = d["estado_nuevo"]
        fila["decidido_por"], fila["decidido_en"], fila["decision_nota"] = d["decidido_por"], d["decidido_en"], d["nota"]
    return cambios


def actualizar_poligonos(ruta, filas, fids_decididos):
    """Devuelve el texto actualizado de un GeoJSON de poligonos y cuantos enlace_estado cambiaron."""
    with open(ruta, encoding="utf-8", newline="") as f:
        texto = f.read()
    cambiados = 0
    for ft in json.loads(texto)["features"]:
        fid = int(ft["properties"]["fid_poligono"])
        nuevo = estado_poligono(filas, fid)
        patron = re.compile(rf'("fid_poligono": {fid},[^}}]*?"enlace_estado": ")([^"]*)(")')
        m = patron.search(texto)
        if m is None:
            raise SystemExit(f"No se encontro enlace_estado del poligono {fid} en {ruta}")
        if m.group(2) == nuevo:
            continue
        if fid not in fids_decididos:
            raise SystemExit(f"El poligono {fid} cambiaria de '{m.group(2)}' a '{nuevo}' sin que una decision lo mencione ({ruta})")
        texto = texto[:m.start(2)] + nuevo + texto[m.end(2):]
        cambiados += 1
    json.loads(texto)
    return texto, cambiados


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--raiz", default=".", type=Path)
    raiz = ap.parse_args().raiz

    ruta_enlace = raiz / "datos" / "tablas" / "armadoras" / "armadoras_enlace_poligonos.csv"
    filas = leer_csv(ruta_enlace)
    campos = list(filas[0])
    for c in COLUMNAS_DECISION:
        if c not in campos:
            campos.append(c)
            for r in filas:
                r[c] = ""

    decisiones = leer_csv(raiz / "datos" / "tablas" / "armadoras" / "armadoras_decisiones_enlace.csv")
    cambios = aplicar_decisiones(filas, decisiones)
    fids_decididos = {int(d["fid_poligono"]) for d in decisiones}

    archivos = [raiz / "datos" / "geo" / "empresas" / "armadoras_poligonos.geojson", *sorted((raiz / "datos" / "geo" / "empresas" / "armadoras_poligonos").glob("*.geojson"))]
    textos = {}
    for ruta in archivos:
        texto, n = actualizar_poligonos(ruta, filas, fids_decididos)
        if n:
            textos[ruta] = (texto, n)

    escribir_csv(ruta_enlace, campos, filas)
    for ruta, (texto, _) in textos.items():
        with open(ruta, "w", encoding="utf-8", newline="") as f:
            f.write(texto)
    print(f"cruces cambiados: {cambios}")
    print(f"enlace_estado actualizado en {sum(n for _, n in textos.values())} poligonos ({len(textos)} archivos)")


if __name__ == "__main__":
    main()
