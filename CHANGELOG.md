# Cambios notables
Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) · Versionado: [SemVer](https://semver.org/lang/es/) (0.x = Entregable 1 en consolidación).

## [Sin publicar]

## [0.5.1] · 2026-12-30 · Versión base: carpeta local iiec-main_v0.4.0
El código del visor y sus pruebas pasan a ser los de la carpeta de trabajo local, que partía de la 0.4.0 e incluía ediciones posteriores.
### Agregado
- Infografías de planta (ver y descargar) en el popup de las armadoras de las escalas que dibujan ese punto: `InfografiasArmadoras.bloqueDeArmadora()` las une por marca, municipio o entidad y, si hay varias, por cercanía al polígono.
- `abrir_local.bat`, `abrir_local.sh` y `tools/local/servidor_local.py`: abren el visor en local en cualquier equipo con Python 3.
### Cambiado
- El CI y la plantilla de PR pasan de `docs/ci_propuesto/` a `.github/`, donde GitHub los ejecuta.
- `LEEME.md` de la raíz pasa a `README.md`, para que GitHub lo muestre en la portada del repositorio.
- `datos/modelos/codigos/main.py` busca sus tablas junto al código y ya no en `C:\iiec\iiec-main`.
- Portada: el recuadro del Atlas y las cajas de importaciones y exportaciones van juntos en la esquina inferior derecha; los flujos parten del centro de México.
- El tablero «Indicadores» usa siempre el tema oscuro.
- Versiones de caché: `style.css?v=2.4` y `escala_global.js?v=3.8`.
### Eliminado
- `TRASLADO.md` de la raíz: copia idéntica de `docs/nucleos/TRASLADO_visor_nucleos.md`.
### Retirado respecto a la 0.5.0 (venía de la 0.4.1 y no está en la carpeta base)
- Botones «Monografía» e «Infografía» sobre el minimapa; «Monografía» vuelve a la barra superior y abre el cuestionario.
- Monografía directa y corrección BUG-08 (captura del mapa sin información).
- Vuelve «Descargar GeoJSON» para el usuario institucional.

## [0.5.0] · 2026-12-09 · Indicadores: visor de los núcleos dinámicos en el acceso institucional
### Agregado
- **Botón «Indicadores»** en la barra superior, a la derecha de «Institucional». Aparece al iniciar sesión (clase `.auth-hidden`: `checkAuthUI()` lo muestra al entrar y lo oculta al salir) y abre la sección `#indicadores`, que lleva el visor «Desenvolvimiento y articulación de los núcleos dinámicos de México» (industria automotriz y SEIT, 2003–2025; responsable de contenido y datos: Joaquín, IIEc-UNAM) en un marco que ocupa todo el panel: siete capítulos, explorador por rama y diccionario, con el código del paquete sin modificar.
  - `showSection('indicadores')` exige sesión igual que `'institucional'`: sin ella abre el formulario de acceso y no muestra la sección.
  - El marco se llena la primera vez que se abre la sección (`visor/js/modulos/indicadores.js`, `AppIndicadores.iniciar`): quien no entra a Indicadores no descarga el visor (≈0.5 MB de código) ni los datos (≈2.1 MB, 12 archivos; dos de ellos se piden solo al abrir el capítulo o la pestaña que los usa). Después el marco se conserva, con sus filtros.
  - Sin sesión, la página pública queda exactamente como en la 0.4.0.
- **Visor de los núcleos** como página autónoma en `visor/tableros/nucleos/` (`index.html`, `dash-runtime.js`, `tokens.css`, `vz.css`, `vz-*.js`, d3 7.9.2 local en `vendor/`). Byte a byte igual al paquete salvo las 12 rutas de `DASH_DATASETS` en `index.html`. No pide nada a internet.
- **Datos**: los 12 conjuntos `{rows, meta}` del visor en `datos/tablas/nucleos/` (cadenas 960 filas, fuentes 7, indicadores 27, mip_actividad 40, mip_bloques 18, mip_destino 10, mip_ramas 29, ramas 30, referencias 90, socios 6 383, socios_grupos 3 864, valores 4 452), con el nombre del paquete. El manifiesto de datos pasa de 158 a 170 archivos.
- **Documentación del traslado** en `docs/nucleos/`: `TRASLADO_visor_nucleos.md`, el esquema de datos y los inventarios de cálculos (14), dibujos (40) y parámetros (30), más `LEEME.md` con el mapa paquete → repositorio.
- Pruebas: `test_99_indicadores_nucleos.py` (11): los 12 conjuntos con sus filas, sin marcadores de ausencia ni rutas locales; las cifras de control de la sección 10 del documento de traslado recalculadas desde los JSON; el botón solo con sesión (entrando por el formulario real); la carga diferida; el visor dibuja sus 101 cifras vivas y sus gráficas sin errores de consola ni respuestas de error; las pestañas no tocan el hash de la página principal; cabe en el marco a 420 y 1280 px. La suite del visor pasa de 165 (0.4.1) a 176 pruebas; las 29 de BD no cambian.
### Corregido
- **Versiones de caché que la 0.4.1 no subió**: `portada3d.js` y los CSS importados por `style.css` que la 0.4.1 modificó (`map_controls.css`, `infografias.css`, `monografia.css`) conservaban su `?v=` anterior, así que el navegador podía seguir mostrando la portada o los botones de la 0.4.0 sin una recarga fuerte. Ahora `portada3d.js?v=1.1`, `map_controls.css?v=1.7`, `infografias.css?v=1.1` y `monografia.css?v=1.1`.
### Cambiado
- `.githooks/pre-commit` y `docs/ci_propuesto/ci.yml` revisan la sintaxis (`node --check`) también de `visor/tableros/*/*.js`.
- `index.html`: `style.css?v=2.3`, `escala_global.js?v=3.7`, `portada3d.js?v=1.1` y el script nuevo `indicadores.js?v=1.0`; `visor/css/style.css` importa `indicadores.css`.
### Conocido (no corregido)
- **Datos y licencia.** La base «cadenas S+C» (`cadenas.json`) es una elaboración propia del proyecto a partir de la descomposición de la matriz ICIO y, según el documento de traslado, su difusión pública debe acordarse con el responsable del proyecto. Se integró completa por indicación del usuario; confirmar ese acuerdo antes de publicar el repositorio o el sitio.
- **El acceso institucional es simulado en el navegador** (`MOCK_USERS` y `sessionStorage`): oculta el botón, no protege los archivos. La página del visor y los JSON se pueden abrir por URL sin iniciar sesión.
- El visor sigue el tema (claro u oscuro) del sistema operativo (`prefers-color-scheme`); el Geovisualizador no. Con el sistema en claro se ve claro dentro del marco oscuro.
- Los filtros del visor viven en el hash del propio marco: no se pueden compartir por enlace y se pierden al recargar la página.
- A 420 px la barra superior ya se salía por la izquierda en la 0.4.0 (los primeros botones quedan fuera de pantalla); «Indicadores» agrega un botón de unos 104 px de ancho a esa barra. No se cambió el comportamiento de la barra.
- Pendientes propios del visor (capítulo 1 con más gráficas de la MIP, panel de territorio, etc.): sección 11 de `docs/nucleos/TRASLADO_visor_nucleos.md`.

## [0.4.1] · 2026-12-09 · Monografía directa, botones sobre el minimapa y portada sin traslape
### Agregado
- **Botones «Monografía» e «Infografía» sobre el minimapa circular** (`#mapa-btn-monografia`, `#mapa-btn-infografia`). «Monografía» sale de la barra horizontal.
  - **Monografía directa**: ya no repite el cuestionario. Toma la escala, la ubicación, el tipo de análisis y los filtros que ya están elegidos en el visor y genera el PDF. El cuestionario solo se abre si falta algo (escala Global o ubicación sin elegir) y entonces arranca en la pregunta que falta. `AppMonografia.generarActual()` y `AppMonografia.leerVista()`.
  - **Infografía**: abre una lista con las 31 plantas armadoras (agrupadas por marca) para ver su PDF en pantalla o descargarlo, sin pasar por el mapa municipal. `InfografiasArmadoras.abrirSelector()`. La lista se cierra con la X, con Esc o pulsando fuera, y el foco vuelve al botón.
  - Las esferas de datos duros y la barra de dibujo (Geoman) suben 44 px para no quedar debajo de los botones.
- Si el CDN de html2canvas no responde, la captura lo pide a cdnjs (1.4.1) antes de rendirse.
- Pruebas: la suite del visor pasa de 143 a 165 (+22), todas en verde; las 29 de BD siguen en verde.
### Corregido
- **BUG-08 · la monografía salía con la captura del mapa sin información**: el cuestionario volvía a cargar la capa (`loadLayer()`) y borraba los filtros del visor, así que la captura mostraba el mapa vacío. Con la generación directa ya no se recarga nada. Además la copia del documento que usa html2canvas reiniciaba las animaciones y dejaba en blanco las tarjetas del «Marco normativo» (las que nacen con `opacity: 0`); ahora la copia termina sus animaciones antes de pintarse.
- Si la monografía abrió el panel lateral para capturarlo, lo vuelve a plegar al terminar; si ya estaba abierto, lo deja como estaba.
- **Portada**: el recuadro «Atlas de inteligencia multiescalar» va en la parte inferior y la escena 3D de México usa solo el espacio libre de arriba, sin quedar debajo de la caja (se mide con la altura real de la caja y se ajusta al cambiar el tamaño de la ventana). En pantallas bajas la caja se compacta; por debajo de 560 px de alto se ocultan las cuatro tarjetas.
### Cambiado
- Manual operativo: la ruta de monografía (6 pasos) apunta al botón nuevo y termina en «Generar con la vista actual»; la ruta de infografía pasa de 6 a 7 pasos (el primero es el botón «Infografía» con «Abrir la lista de plantas»; el último remite a la monografía).
- `index.html`: `style.css?v=2.2`, `escala_global.js?v=3.6`, `infografias_armadoras.js?v=1.1`, `monografia.js?v=1.1`, `manual_operativo.js?v=1.1`.
### Eliminado
- El recuadro «Descargar GeoJSON» del usuario institucional (control del mapa de la escala Global y `window.descargarGeoJSON`).
### Conocido (no corregido)
- No se pudo reproducir en el entorno de pruebas (sin red ni mapas base reales) una captura sin capas vectoriales; las causas encontradas son las dos de BUG-08. Si el mapa base de tu equipo no permite CORS, el fondo del mapa puede seguir saliendo en blanco en el PDF (el resto sale igual).

## [0.4.0] · 2026-12-09 · Ubicación primero, portada 3D, monografía en PDF y manual operativo
### Agregado
- **Ubicación geográfica como primer filtro** en las escalas Nacional, Estatal y Zona metropolitana (en Municipal ya era la entidad). Al elegirla el mapa se centra en ella y aparecen sus datos duros; solo entonces aparece el «Tipo de análisis».
  - Nacional ofrece «México (nacional)» o una de las 32 entidades; con una entidad elegida, Intercambios (flujos) ya no vuelve a pedirla y el mapa muestra el país con la entidad resaltada.
  - `visor/js/nucleo/ubicacion.js` (`AppUbicacion`) y `datos/tablas/referencia/ubicaciones.json` (32 entidades y 3 zonas con caja y centro; las islas lejanas no estiran la caja de Colima), generado por `tools/etl/generar_ubicaciones.py`.
- **Esferas de datos duros plegadas por defecto** (botón «Datos duros» / «Ocultar») en todas las escalas; la elección de expandir se recuerda al cambiar de ubicación.
- **Portada 3D**: caja de inicio más pequeña y centrada sobre una animación de México con el límite nacional encendido y los flujos de insumos que exporta (cian) y que importa (dorado) con sus principales socios, a partir de `datos/geo/flujos/mundial.geojson`. `visor/js/nucleo/portada3d.js` (three.js r128 desde CDN) y `datos/geo/limites/nacional/Contorno_nacional_simplificado.geojson` (`tools/etl/generar_contorno_nacional.py`). Sin WebGL, sin three.js o sin datos, la portada cae a las partículas de siempre.
- **Monografía en PDF de una hoja** (botón «Monografía» en la barra): cuestionario cerrado (escala → ubicación → tipo de análisis → parámetros que el análisis pida) que aplica cada respuesta en el visor, captura la pantalla completa (mapa, panel y gráficas) y arma una hoja carta con el formato de las infografías de pdf_3: encabezado con logotipos, parámetros de la consulta, captura, simbología, mapa de localización por entidad federativa, fuentes en APA 7 y pie institucional.
  - `visor/js/modulos/monografia.js`, `visor/css/monografia.css`, jsPDF 2.5.1 desde CDN.
  - `datos/tablas/referencia/fuentes_visor.json`: referencias APA 7 por escala, armadas solo con lo que el visor ya cita en pantalla (campo `cadena_visor`); una prueba comprueba que esas cadenas siguen en el código y que no se inventan URL. `datos/geo/limites/nacional/Entidades_simplificadas.geojson` (42 KB) dibuja el mapa de localización.
- **Manual operativo** (botón «Manual operativo» y enlace dentro del cuestionario): oscurece la pantalla, deja encendido solo el componente que se explica y cada clic pasa al siguiente paso; «Omitir manual» (igual al «Entendido» de la guía rápida) lo cierra en cualquier momento. Dos rutas: monografía (6 pasos) e infografía de planta armadora (6 pasos). `visor/js/modulos/manual_operativo.js`, `visor/css/manual.css`.
- Pruebas: `test_95_ubicacion_esferas_pestana.py` (11), `test_96_portada_3d.py` (8), `test_97_monografia.py` (9) y `test_98_manual_operativo.py` (7): 35 nuevas; la suite del visor pasa de 108 a 143 pruebas, todas en verde, y las 29 de BD siguen en verde.
### Corregido
- **BUG-06 · pestaña lateral izquierda**: al plegar y desplegar el panel, el panel y su pestaña saltaban de golpe porque la animación de entrada se quedaba congelada (`forwards`) y bloqueaba la transición; ahora la animación usa `backwards` y el panel se desliza al cerrar y al abrir.
- **BUG-07 · ciclo de partículas de la portada**: `splashAnimId` era una variable local que nunca se cancelaba y el ciclo seguía corriendo detrás de la portada ya cerrada; ahora se cancela al iniciar.
- La captura de pantalla (html2canvas) reinicia las animaciones CSS en su copia del documento y sacaba el panel lateral cortado a medio camino; la monografía desactiva las animaciones en la copia.
### Cambiado
- Datos duros: ya no se encienden solos al entrar en la escala Nacional (esperan a que se elija la ubicación).
- Estatal: la lista de entidades sigue saliendo del DENUE (30 entidades con datos reales).
- `index.html`: `escala_global.js?v=3.5`, `escala_nacional_v1.js?v=3.0`, `escala_estatal.js?v=4.1`, `escala_municipal.js?v=3.2`, `escala_metropolitana.js?v=3.4`, `style.css?v=2.1` y los scripts nuevos con `?v=1.0`; ids nuevos `nacional-modo-select` y `municipal-estado-select`.
- Las pruebas ignoran los avisos de rendimiento de Chromium sin GPU («GPU stall due to ReadPixels», «willReadFrequently»), que no son errores del visor.
### Conocido (no corregido)
- three.js r128 y jsPDF 2.5.1 se piden a cdnjs con versión fija pero sin `integrity` (SRI): el hash se debe tomar de cdnjs y no se pudo consultar desde este entorno.
- En la monografía, la referencia de la «Delimitación de las zonas metropolitanas» sale con «(s. f.)» y sin autor institucional porque el visor solo cita el título; el resto de las referencias del INEGI no llevan URL porque el visor tampoco la cita.
- La captura depende de que los mapas base permitan CORS: un mapa base que no lo permita sale en blanco en la captura (el resto de la pantalla sale igual).
- El filtro de entidades de Estatal sigue saliendo del DENUE y, en Nacional, resaltar una entidad lee `Region_nacional_2026.geojson` (17 MB) al pedirlo.

## [0.3.0] · 2026-12-09 · Infografías PDF de las plantas armadoras en el visor
### Agregado
- Las 31 infografías PDF de las plantas armadoras (`datos/documentos/infografias_armadoras/<Marca>_ID<id_ue>.pdf`) se pueden ver y descargar desde el visor:
  - Escala municipal: al pulsar un polígono de planta, el popup lista cada planta del polígono con su ficha técnica (entidad, municipio, superficie, tipo de asentamiento, imagen satelital y estado del vínculo con la base) y los botones **Ver infografía** (ventana con el PDF) y **Descargar PDF**.
  - Red de proveeduría: al elegir un fabricante en el filtro OEM, el panel lista las infografías de sus plantas (con los mismos botones); sin fabricante elegido muestra las 31 fichas con la lista cerrada; el popup de un nodo de la red ofrece los botones de su planta cuando existe la infografía.
  - La ventana del PDF se cierra con la X, con Esc o pulsando fuera; el foco vuelve al botón que la abrió.
- `visor/js/modulos/infografias_armadoras.js` y `visor/css/infografias.css`. Si el catálogo no carga, el visor sigue dibujando los polígonos sin los botones.
- `datos/tablas/armadoras/infografias_indice.json`: catálogo de las 31 infografías (planta, marca, entidad, municipio, polígono, grupo OEM, páginas, bytes y sha256). 27 de las 31 plantas tienen polígono; las otras 4 se alcanzan solo desde el filtro OEM o desde el nodo de la red.
- `tools/etl/optimizar_infografias.py`: recomprime las imágenes de más de 500 000 bytes a JPEG (calidad 85) y verifica el número de páginas, que el texto sea idéntico y que el archivo pese menos; si algo falla, copia el original y termina con error.
- `tools/etl/indexar_infografias.py`: genera el catálogo. Se detiene sin escribir si un nombre no es `<Marca>_ID<id_ue>.pdf`, si el `id_ue` no está en la base normalizada, si el polígono de la base difiere del GeoJSON o si una planta tiene dos PDF.
- `tests/test_90_infografias_armadoras.py`: 50 pruebas (37 de datos y 13 de navegador).
- `ruff.toml` en la raíz, con las reglas que ya se usaban (E, W, F, B, SIM, UP, C4; se ignoran E501, B905, C408 y UP031) y la exclusión de `tools/archivo_debug/`.
### Cambiado
- Los PDF pasan de 172.1 MB (original recibido) a 31.2 MB, con el mismo número de páginas y el mismo texto por archivo.
- El manifiesto de datos cubre también `datos/documentos/**/*.pdf` y pasa de 122 a 154 archivos (los 122 anteriores con la misma huella, 31 PDF y el catálogo). El hook pre-commit avisa también cuando cambia `datos/documentos/`.
- `index.html`: `style.css?v=2.0`, `red_proveeduria.js?v=2.3` y el nuevo script con `?v=1.0`.
### Corregido
- La entrada [0.2.0] decía «ruff sin hallazgos en tools, db y tests», pero `tools/archivo_debug/` (movido en esa versión) tenía 31 hallazgos y el comando literal no pasaba. `ruff.toml` excluye esa carpeta, que no se mantiene, y el comando pasa. La entrada [0.2.0] se deja como se publicó.
### Conocido (no corregido)
- La escala municipal ofrece 12 entidades; Querétaro (planta GM El Marqués, UE 820) e Hidalgo (JAC Tepeapulco, UE 716) no están entre ellas, así que sus polígonos no se dibujan. Sus infografías se alcanzan desde el filtro OEM.
- 8 de los 31 PDF (Honda ×2, Mazda, Audi, Dae Han, Grech, Angstrom y VinFast) no pertenecen a ningún fabricante del filtro OEM; aparecen sin fabricante elegido y en el popup del polígono.
- El nodo 427 de la red figura como `COMPAS` / grupo Nissan, mientras la infografía y la base dicen VinFast.
- `General_Motors_ID1991.pdf` y `Toyota_ID1762.pdf` traen una segunda página con solo la barra de pie (defecto del original, no se alteró).
- El polígono de Honda (planta 1999) tiene el vínculo con la base «por confirmar».
- Las plantas 1282, 1283 y 2001 no tienen infografía y no muestran botones.

## [0.2.0] · 2026-12-09 · Árbol de carpetas por tipo: `visor/` y `datos/`
### Cambiado
- 197 archivos cambian de carpeta; los datos y las imágenes no cambian de contenido (mismo sha256 por archivo) y en el código solo cambian rutas y comentarios que las citan, sin cambios de lógica. Mapa completo en `docs/EQUIVALENCIAS_RUTAS_v0.1.2_v0.2.0.csv`.
  - `Scripts/`, `estilos/`, `style.css` y `assets/` pasan a `visor/` (`js/{nucleo,escalas,modulos}`, `css/`, `img/{logos,iconos,modelos,vulnerabilidad}`). `index.html` queda en la raíz.
  - `carto/`, `Tablas/`, `Modelos/`, `data_quality/` y `data_manifest/` pasan a `datos/` (`geo/`, `tablas/`, `modelos/`, `calidad/`, `manifiesto/`). Un archivo que piden varias escalas vive una sola vez, en su tema.
  - `debug/` pasa a `tools/archivo_debug/` sin borrar nada.
- Rutas corregidas en `index.html`, el visor, las herramientas de `tools/`, las pruebas, el hook pre-commit, el CI propuesto y los patrones de `tools/git/manifiesto.py` (el manifiesto sigue con 122 archivos y las mismas huellas).
- `datos/modelos/codigos/red_proveeduria.py` calcula la raíz con `parents[3]` y escribe sus capas en `datos/geo/red_proveeduria/`; `datos/modelos/codigos/main.py` apunta a `datos\modelos\tablas`.
- Cuatro archivos con espacio o acento se renombran: `DENUE_Enriquecido.csv`, `Variables_a_utilizar.xlsx`, `Proceso_de_Geointeligencia_Multiescalar.png` y `Modelo_Comunicacion_Cartografica.png`.
- Los documentos de fecha (`CHANGELOG.md`, `docs/DECISIONES_2026-12-09.md`, `datos/modelos/docs/`, `datos/calidad/`) conservan las rutas de la versión en que se escribieron.
### Verificado
- 29 pruebas de BD y 58 del visor en verde; `ruff` sin hallazgos en `tools`, `db` y `tests`; `tools/git/manifiesto.py verificar`: OK (122 archivos).
### Agregado
- `LEEME.md` (mapa rápido y «¿qué quiero cambiar?»), `docs/ESTRUCTURA.md` (árbol, datos que usa cada escala y cómo agregar capas, tablas o escalas) y `docs/EQUIVALENCIAS_RUTAS_v0.1.2_v0.2.0.csv` (199 filas).
### Eliminado
- `Modelos/carto/red_proveeduria_nodos.geojson` y `Modelos/carto/red_proveeduria_enlaces_top5.geojson`: copias idénticas byte a byte de las de `carto/`. Queda una sola, en `datos/geo/red_proveeduria/`.

## [0.1.2] · 2026-12-09 · Visor sin marcadores de ausencia y código ETL depurado
### Corregido
- Visor: ninguna escala muestra «N/D», «N/A», «undefined» ni «NaN». Un campo sin valor no se escribe: se arma la lista de pares etiqueta-valor y `AppUtils.conDato()` descarta los vacíos (tarjetas, popups, tooltips y frases de síntesis).
- Tarjeta de población: 20 estados mostraban «N/D» porque `Tablas/poblacion_estatal.json` solo tenía 15 claves. Ahora cubre las 32 entidades y 3 zonas metropolitanas, y la búsqueda ignora acentos, espacios y sufijos («Coahuila de Zaragoza», «Michoacán de Ocampo»).
- Las tarjetas de PIB, suelo y exportación no se muestran hasta contar con una fuente oficial validada (BUG-05), en lugar de decir «N/D».
- AGEB: las claves negativas (-6, -7, -8) ya no se muestran ni se suman como personas; el cero sí es dato. `CDMX.geojson`, que no trae `DISC1`/`EDU46`/`ECO4`, usa `POB24`/`POB42`/`POB84` (por verificar con el responsable del dato).
- Escala metropolitana: los tooltips escribían «undefined» cuando faltaba el estado o el municipio.
- Tijuana (delegaciones): sin AGEB clasificados, la gráfica deja el hueco en lugar de dibujar 0 (fuera de la escala 1-5) y la síntesis omite la frase en lugar de decir «N/A».
- Hoja de estilos: `style.css` sube de versión para que los navegadores con caché recojan `map_controls.css`.
- Popups sin relleno: el de las unidades económicas (Estatal y Metropolitana) comparte un solo ayudante, `htmlUnidadEconomica`, y omite el estrato si falta; el de las 5 empresas líderes (Nacional) ya no escribe «Desconocido» ni una coma suelta, y una delegación sin nombre no genera fila en la gráfica de Tijuana.
- Escala estatal: al cambiar de estado, `actualizarGraficaIsocrona` actualizaba la gráfica de isócronas que había quedado sobre un canvas retirado del DOM y Chart.js lanzaba «Cannot read properties of null (reading 'ownerDocument')». `graficaDeIsocronas` destruye la instancia que ya no pertenece al canvas vigente.
- Cada cambio de escala provocaba un aviso de Geoman en la consola (se apagaba un modo de edición que nunca se había activado); `apagarHerramientasDeDibujo` lo desactiva solo cuando está activo.
- Visor institucional: al marcar las dos capas antes de que llegara la primera respuesta, el cruce bivariado recibía `null` y fallaba. El dibujo se decide por los datos cargados y una respuesta anterior ya no dibuja.
### Cambiado
- La escala de vulnerabilidad de los AGEB vive en una sola tabla (`NIVELES_VULNERABILIDAD`) y no en seis copias. La clase «Sin dato» que traen los datos de origen se conserva como categoría analítica (polígonos grises y conteo en la leyenda).
- Red de proveeduría: popups y resumen omiten las filas sin valor; `esc` y `fmt` locales sustituidos por `AppUtils`.
- Scripts de `tools/` y `db/`: estructura simplificada sin cambiar resultados (salidas idénticas byte a byte a las de la versión anterior con los datos reales del repositorio; con un libro sintético para la Base de Armadoras, cuyo Excel de origen no está en el repositorio; `aplicar_migraciones.py` queda cubierto por las 29 pruebas de BD), sin avisos de las reglas E, W, F, B, SIM, UP y C4 de ruff (se excluyen B905, C408 y UP031), `open()` con `with`/`pathlib`, sin lambdas asignadas ni varias instrucciones por línea.
- Comentarios: se retiraron las reglas decorativas y las etiquetas sin contenido; los comentarios que cuentan la historia de un bug pasan a describir la restricción vigente.
### Agregado
- `tools/etl/poblacion_estatal.py`: genera `Tablas/poblacion_estatal.json` desde `Region_nacional_2026.geojson` y aborta si encuentra discrepancias.
- `tests/test_70_sin_marcadores_de_ausencia.py` (18 pruebas): ayudantes de datos, población de las 32 entidades, popups de AGEB, polígonos, unidades económicas y Top 5, síntesis y filas de delegaciones, red de proveeduría con campos vaciados a propósito, visor institucional y barrido de las cinco escalas. Reemplaza a `test_30_modulos_bug05.py`, que exigía el «N/D». La fixture `nueva_pagina` registra también los avisos y errores de la consola. Suites: 58 pruebas del visor y 29 de BD.
### Eliminado
- Opción `--encoding` de `corregir_coordenadas_denue.py`: no tenía efecto.

## [0.1.1] · 2026-12-09 · Decisiones del 2026-12-09
### Corregido
- `tools/etl/normalizar_base_armadoras.py` anulaba los 31 valores de `inicio_operaciones` (el xlsx guarda el año como «1992.0»). Se recuperan 31 años (1964–2026) y desaparecen 31 hallazgos falsos de `DAT-08_hallazgos_base_armadoras.csv` (47 → 16); se agrega prueba de regresión.
### Agregado
- Decisiones del 2026-12-09 (`docs/DECISIONES_2026-12-09.md`): VinFast (427) y JAC (716) con identidad `VERIFICADO_HUMANO`; cruces 1862, 1997 y 1864 `CONFIRMADO` por decisión humana (queda 1 pendiente: Honda 1999); `Limite_municipal_opt` suma San Quintín, San Felipe, Coatetelco, Xoxocotla, Hueyapan y Villa de Pozos (1,060 municipios; las 1,054 geometrías previas no cambian).
- Migración `V011` (aditiva): nivel `VERIFICADO_HUMANO` y columnas de verificación en `oem.oem_planta`; `decision_nota` en `oem.planta_poligono`. 11 migraciones y 29 pruebas de BD.
- Herramientas: `tools/etl/aplicar_decisiones_enlace.py`, `--verificaciones` en el normalizador y `--agregar` en la reconstrucción de `opt`.
- Hallazgos nuevos: DAT-19 (crítico), enriquecer las 449 unidades que solo existen en el GeoJSON (responsable: David); DAT-20, cruces planta-polígono en revisión (Honda 1999 y polígono 10).
- `db/docs/DER_Reglas.csv` y `db/docs/DER_Relaciones.csv`: reglas de integridad de tabla (73) y las 56 llaves foráneas con cardinalidad, generadas desde el catálogo de la base; `DER_Diccionario_de_datos.csv` suma la columna `reglas_de_columna`. Alimentan las hojas `4_DER_Tablas`, `5_DER_Relaciones` y `5b_DER_Reglas` del Plan Maestro.

## [0.1.0] · 2026-12-08 · Cierre del Entregable 1
### Agregado
- Escala municipal: 25 polígonos de plantas automotrices (`carto/armadoras_poligonos.geojson`) con capa conmutable en la leyenda y cruce trazable con la Base Nacional de Armadoras (`Tablas/armadoras_enlace_poligonos.csv`).
- Arquitectura de datos: esquema PostgreSQL/PostGIS (40 tablas, 10 migraciones), diccionario de datos, diagramas ER, carga de datos reales y 26 pruebas (`db/`, `tools/db/`).
- Pruebas automáticas del visor y de las capas (`tests/`), manifiesto sha256 de datos, hook pre-commit y CI propuesto (`docs/ci_propuesto/`, por copiar a `.github/`).
- Herramientas ETL de auditoría, reparación, conciliación y normalización (`tools/etl/`).
### Corregido
- BUG-05: PIB, suelo y exportación dejan de mostrarse como población × constante («N/D» con aviso de fuente).
- BUG-01: la pestaña del panel lateral permanece visible a menos de 481 px y es operable por teclado.
- DAT-13/PERF-01: `Limite_municipal_opt` reconstruida (1,054 municipios válidos); capas regionales reparadas; `carto/` pasa de 249 a 187 MB.
- DAT-03: 4 longitudes sin punto decimal en `DENUE Enriquecido.csv` (209 enlaces de la red v2 usaron la longitud errónea; la red no se recalcula en esta versión).
- DAT-08/09: Base de Armadoras normalizada con llaves tipadas y notas separadas; identidad de CLEE verificada contra INEGI (VinFast y JAC marcadas para revisión humana).
### Pendiente
- Recalcular la red de proveeduría con coordenadas corregidas; decidir el universo de las 449 unidades solo presentes en el GeoJSON; activar LFS si algún archivo supera 50 MB.
