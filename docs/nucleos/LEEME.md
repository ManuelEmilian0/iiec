# Visor de los núcleos dinámicos: qué se integró y qué no

Documento de integración del paquete `paquete_traslado_visor` («Desenvolvimiento y articulación de los núcleos dinámicos de México», industria automotriz y SEIT, 2003–2025; responsable de contenido y datos: Joaquín, IIEc-UNAM). El detalle del visor, sus cálculos y sus reglas de rigor está en [`TRASLADO_visor_nucleos.md`](TRASLADO_visor_nucleos.md); este archivo solo dice **dónde quedó cada pieza en el repositorio** y qué advertencias siguen vigentes.

## Cómo se ve en el Geovisualizador

Al iniciar sesión en el acceso institucional aparece, a la derecha de «Institucional», el botón **Indicadores**. Abre el visor completo en la misma página, dentro de un marco, con sus siete capítulos, el explorador por rama y el diccionario. Sin sesión el botón no existe y la sección no se abre (`showSection('indicadores')` pide el acceso igual que «Institucional»). El visor no se descarga hasta la primera vez que se abre la sección.

## Dónde quedó cada pieza del paquete

| En el paquete | En el repositorio | Nota |
|---|---|---|
| `web/index.html` | `visor/tableros/nucleos/index.html` | Único archivo modificado: las 12 rutas de `DASH_DATASETS` apuntan a `../../../datos/tablas/nucleos/<id>.json`. |
| `web/dash-runtime.js`, `tokens.css`, `vz.css`, `vz-*.js` | `visor/tableros/nucleos/` | Byte a byte iguales a los del paquete. |
| `web/vendor/d3.min.js` (d3 7.9.2) | `visor/tableros/nucleos/vendor/d3.min.js` | Local; el visor no pide nada a internet. |
| `web/data/*.json` (12 conjuntos) | `datos/tablas/nucleos/*.json` | Con el nombre del paquete (ver «Convención de nombres»). Entran al manifiesto de datos (158 → 170 archivos). |
| `TRASLADO.md` | `docs/nucleos/TRASLADO_visor_nucleos.md` | Se renombra para no chocar con el `TRASLADO.md` de la raíz del repositorio. |
| `inventario/*.csv`, esquema | `docs/nucleos/` | `esquema_datos.csv`, `inventario_calculos.csv`, `inventario_dibujos.csv`, `inventario_parametros.csv`. |
| Marco, botón y carga diferida | `visor/js/modulos/indicadores.js`, `visor/css/indicadores.css`, `index.html`, `escala_global.js` (`showSection`) | Código nuevo del Geovisualizador. |
| Pruebas | `tests/test_99_indicadores_nucleos.py` | 11 pruebas (datos y navegador). |

**No se incluyó** (a propósito, para no versionar lo que el visor no lee): las copias en CSV de los conjuntos, `datos_territoriales/`, `pipeline/` (scripts de Python y tablas intermedias) y el `MANIFIESTO` del paquete. El repositorio tiene su propio manifiesto (`datos/manifiesto/MANIFIESTO.csv`).

## Convención de nombres

Los conjuntos conservan los nombres del paquete (`valores.json`, `socios.json`, …) porque `index.html` y la sección 5.1 del documento de traslado los citan así. No siguen la forma `Escala_Nombre_Fuente_Año` de otras tablas del repositorio. Renombrarlos exige cambiar las 12 rutas de `DASH_DATASETS` y las menciones del documento; no se hizo para mantener el visor «tal cual».

## Avisos que siguen vigentes

1. **Licencia y difusión de datos.** Según el propio documento de traslado (párrafo «Licencia y uso de datos», al final de la sección 12), las cifras derivan de información pública del INEGI, pero la base «cadenas S+C» (`cadenas.json`, 960 filas) es una elaboración propia del proyecto a partir de la descomposición de la matriz ICIO, y su difusión pública debe acordarse con el responsable del proyecto. Se integró completa por indicación del usuario («el visor funciona completo, con el repositorio publicado»); **antes de publicar el repositorio o el sitio conviene confirmar ese acuerdo con Joaquín.**
2. **El acceso institucional es simulado en el navegador.** `MOCK_USERS` (`visor/js/nucleo/auth.js`) y `sessionStorage` solo ocultan o muestran el botón; no protegen nada. Cualquier persona con la URL puede abrir `visor/tableros/nucleos/index.html` y los JSON de `datos/tablas/nucleos/` sin iniciar sesión. Si los datos deben quedar restringidos, hace falta autenticación en el servidor (fuera del alcance de esta versión).
3. **El tema (claro u oscuro) sigue al sistema operativo.** El visor usa `prefers-color-scheme` (`tokens.css`); el Geovisualizador no. Con el sistema en modo claro, el visor se ve claro dentro de un marco oscuro. Para fijar un tema se edita `visor/tableros/nucleos/tokens.css`.
4. **Los filtros del visor no cambian la URL de la página principal.** `dash-runtime.js` guarda los parámetros en el `location.hash` del propio marco (`#p={…}`); por eso no se pueden compartir por enlace y se pierden al recargar la página.

## Actualizar los datos

Los 12 JSON son salida del procesamiento del paquete (`pipeline/`, cada archivo lleva dentro el texto del script que lo generó). Cuando se publiquen datos nuevos, se regeneran allá y se copian a `datos/tablas/nucleos/`; después se actualiza el manifiesto (`python3 tools/git/manifiesto.py generar`) y se corre `pytest tests/test_99_indicadores_nucleos.py`: las pruebas recalculan las cifras de control de la sección 10 del documento de traslado y avisarán si cambian (en ese caso hay que actualizar también esas cifras en el documento).
