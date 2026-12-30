# Decisiones del responsable del proyecto · 2026-12-09

Registro de las diez decisiones pendientes del cierre del Entregable 1. Decide: responsable del proyecto (IIEc-UNAM), por encuesta. Cada fila indica qué se hizo en el repositorio y qué queda abierto.

| # | Tema | Decisión | Estado en el repositorio |
|---|------|----------|--------------------------|
| 1 | 449 unidades solo presentes en el GeoJSON (y 22 sin geometría) | Solo mapa por ahora. Enriquecer la base de datos es un hallazgo crítico a cargo de David (equipo del proyecto). | **Abierto** · hallazgo **DAT-19** (crítico, responsable: David). Las 449 no se cargan a la BD; el visor las sigue dibujando. |
| 2 | Identidad de VinFast (id 427) y JAC / Giant Motors (id 716); id 2001 duplicado | Confirmar VinFast y JAC; el id 2001 sigue pendiente. | **Hecho** para 427 y 716: nivel `VERIFICADO_HUMANO` con responsable, fecha y nota (`Tablas/armadoras_verificaciones.csv`). **Abierto**: id 2001. |
| 3 | Polígono 10 (GM San Luis Potosí) sin cruce y cruces `PROBABLE_REVISAR` | Confirmar 1862, 1997 y 1864. Honda (1999) y el polígono 10 siguen en revisión. | **Hecho**: 3 cruces pasan a `CONFIRMADO` (`Tablas/armadoras_decisiones_enlace.csv`; el método original se conserva). **Abierto**: Honda 1999 (polígono 11) y polígono 10 (sin unidad vinculada). |
| 4 | Seis municipios ausentes de `opt` | Agregarlos. | **Hecho**: San Quintín (02006), San Felipe (02007), Coatetelco (17034), Xoxocotla (17035), Hueyapan (17036) y Villa de Pozos (24059). `opt` pasa de 1,054 a 1,060 municipios. |
| 5 | Red de proveeduría v2 con coordenadas corregidas (209 enlaces) | Congelar la v2 y anotarla; recalcular el modelo completo en el Entregable 3 con parámetros registrados. | **Hecho** como anotación: la vista `red.v_enlace_distancia_inconsistente` sigue mostrando los 209 enlaces. **Abierto**: recálculo (Entregable 3). |
| 6 | Git LFS / archivos de release | No por ahora (el archivo mayor pesa 27.8 MB, bajo el umbral de 50 MB). | Sin cambio. |
| 7 | Fuentes reales para PIB, suelo y exportación (BUG-05) | Fuentes estatales de INEGI: PIBE para PIB, ETEF para exportaciones; el suelo se calcula como superficie desde la geometría. El nivel municipal sigue en «N/D». | **Decidido**; la implementación en el visor queda para el Entregable 2 (ver abajo). |
| 8 | Renombre `NUCLEO_CONFIRMADO` → `NUCLEO_REGISTRAL` | Aplazar al Entregable 3. | Sin cambio (el catálogo de la BD conserva el nombre actual). |
| 9 | CI, remoto y protección de `main` | Lo hará la persona responsable antes del Entregable 2. | **Tarea de la persona responsable**: crear el remoto, copiar `docs/ci_propuesto/*` a `.github/` y proteger `main`. |
| 10 | Umbrales de calidad QT-* | Aprobados como **v0 provisional**. | Aprobados; se revisarán con datos del Entregable 2. UX-01 queda resuelto por el punto 5 del Entregable 2 y BUG-02 se atiende en el punto 7. |

## Evidencia usada

- VinFast (427): decisión de la persona responsable, sin fuente documental externa. El extracto de INEGI de 14-09-2026 asigna esa CLEE a «COMPAS / Cooperation Manufacturing Plant Aguascalientes».
- JAC / Giant Motors (716): la única fuente consultada es contenido patrocinado por JAC, por lo que corrobora la identidad pero no es independiente. Branded Content. (2025, 20 de marzo). JAC produce vehículos hechos por “manos mexicanas” [Contenido patrocinado por JAC]. Expansión. https://expansion.mx/empresas/2025/03/20/jac-produce-vehiculos-hechos-por-manos-mexicanas
- BUG-05 (fuentes elegidas; se leyeron los encabezados de los documentos, no se extrajeron cifras):
  - Instituto Nacional de Estadística y Geografía. (2026, 7 de diciembre). *Producto Interno Bruto por Entidad Federativa (PIBE) 2025* (Comunicado de prensa 124/26). https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/pibent/PIBE2025_CP.pdf
  - Instituto Nacional de Estadística y Geografía. (2026, 30 de septiembre). *Exportaciones trimestrales por entidad federativa* (Boletín de indicador 609/26). https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2026/exporta_ef/etef2026_09.pdf
  - Suelo: superficie calculada desde la geometría de cada entidad (sin fuente externa).

## Cambios en el repositorio

- `db/migraciones/V011__verificacion_humana_y_decisiones_de_cruce.sql`: aditiva; agrega el nivel `VERIFICADO_HUMANO` con columnas `verificacion_nota`, `verificado_por`, `verificado_en` (obligatorias en ese nivel) y `decision_nota` en `oem.planta_poligono` (requiere `revisado_por`). Las migraciones V001–V010 no se tocan.
- `tools/etl/aplicar_decisiones_enlace.py`: aplica las decisiones al enlace y a las propiedades `enlace_estado` de los polígonos sin alterar ninguna geometría (reemplazo textual mínimo). Es idempotente.
- `tools/etl/normalizar_base_armadoras.py`: nuevo argumento `--verificaciones`.
- `tools/etl/reconstruir_limite_municipal_opt.py`: nuevo modo `--agregar`. Conserva sin cambio las 1,054 geometrías existentes y simplifica solo las 6 nuevas con los parámetros de e356717 (`coverage_simplify`, tolerancia 0.0005°, 5 decimales). Cambio de área máximo de las nuevas respecto a la fuente: 0.095 % (Hueyapan); todas válidas. Las costuras con vecinos ya simplificados difieren como máximo ~55 m; el traslape medido con los vecinos va de 0.005 a 0.073 km² por municipio.
- Estado resultante: cruces `PROBABLE_REVISAR` 1 (Honda 1999); `REVISAR_NOMBRE` 0; hallazgos de la base de armadoras 14.

## Hallazgos nuevos

- **DAT-19 · Crítico · Responsable: David.** 449 unidades económicas existen solo en el GeoJSON del visor (estado `SOLO_GEOJSON` en `data_quality/DAT-01_conciliacion_denue.csv`) y no están en el directorio enriquecido ni en la base de datos. Se requiere enriquecerlas con los campos que exige el contrato del directorio enriquecido (SCIAN, estrato, municipio e industria agrupada) antes de cargarlas. Mientras tanto, el visor las muestra pero no entran a la base ni a los modelos. Aparte, 22 registros del GeoJSON no tienen geometría (`SIN_GEOMETRIA`).
- **DAT-20 · Media · Decisión pendiente.** Cruces planta-polígono en revisión: Honda (id 1999) con el polígono 11 (`PROBABLE_REVISAR`) y el polígono 10 (GM San Luis Potosí), sin unidad vinculada.

## Límites que se mantienen

- La base de datos no se ha probado con PostGIS real (las pruebas usan un sustituto del tipo `geometry`); el CI no se ha ejecutado.
- Los flujos de la red v2 no se pueden recalcular (no guardan parámetros).
- El id 2001 (duplicado), Honda 1999, el polígono 10 y la implementación de PIB, exportaciones y suelo siguen abiertos.
