# Arquitectura de datos del Geovisualizador IIEc: DER cerrado (Entregable 1)

Fecha: 2026-12-08 · Motor objetivo: PostgreSQL 16 + PostGIS 3 · Estado: esquema ejecutable, probado y cargado con los datos reales del repositorio.

## 1. Qué es y qué no es

Es el **modelo de datos único** al que se subordinan el visor, la red de proveeduría y las monografías: 8 esquemas, 40 tablas, 9 vistas de calidad, 56 llaves foráneas y 111 reglas CHECK. No es todavía el backend: el visor sigue leyendo GeoJSON/CSV estáticos. Lo que cambia es que ya existe el destino al que esos archivos se cargan y desde el que, en el Entregable 3, se generarán.

Todo vive en el repositorio y se regenera sin tocar nada a mano:

| Ruta | Contenido |
|---|---|
| `db/migraciones/V001…V010` | Esquema versionado e inmutable (control por checksum en `meta.migracion`) |
| `db/semillas/S001_catalogos.sql` | Catálogos cerrados, todos derivados de los datos |
| `db/pruebas/test_db.py` | 26 pruebas: reglas que rechazan datos malos y contratos con los datos reales |
| `tools/db/` | Aplicador de migraciones, cargador de datos reales, generador de documentación, clúster de prueba |
| `db/docs/` | Diccionario de datos (md y csv) y diagramas ER generados desde el catálogo de la base |

## 2. Diagramas

Cuatro vistas generadas desde las llaves foráneas reales (`db/docs/DER_Mermaid.md` y `db/docs/img/`): A núcleo geográfico, catálogos y unidades económicas; B plantas OEM, polígonos e inversión; C red de proveeduría; D documentación, metadatos y aplicación.

![Núcleo](../db/docs/img/DER_A_nucleo.png)

## 3. Decisiones de diseño

| # | Decisión | Por qué | Hallazgo que atiende |
|---|---|---|---|
| 1 | Un solo registro maestro `emp.unidad_economica` con `origen` (`DENUE_ENRIQUECIDO`, `INEGI_EXTRACTO`, `FDM`) | 11 de las 34 plantas de la base de armadoras (ids 1991–2001) no están en el directorio de 1,990 unidades. Obligar a que existan sería ocultar el problema | DAT-01, DAT-12 |
| 2 | Completitud **estricta solo para el universo del directorio** (CHECK condicionado a `origen`); otros orígenes pueden tener huecos, listados en `emp.v_ue_incompletas` | Permite cargar lo real sin inventar scian, estrato o coordenadas | DAT-08 |
| 3 | `meta.archivo_datos` con sha256, bytes y `deriva_de` | Cada versión del directorio es un archivo identificable; deja de haber «tres versiones» sin nombre | DAT-01, DAT-02 |
| 4 | `emp.ue_correccion` append-only y `coord_corregida` | Una corrección nunca borra el valor original | DAT-03 |
| 5 | `red.enlace_inferido`: `enlace` es columna **generada** y hay CHECK `tier_comprador = tier_proveedor − 1` | La base rechaza enlaces T3→OEM que saltan niveles | DAT-14 |
| 6 | `red.corrida_modelo.estado`: `legado_sin_parametros` o `reproducible` (esta última exige versión de código, hash de insumos y todos los parámetros) | Se importa la v2 sin fingir que es reproducible | DAT-14 |
| 7 | `red.v_enlace_distancia_inconsistente` recalcula la distancia desde las coordenadas vigentes | Detecta automáticamente corridas hechas con coordenadas erróneas | DAT-03 |
| 8 | `oem.planta_poligono` N:M con método, distancia y estado del cruce; índice único parcial: una planta, un polígono confirmado | `FID_PDF` no es llave confiable; los `PROBABLE_REVISAR` esperan decisión humana | polígonos de armadoras |
| 9 | `oem.oem_planta.marca` con CHECK (≤ 40 caracteres, sin `«»:`) y columnas `*_nota` | El texto narrativo no puede volver a entrar en un campo clave | DAT-08 |
| 10 | Alertas de identidad de CLEE en `oem_planta` (no modifican el dato) | VinFast (id 427) usa la CLEE de COMPAS en el extracto INEGI; se muestra, no se «corrige» | DAT-09 |
| 11 | Catálogos como tablas (`cat.nivel_institucional`, `cat.estrato`, `cat.tier`…) con `ON UPDATE CASCADE` | El renombre pendiente NUCLEO_CONFIRMADO → NUCLEO_REGISTRAL es **un** UPDATE, probado sobre 1,092 filas | DAT-04 |
| 12 | `doc.fuente_documental.publicable` generada (`sha256 IS NOT NULL`) | Ninguna fuente sin huella pasa a publicación | DAT-10 |
| 13 | Monto y moneda: `(monto IS NULL) = (moneda IS NULL)`; `sumable_en_planta` | No se suman monedas distintas | DAT-11 |
| 14 | `app.bitacora` append-only por disparador; `rfc` sin SELECT para el rol de API | Seguridad por diseño, no por convención | SEC-02, SEC-08 |
| 15 | Roles de grupo `iiec_lectura`, `iiec_etl`, `iiec_api` sin login | La aplicación nunca corre como superusuario | SEC-02 |

## 4. De los archivos actuales a las tablas

| Archivo | Destino | Nota |
|---|---|---|
| `datos/tablas/empresas/DENUE_Enriquecido.csv` (56 columnas, cp1252) | `emp.unidad_economica`, `emp.ue_tier`; capas B2B/IMMEX/ALTEX/PROSEC → `emp.evidencia_registro` (ETL E5, pendiente) | Las columnas `en_*`, `*_score`, `*_rfc` dejan de ser columnas anchas |
| `datos/modelos/tablas/cat_oem.csv` + `datos/tablas/armadoras/armadoras_base_normalizada.csv` | `oem.oem_planta` (unión: 47 + 34, 21 en común = **60 plantas**) | Dos fuentes, una entidad (DAT-12) |
| `datos/geo/empresas/armadoras_poligonos.geojson` + `datos/tablas/armadoras/armadoras_enlace_poligonos.csv` | `oem.poligono_planta`, `oem.planta_poligono` | 25 polígonos, 28 cruces |
| `datos/tablas/red_proveeduria/red_proveeduria_estimada_v2.csv` | `red.corrida_modelo` (`v2_legado`) + `red.enlace_inferido` | 95,368 enlaces |
| `datos/geo/limites/municipal/Limites_Municipales.geojson`, `datos/tablas/referencia/REGIONES.csv` | `geo.municipio`, `geo.entidad`, `geo.region` | 2,478 municipios, 32 entidades, 8 regiones |

## 5. Resultado de la carga con datos reales

Todo entró en **una sola transacción** y sin saltarse ninguna regla. Lo que la base reveló al cargar:

- **Las 4 longitudes corregidas (DAT-03) afectaban a 209 enlaces** de la red v2: la vista de consistencia detecta exactamente esos 209 de 95,368 y ninguno más. La distancia media de esos enlaces baja de 1,991 km a 1,556 km al usar las coordenadas correctas.
- **Nuevo, DAT-17:** el directorio enriquecido **no trae CLEE** (solo 22 de 1,990 unidades tienen una, tomada de la base de armadoras). Sin CLEE no hay llave estable hacia el DENUE oficial; hoy el cruce depende de nombre y coordenadas.
- **Nuevo, DAT-18:** 11 plantas de la base de armadoras no existen en el directorio y 3 no tienen coordenadas ni municipio (ids 1282, 1283, 2001).
- **DAT-09 ampliado:** además de VinFast (id 427, CLEE de COMPAS), la verificación contra INEGI marca para revisión humana a JAC (id 716, CLEE de «Giant Motors Latinoamérica»). Las demás 26 CLEE verificables son coherentes. Es una alerta, no un veredicto: puede ser el operador de la planta.
- En el extracto INEGI, el prefijo de la CLEE y la clave de municipio del registro difieren en dos plantas de Puebla (Audi y VW), así que **la clave de municipio no debe inferirse del prefijo de la CLEE**.
- 36 de las 60 plantas aún no tienen polígono; 4 cruces esperan decisión humana.

## 6. Escalabilidad

- **Hoy:** 95 mil enlaces por corrida; con 50 corridas serían ~4.8 millones de filas, manejables con los índices `(id_corrida, proveedor | comprador | enlace)`.
- **Siguiente paso, sin romper nada:** particionar `red.enlace_inferido` por lista de `id_corrida`. La llave primaria ya incluye la columna de partición, requisito de PostgreSQL (PostgreSQL Global Development Group, s. f.).
- Geometrías con índice GiST y verificación de validez en CHECK; áreas y distancias métricas en EPSG:6372, almacenamiento en EPSG:4326 (PostGIS, s. f.).
- Las capas del visor se generarán desde vistas (Entregable 3), cumpliendo RFC 7946 (Butler et al., 2016), con precisión de 6 decimales.

## 7. Cómo usarlo

```bash
bash tools/db/cluster_prueba.sh inicio                       # clúster temporal (o apuntar a una base propia)
python3 tools/db/aplicar_migraciones.py --psql "psql -h … -d iiec"
for s in db/semillas/S*.sql; do psql -h … -d iiec -f "$s"; done
python3 tools/db/cargar_datos_reales.py --psql "psql -h … -d iiec" --repo .
python3 tools/db/generar_diccionario.py --psql "psql -h … -d iiec" --salida db/docs
pytest db/pruebas -q
```

## 8. Límites que conviene conocer

1. En el entorno de construcción **no hay PostGIS**: las migraciones se aplicaron con un sustituto del tipo `geometry` (`--sin-postgis`) y la sintaxis PostGIS completa se verificó con el analizador de PostgreSQL 16. Las pruebas de geometría real (tipo, SRID, validez, índices GiST) corren en el CI con una imagen PostGIS.
2. Las geometrías de municipios no se cargan en esta carga de humo (solo claves y nombres).
3. El árbol SCIAN contiene solo las 34 clases presentes en los datos; los ancestros (sector a subrama) requieren el catálogo completo de INEGI (`cat.v_scian_huerfanos` lo hace visible).
4. Quedan sin datos, por diseño: `cat.ipc`, `cat.ipc_familia`, `emp.ue_familia`, `emp.evidencia_registro`, `red.mip_coeficiente`, `red.vinculo_conocido`, `oem.inversion`, `oem.contexto` y las tablas de `app`.
5. El rango válido de coordenadas es el del contrato de datos (lat 14.3–32.8; lon −118.6 a −86.6).

## 9. Decisiones pendientes del IIEc

Ver el reporte de la sesión: universo de las 449 unidades que están en el GeoJSON y no en el CSV; VinFast/COMPAS y JAC; polígono de GM SLP y los 4 cruces probables; renombre `NUCLEO_CONFIRMADO`; municipios nuevos; recálculo de la red v2.

## Fuentes

Butler, H., Daly, M., Doyle, A., Gillies, S., Hagen, S., & Schaub, T. (2016). *The GeoJSON format* (RFC 7946). Internet Engineering Task Force. https://doi.org/10.17487/RFC7946

PostGIS. (s. f.). Chapter 4. Data management. En *PostGIS manual*. Recuperado el 8 de diciembre de 2026, de https://postgis.net/docs/using_postgis_dbmanagement.html

PostgreSQL Global Development Group. (s. f.). 5.11. Table partitioning. En *PostgreSQL 16 documentation* (v. 16.16). Recuperado el 8 de diciembre de 2026, de https://www.postgresql.org/docs/16/ddl-partitioning.html
