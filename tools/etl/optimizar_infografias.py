#!/usr/bin/env python3
"""
Optimiza las infografias PDF de las plantas armadoras: recomprime como JPEG las imagenes grandes (la imagen satelital sin comprimir
pesa ~4.5 MB de los ~5.5 MB de cada PDF). El texto, los logos, las miniaturas y el resto de objetos no se tocan.

Cada PDF se comprueba contra su original antes de escribirse: mismo numero de paginas, mismo texto y menor peso. Si alguna
comprobacion falla, el PDF se copia sin cambios y se avisa. Los originales no se modifican.

Uso: python3 tools/etl/optimizar_infografias.py ORIGEN [--destino datos/documentos/infografias_armadoras] [--calidad 85]
Requiere: pikepdf, pypdf, Pillow.
"""
import argparse
import io
import shutil
from pathlib import Path

import pikepdf
from pikepdf import Name, PdfImage
from pypdf import PdfReader

UMBRAL_BYTES = 500_000          # solo se recomprimen las imagenes cuyo flujo supera este peso
FILTROS_CON_PERDIDA = ("/DCTDecode", "/JPXDecode")


def texto(ruta):
    return [p.extract_text() or "" for p in PdfReader(str(ruta)).pages]


def optimizar(origen, destino, calidad):
    """Escribe destino y devuelve el numero de imagenes recomprimidas."""
    n = 0
    with pikepdf.open(origen) as pdf:
        for obj in pdf.objects:
            if not isinstance(obj, pikepdf.Stream) or obj.get("/Subtype") != "/Image":
                continue
            if len(obj.read_raw_bytes()) < UMBRAL_BYTES or str(obj.get("/Filter", "")) in FILTROS_CON_PERDIDA:
                continue
            buf = io.BytesIO()
            PdfImage(obj).as_pil_image().convert("RGB").save(buf, "JPEG", quality=calidad, optimize=True)
            obj.write(buf.getvalue(), filter=Name.DCTDecode, decode_parms=None)
            n += 1
        pdf.save(destino, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate, deterministic_id=True)
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("origen", type=Path, help="carpeta con los PDF originales (se buscan tambien en subcarpetas)")
    ap.add_argument("--destino", type=Path, default=Path("datos/documentos/infografias_armadoras"))
    ap.add_argument("--calidad", type=int, default=85, help="calidad JPEG 1-95 (85 por defecto)")
    args = ap.parse_args()

    originales = sorted(args.origen.rglob("*.pdf"))
    if not originales:
        raise SystemExit(f"No hay PDF en {args.origen}")
    args.destino.mkdir(parents=True, exist_ok=True)
    antes = despues = 0
    avisos = []
    for pdf in originales:
        salida = args.destino / pdf.name
        n = optimizar(pdf, salida, args.calidad)
        problema = None
        if len(PdfReader(str(salida)).pages) != len(PdfReader(str(pdf)).pages):
            problema = "cambia el numero de paginas"
        elif texto(salida) != texto(pdf):
            problema = "cambia el texto"
        elif salida.stat().st_size >= pdf.stat().st_size:
            problema = "no reduce el peso"
        if problema:
            shutil.copyfile(pdf, salida)
            avisos.append(f"{pdf.name}: {problema}; se copia sin cambios")
        antes += pdf.stat().st_size
        despues += salida.stat().st_size
        print(f"{pdf.name:<42} {pdf.stat().st_size / 1e6:6.2f} MB -> {salida.stat().st_size / 1e6:5.2f} MB  ({n} imagen/es recomprimida/s)")
    print(f"\n{len(originales)} PDF: {antes / 1e6:.1f} MB -> {despues / 1e6:.1f} MB")
    for a in avisos:
        print("AVISO", a)
    if avisos:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
