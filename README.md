# Geovisualizador IIEc

Visor web multiescalar del IIEc-UNAM: escalas global, nacional, estatal, metropolitana y municipal (AGEB), más los módulos institucional, de modelos de red, de red de proveeduría y de indicadores de los núcleos dinámicos (este último, con sesión iniciada).

## Abrirlo en local

Con Python 3 instalado:

- **Windows:** doble clic en `abrir_local.bat`.
- **macOS o Linux:** `sh abrir_local.sh`.

Se abre solo en el navegador. Alternativa sin Python: en VS Code, abre la carpeta que contiene `index.html`, instala la extensión **Live Server** y elige *Open with Live Server* sobre `index.html`.

Hace falta internet: las librerías (Leaflet, Chart.js, Turf, Geoman), las fuentes y los mapas base se piden en línea. No abras `index.html` con doble clic; el navegador bloquea la lectura de los `.geojson` y `.csv`.

## Dónde está cada cosa

```
index.html     entrada del visor (se queda en la raíz)
abrir_local.*  abren el visor en local (.bat para Windows, .sh para macOS y Linux)
visor/         lo que carga el navegador: js/ (nucleo, escalas, modulos), css/, img/ y tableros/ (páginas autónomas)
datos/         toda la información: geo/ (capas), tablas/, documentos/ (infografías PDF), modelos/, calidad/, manifiesto/
db/            esquema PostgreSQL/PostGIS
tools/         programas de apoyo: local/, db/, etl/, git/, archivo_debug/
tests/         pruebas del visor y de las capas
.github/       integración continua (GitHub Actions) y plantilla de PR
docs/          decisiones, arquitectura y equivalencias de rutas
```

El árbol completo, con cada subcarpeta y qué datos usa cada escala, está en [`docs/ESTRUCTURA.md`](docs/ESTRUCTURA.md).

## ¿Qué quiero cambiar?

| Quiero cambiar | Edito |
|---|---|
| La lógica o los textos de una escala | `visor/js/escalas/<escala>/` |
| Funciones compartidas, login, la guía inicial, la ubicación geográfica o la portada 3D | `visor/js/nucleo/` |
| El módulo institucional, de modelos, de red de proveeduría, de indicadores, la monografía o el manual operativo | `visor/js/modulos/` |
| El tablero «Indicadores» (visor de los núcleos dinámicos) | `visor/tableros/nucleos/`; sus datos en `datos/tablas/nucleos/`; ver [`docs/nucleos/LEEME.md`](docs/nucleos/LEEME.md) |
| Colores, tamaños o diseño | `visor/css/` |
| Un logo, un ícono o un diagrama | `visor/img/<tipo>/` |
| Una capa del mapa | `datos/geo/<tema>/` |
| Una tabla | `datos/tablas/<tema>/` |
| Agregar o reemplazar la infografía PDF de una planta | copia `<Marca>_ID<id_ue>.pdf` a `datos/documentos/infografias_armadoras/` y ejecuta `python3 tools/etl/indexar_infografias.py` |
| Las referencias APA 7 que lleva la monografía | `datos/tablas/referencia/fuentes_visor.json` (solo con lo que el visor ya cita en pantalla; si falta autor o año, la entrada se marca `completa: false`) |
| Las cajas y centros de las entidades y zonas metropolitanas | `python3 tools/etl/generar_ubicaciones.py` (escribe `datos/tablas/referencia/ubicaciones.json`) |
| El contorno de la portada 3D o el mapa de localización de la monografía | `python3 tools/etl/generar_contorno_nacional.py` |
| Un modelo de red (ICIO, red de proveeduría) | `datos/modelos/` |
| Un reporte de calidad de datos | `datos/calidad/` |
| El esquema de la base de datos | `db/migraciones/` (una migración nueva; las aplicadas no se editan) |
| Un proceso de limpieza o conciliación de datos | `tools/etl/` |

Después de cambiar un dato, actualiza su huella con `python3 tools/git/manifiesto.py generar` y comprueba con `python3 tools/git/manifiesto.py verificar`. Las reglas de contribución están en [`CONTRIBUTING.md`](CONTRIBUTING.md).

## ¿Buscas un archivo de la versión anterior?

La 0.2.0 solo reubicó archivos. [`docs/EQUIVALENCIAS_RUTAS_v0.1.2_v0.2.0.csv`](docs/EQUIVALENCIAS_RUTAS_v0.1.2_v0.2.0.csv) dice dónde quedó cada uno.
