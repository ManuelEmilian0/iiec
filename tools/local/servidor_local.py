"""Abre el Geovisualizador en local, en Windows, macOS o Linux. Solo necesita Python 3.8 o posterior.

    python tools/local/servidor_local.py [--puerto 5500] [--sin-navegador]

Sirve la carpeta del repositorio en http://127.0.0.1 (no es visible desde otros equipos). Se detiene con Ctrl+C.
"""
import argparse
import functools
import http.server
import pathlib
import sys
import webbrowser

RAIZ = pathlib.Path(__file__).resolve().parents[2]


class Manejador(http.server.SimpleHTTPRequestHandler):
    # Tipos fijos: en Windows el registro puede asociar .js a text/plain y el navegador lo rechaza.
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".geojson": "application/geo+json",
        ".csv": "text/csv", ".svg": "image/svg+xml", ".pdf": "application/pdf",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")      # siempre la versión actual de los archivos
        super().end_headers()

    def log_message(self, formato, *args):
        if len(args) > 1 and str(args[1]).startswith(("4", "5")):     # solo errores
            super().log_message(formato, *args)


class Servidor(http.server.ThreadingHTTPServer):
    allow_reuse_address = sys.platform != "win32"          # en Windows permitiría dos servidores en el mismo puerto


def crear_servidor(puerto):
    manejador = functools.partial(Manejador, directory=str(RAIZ))
    for p in range(puerto, puerto + 20):
        try:
            return Servidor(("127.0.0.1", p), manejador)
        except OSError:
            continue
    sys.exit(f"No hay un puerto libre entre {puerto} y {puerto + 19}. Prueba con --puerto 8800")


def main():
    ap = argparse.ArgumentParser(description="Abre el Geovisualizador en local")
    ap.add_argument("--puerto", type=int, default=5500)
    ap.add_argument("--sin-navegador", action="store_true")
    args = ap.parse_args()
    if not (RAIZ / "index.html").is_file():
        sys.exit(f"No encuentro index.html en {RAIZ}. Descomprime el ZIP completo antes de abrirlo.")
    servidor = crear_servidor(args.puerto)
    url = f"http://127.0.0.1:{servidor.server_port}/"
    print(f"Geovisualizador IIEc en {url}\nDeja esta ventana abierta. Para detenerlo: Ctrl+C", flush=True)
    if not args.sin_navegador:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
