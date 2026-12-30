# Estructura del repositorio (v0.5.1)

La versión 0.2.0 reubicó los archivos en `visor/` y `datos/` sin cambiar su contenido; la equivalencia exacta de cada archivo está en [`EQUIVALENCIAS_RUTAS_v0.1.2_v0.2.0.csv`](EQUIVALENCIAS_RUTAS_v0.1.2_v0.2.0.csv). La versión 0.3.0 agrega las infografías PDF de las plantas armadoras (`datos/documentos/`) y el módulo que las muestra. La versión 0.5.0 agrega el tablero «Indicadores» (visor de los núcleos dinámicos): `visor/tableros/nucleos/`, `datos/tablas/nucleos/` y `docs/nucleos/`.

## Reglas del árbol

1. **Una carpeta por tipo de cosa:** el código del visor vive en `visor/`, la información en `datos/`, el esquema de base de datos en `db/`, los programas de apoyo en `tools/` y las pruebas en `tests/`.
2. **Un archivo vive una sola vez.** Si varias escalas piden la misma capa, la capa se guarda por su tema (`datos/geo/empresas/`), no por la escala que la usa. La tabla «Qué datos usa cada escala» dice quién la pide.
3. **`index.html` se queda en la raíz.** Live Server y cualquier servidor estático lo buscan ahí.
4. **Nombres de carpeta en minúsculas, sin acentos ni espacios.** Los archivos conservan su nombre, salvo cuatro con espacio o acento (ver al final).

## Árbol

```
index.html                  Entrada del visor (se abre desde aquí)
README.md                   Mapa rápido: dónde cambiar cada cosa
CHANGELOG.md  CONTRIBUTING.md
abrir_local.bat  abrir_local.sh   Abren el visor en local
.github/                    Integración continua (workflows/ci.yml) y plantilla de PR
pytest.ini  .gitattributes  .gitignore  .githooks/

visor/                      Todo lo que carga el navegador
├─ js/
│  ├─ nucleo/               utils.js, auth.js, onboarding.js, ubicacion.js, portada3d.js   (lo que usan todas las escalas)
│  ├─ escalas/
│  │  ├─ global/            escala_global.js
│  │  ├─ nacional/          escala_nacional_v1.js
│  │  ├─ estatal/           escala_estatal.js
│  │  ├─ metropolitana/     escala_metropolitana.js
│  │  └─ municipal/         escala_municipal.js, armadoras_poligonos.js, ian_dashboard.js
│  └─ modulos/              institucional.js, modelos.js, red_proveeduria.js, infografias_armadoras.js,
│                           monografia.js, manual_operativo.js, indicadores.js
├─ tableros/                Páginas autónomas que el visor muestra en un marco (cada una con su propio código)
│  └─ nucleos/              index.html, dash-runtime.js, tokens.css, vz.css, vz-*.js y vendor/d3.min.js:
│                           visor «Desenvolvimiento y articulación de los núcleos dinámicos de México»
├─ css/                     style.css (importa a los demás), layout, map_controls,
│                           cards_dashboard, modelos, onboarding, infografias, monografia, manual, indicadores
└─ img/
   ├─ logos/                logo_iiec.png, logo_unam.png
   ├─ iconos/               favicon_multiescalar.png, layers_icon.png
   ├─ modelos/              diagramas conceptuales de la pestaña «Modelos»
   └─ vulnerabilidad/       Vuln_Hogar.png, Vuln_Urbana.png, Vuln_oportunidades.png

datos/                      Toda la información
├─ geo/                     Capas GeoJSON que dibuja el mapa
│  ├─ limites/
│  │  ├─ nacional/          Region_nacional_2026.geojson (32 entidades con población),
│  │  │                     Contorno_nacional_simplificado.geojson (portada 3D) y
│  │  │                     Entidades_simplificadas.geojson (mapa de localización de la monografía)
│  │  ├─ municipal/         Limites_Municipales, Limite_municipal_opt, Limite_municipal_CDMX
│  │  │                     y los 8 Limites_Municipales_<región>.geojson
│  │  └─ ageb/              region_Norte, region_Centro, region_Occidente y CDMX
│  ├─ empresas/             denue, Vinculacion_empresas_DENUE_2026, armadoras,
│  │                        armadoras_poligonos.geojson y armadoras_poligonos/ (25 plantas)
│  ├─ red_proveeduria/      red_proveeduria_nodos y red_proveeduria_enlaces_top5
│  ├─ flujos/               mundial.geojson y nacional.geojson (líneas origen-destino)
│  └─ analisis/             isocronas.geojson, Isocronas_Automotriz_NAL.qmd
│     └─ tijuana/           levantamiento, Equipamiento_Tijuana, limite_delegacional_Tijuana
├─ tablas/                  CSV, JSON y XLSX
│  ├─ empresas/             empresas, DENUE_Enriquecido, INEGI_DENUE_14092026, Censo_economico_2024, ...
│  ├─ armadoras/            base normalizada, decisiones, enlace a polígonos, verificaciones, Resumen_OEM,
│  │                        infografias_indice.json (catálogo de las infografías PDF)
│  ├─ indices/              IC_AUTOMOTRIZ/ELECTRICA/ELECTRONICA/SEIT, Indice_superior_*, ian_instrumentos
│  ├─ referencia/           REGIONES, poblacion_estatal, finanzas_federales_2025, monografias, Variables_a_utilizar,
│  │                        ubicaciones.json (32 entidades y 3 zonas: caja y centro) y
│  │                        fuentes_visor.json (referencias APA 7 de la monografía)
│  ├─ nucleos/              12 conjuntos {rows, meta} del tablero «Indicadores» (valores, socios, cadenas, ramas, mip_*, ...)
│  └─ red_proveeduria/      red_proveeduria_estimada_v2.csv
├─ modelos/                 Modelos de red (ICIO y red de proveeduría)
│  ├─ geo/                  ICIO_DATA_1995 ... 2022 (.geojson)
│  ├─ tablas/               ICIO_DATA_<año>.parquet, red_proveeduria_*.parquet, cat_oem, resumen_red_por_oem
│  ├─ codigos/              main.py, red_proveeduria.py, rpg_louvain.py, requirements.txt
│  └─ docs/                 auditoría de la red y diagrama ER del dataset
├─ documentos/              Documentos que el visor muestra o entrega para descargar
│  └─ infografias_armadoras/  <Marca>_ID<id_ue>.pdf, una por planta (31)
├─ calidad/                 Reportes de calidad de datos (DAT-01, DAT-03, DAT-08, inventarios, reparaciones)
└─ manifiesto/              MANIFIESTO.csv (sha256 de cada dato versionado)

db/                         Esquema PostgreSQL/PostGIS: migraciones/, semillas/, pruebas/, docs/
tools/                      Programas de apoyo
├─ db/                      aplicar migraciones, cargar datos reales, generar diccionario
├─ etl/                     auditoría, reparación, conciliación y normalización de datos;
│                           optimizar_infografias.py e indexar_infografias.py (infografías PDF),
│                           generar_ubicaciones.py y generar_contorno_nacional.py (ubicaciones y mapas esquemáticos)
├─ local/                   servidor_local.py (lo usan abrir_local.bat y abrir_local.sh)
├─ git/                     manifiesto.py (generar y verificar el manifiesto)
└─ archivo_debug/           Scripts puntuales de depuración y parcheo; no se mantienen
tests/                      Pruebas del visor (Playwright) y de las capas
docs/                       Decisiones, arquitectura de datos y de Git, equivalencias de rutas
└─ nucleos/                 Documento de traslado del visor de los núcleos, esquema e inventarios, y LEEME.md (paquete → repositorio)
```

## Qué datos usa cada escala

Generado leyendo las rutas que cada archivo de `visor/js/` carga.

| Archivo | Capas (`datos/geo/…`) | Tablas y modelos |
|---|---|---|
| `escalas/global/` | `flujos/mundial`, `flujos/nacional`, `limites/nacional/Region_nacional_2026`, `empresas/armadoras` | `tablas/referencia/monografias.json`, `poblacion_estatal.json` |
| `escalas/nacional/` | `empresas/denue`, `limites/municipal/Limites_Municipales`, `limites/nacional/Region_nacional_2026` | `tablas/empresas/empresas.csv`, `Censo_economico_2024.csv`; `tablas/indices/IC_<industria>.csv`; `tablas/referencia/finanzas_federales_2025.json`, `monografias.json` |
| `escalas/estatal/` | `analisis/isocronas`, `empresas/denue`, `armadoras` y `Vinculacion_empresas_DENUE_2026`, `limites/municipal/Limites_Municipales_<región>` (8 archivos) | `tablas/indices/Indice_superior_temporal.csv`, `tablas/referencia/REGIONES.csv` |
| `escalas/metropolitana/` | `analisis/isocronas`, `empresas/denue`, `armadoras` y `Vinculacion_empresas_DENUE_2026`; reutiliza los AGEB regionales que define la escala municipal | `tablas/referencia/poblacion_estatal.json` |
| `escalas/municipal/` | `limites/ageb/` (3 regiones y `CDMX`), `analisis/tijuana/` (3 capas), `empresas/armadoras`, `empresas/armadoras_poligonos` | `tablas/armadoras/armadoras_enlace_poligonos.csv`, `tablas/indices/ian_instrumentos.json`, `tablas/armadoras/infografias_indice.json` y los PDF de `documentos/infografias_armadoras/` (vía `modulos/infografias_armadoras.js`) |
| `nucleo/utils.js` | `limites/municipal/Limite_municipal_opt` y `Limite_municipal_CDMX`, `empresas/armadoras` | — |
| `modulos/institucional.js` | — | `tablas/indices/IC_<industria>.csv`, `Indice_superior_temporal.csv` |
| `modulos/modelos.js` | — | `modelos/geo/ICIO_DATA_<año>.geojson` |
| `modulos/red_proveeduria.js` | `red_proveeduria/` (nodos y enlaces top 5) | `tablas/armadoras/infografias_indice.json` y los PDF de `documentos/infografias_armadoras/` (vía `modulos/infografias_armadoras.js`) |
| `modulos/infografias_armadoras.js` | `empresas/armadoras_poligonos.geojson` | `tablas/armadoras/infografias_indice.json`; PDF en `datos/documentos/infografias_armadoras/` |
| `nucleo/ubicacion.js` | `limites/nacional/Region_nacional_2026` (solo para resaltar una entidad) | `tablas/referencia/ubicaciones.json` |
| `nucleo/portada3d.js` | `flujos/mundial`, `limites/nacional/Contorno_nacional_simplificado` | — (librería three.js r128 desde CDN) |
| `modulos/monografia.js` | `limites/nacional/Entidades_simplificadas` | `tablas/referencia/fuentes_visor.json`, `ubicaciones.json`; logotipos de `visor/img/logos/`; librerías html2canvas y jsPDF 2.5.1 desde CDN |
| `modulos/manual_operativo.js` | — | — (recorre componentes del visor; no carga datos) |
| `modulos/indicadores.js` | — | — (solo asigna el `src` del marco la primera vez que se abre la sección) |
| `tableros/nucleos/index.html` (en un marco) | — | los 12 conjuntos de `tablas/nucleos/` (`socios_grupos` y `mip_actividad` solo al abrir el capítulo o la pestaña que los usa); d3 7.9.2 local |

## Cómo agregar algo nuevo

- **Una capa:** colócala en `datos/geo/<tema>/`. Cárgala desde el JS de la escala que la usa con la ruta completa (`'datos/geo/<tema>/<archivo>.geojson'`). Registra su hash con `python3 tools/git/manifiesto.py generar`.
- **Una tabla:** colócala en `datos/tablas/<tema>/` y registra el hash igual que una capa.
- **Una escala nueva:** crea `visor/js/escalas/<escala>/`, agrega su `<script>` en `index.html` y anota en la tabla de arriba qué datos usa.
- **Un módulo nuevo:** crea el archivo en `visor/js/modulos/` y agrega su `<script>` en `index.html`.
- **Un tablero nuevo (página autónoma):** colócalo en `visor/tableros/<nombre>/` con sus propias librerías y apunta sus rutas de datos a `datos/tablas/<tema>/` (desde `visor/tableros/<nombre>/` son `../../../datos/...`). Se muestra en un marco con un módulo como `visor/js/modulos/indicadores.js`. El hook de pre-commit y el CI revisan la sintaxis de sus `.js`.
- **Una infografía de planta:** copia el PDF, nombrado `<Marca>_ID<id_ue>.pdf`, a `datos/documentos/infografias_armadoras/` y ejecuta `python3 tools/etl/indexar_infografias.py`. El programa valida que el `id_ue` exista en la base normalizada, que el polígono de la base coincida con el GeoJSON y que no haya dos PDF para la misma planta; si algo falla, no escribe el catálogo. Para reducir el peso de un PDF nuevo usa antes `python3 tools/etl/optimizar_infografias.py ORIGEN`.
- **Una imagen:** colócala en la subcarpeta que corresponda de `visor/img/`. En CSS, la ruta es relativa al archivo `.css` (`../img/…`).

El manifiesto cubre `datos/geo/`, `datos/tablas/`, `datos/modelos/tablas/`, `datos/calidad/` y los PDF de `datos/documentos/` (170 archivos: los 122 de la 0.2.0, los 31 PDF, el catálogo `infografias_indice.json`, las 4 tablas de la 0.4.0 y los 12 conjuntos de `datos/tablas/nucleos/`). No cubre `datos/modelos/geo/`, como tampoco cubría `Modelos/carto/`.

## Cambios que no son solo de carpeta

- **Cuatro archivos cambian de nombre** (espacios o acento):
  - `DENUE Enriquecido.csv` → `DENUE_Enriquecido.csv`
  - `Variables a utilizar.xlsx` → `Variables_a_utilizar.xlsx`
  - `Proceso de Geointeligencia Multiescalar.png` → `Proceso_de_Geointeligencia_Multiescalar.png`
  - `Modelo_Comunicación_Cartografica.png` → `Modelo_Comunicacion_Cartografica.png`
- **Dos archivos se eliminan por estar duplicados:** `Modelos/carto/red_proveeduria_nodos.geojson` y `Modelos/carto/red_proveeduria_enlaces_top5.geojson` eran idénticos byte a byte a los de `carto/`. Se conserva una sola copia en `datos/geo/red_proveeduria/`, que es la que lee el visor y la que escribe `datos/modelos/codigos/red_proveeduria.py`.
- **`datos/modelos/codigos/red_proveeduria.py`** calcula la raíz del repositorio con `parents[3]` (antes `parents[2]`) porque la carpeta está un nivel más adentro.
- **`debug/`** pasa a `tools/archivo_debug/` sin borrar nada.
- **Documentos históricos:** `CHANGELOG.md`, `docs/DECISIONES_2026-12-09.md`, `datos/modelos/docs/` y los reportes de `datos/calidad/` conservan las rutas de su fecha. Para ubicar un archivo antiguo, usa el CSV de equivalencias.
