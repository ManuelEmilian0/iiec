#!/usr/bin/env python3
"""
Manifiesto sha256 de los archivos de datos versionados (DAT-01/DAT-02: saber SIEMPRE que version de cada dato esta en el repositorio).
  python3 tools/git/manifiesto.py generar     # reescribe datos/manifiesto/MANIFIESTO.csv
  python3 tools/git/manifiesto.py verificar   # falla si algun dato cambio, aparecio o desaparecio sin actualizar el manifiesto
Un cambio de datos es intencional solo si el manifiesto cambia en el MISMO commit (lo exige el hook pre-commit y el CI).
"""
import csv
import hashlib
import pathlib
import sys
RAIZ = pathlib.Path(__file__).resolve().parents[2]
PATRONES = ["datos/geo/**/*.geojson", "datos/geo/**/*.json", "datos/tablas/**/*.csv", "datos/tablas/**/*.xlsx", "datos/tablas/**/*.json",
            "datos/modelos/tablas/*", "datos/calidad/*.csv", "datos/documentos/**/*.pdf"]
SALIDA = RAIZ / "datos" / "manifiesto" / "MANIFIESTO.csv"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def actual():
    archivos = sorted({p for pat in PATRONES for p in RAIZ.glob(pat) if p.is_file()})
    return {p.relative_to(RAIZ).as_posix(): (sha(p), p.stat().st_size) for p in archivos}

def leer():
    if not SALIDA.exists():
        return {}
    with open(SALIDA, encoding="utf-8", newline="") as f:
        return {r["ruta"]: (r["sha256"], int(r["bytes"])) for r in csv.DictReader(f)}

if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "verificar"
    ahora = actual()
    if modo == "generar":
        SALIDA.parent.mkdir(exist_ok=True)
        with open(SALIDA, "w", encoding="utf-8", newline="\n") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["ruta", "sha256", "bytes"])
            for r, (h, b) in ahora.items():
                w.writerow([r, h, b])
        print(f"manifiesto escrito: {len(ahora)} archivos")
        sys.exit(0)
    previo = leer()
    nuevos = sorted(set(ahora) - set(previo))
    faltan = sorted(set(previo) - set(ahora))
    cambian = sorted(r for r in set(ahora) & set(previo) if ahora[r][0] != previo[r][0])
    for etiqueta, lista in (("NUEVOS sin registrar", nuevos), ("ELIMINADOS sin registrar", faltan), ("MODIFICADOS sin registrar", cambian)):
        for r in lista:
            print(f"  {etiqueta}: {r}")
    if nuevos or faltan or cambian:
        print("El manifiesto no coincide con los datos. Si el cambio es intencional: python3 tools/git/manifiesto.py generar")
        sys.exit(1)
    print(f"manifiesto OK ({len(ahora)} archivos)")
