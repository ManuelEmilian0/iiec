# Diccionario de datos del geovisualizador IIEc

Generado automaticamente desde el catalogo de PostgreSQL (`tools/db/generar_diccionario.py`). **No editar a mano**: se modifica la migracion y se regenera.

- Tablas: 40 · Vistas: 9 · Llaves foraneas: 56 · Restricciones CHECK: 113
- Convenciones: claves INEGI como texto con ceros; geometrias EPSG:4326 (lon, lat); areas y distancias metricas en EPSG:6372; fechas con zona horaria.

## Esquema `geo`

### Tabla `geo.entidad`

Las 32 entidades federativas (clave INEGI de 2 digitos) con su region del proyecto.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `cve_ent` | character(2) | No | PK |  | Clave de entidad INEGI de 2 digitos con cero a la izquierda (nunca entero). |
| `nombre` | text | No |  |  |  |
| `region_id` | smallint | No | FK→geo.region |  |  |
| `geom` | geometry(MultiPolygon,4326) | Si |  |  |  |

Reglas de integridad:

- **CHECK** `entidad_cve_ent_check`: `CHECK ((cve_ent ~ '^(0[1-9]|[12][0-9]|3[0-2])$'::text))`
- **CHECK** `entidad_geom_check`: `CHECK (((geom IS NULL) OR st_isvalid((geom)::geometry)))`
- **FK** `entidad_region_id_fkey`: `FOREIGN KEY (region_id) REFERENCES geo.region(region_id)`

### Tabla `geo.municipio`

Municipios del Marco Geoestadistico (cvegeo_mun de 5 digitos). La geometria se carga aparte; la llave es lo que une todas las capas.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `cvegeo_mun` | character(5) | No | PK |  | cve_ent // cve_mun (5 digitos). Llave de union de todas las capas municipales (cve_umun en GeoJSON). |
| `cve_ent` | character(2) | No | FK→geo.entidad |  |  |
| `cve_mun` | character(3) | No |  |  |  |
| `nombre` | text | No |  |  |  |
| `geom` | geometry(MultiPolygon,4326) | Si |  |  |  |

Reglas de integridad:

- **CHECK** `municipio_check`: `CHECK (((cvegeo_mun)::text = ((cve_ent)::text || (cve_mun)::text)))`
- **CHECK** `municipio_cve_mun_check`: `CHECK ((cve_mun ~ '^[0-9]{3}$'::text))`
- **CHECK** `municipio_cvegeo_mun_check`: `CHECK ((cvegeo_mun ~ '^[0-9]{5}$'::text))`
- **CHECK** `municipio_geom_check`: `CHECK (((geom IS NULL) OR st_isvalid((geom)::geometry)))`
- **FK** `municipio_cve_ent_fkey`: `FOREIGN KEY (cve_ent) REFERENCES geo.entidad(cve_ent)`

Indices:

- `municipio_ent_ix`: `btree (cve_ent)`
- `municipio_geom_gx`: `btree (geom)`

### Tabla `geo.region`

Regiones del proyecto (esquema de 8 regiones de REGIONES.csv). No son regiones oficiales de INEGI.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `region_id` | smallint | No | PK |  |  |
| `nombre` | text | No | UK |  |  |
| `geom` | geometry(MultiPolygon,4326) | Si |  |  |  |

Reglas de integridad:

- **CHECK** `region_geom_check`: `CHECK (((geom IS NULL) OR st_isvalid((geom)::geometry)))`
- **CHECK** `region_region_id_check`: `CHECK (((region_id >= 1) AND (region_id <= 8)))`
- **UNICA** `region_nombre_key`: `UNIQUE (nombre)`

## Esquema `cat`

### Tabla `cat.estrato`

Estratos de personal ocupado de DENUE. Un directorio da rangos, no personal exacto.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `estrato_id` | smallint | No | PK |  |  |
| `descripcion` | text | No | UK |  |  |
| `personal_min` | integer | No |  |  |  |
| `personal_max` | integer | Si |  |  |  |
| `punto_medio_supuesto` | numeric | No |  |  | SUPUESTO documentado: punto medio del rango; 251 y mas = 400. Todo calculo que lo use debe declararlo como estimado. |

Reglas de integridad:

- **CHECK** `estrato_check`: `CHECK (((personal_max IS NULL) OR (personal_max >= personal_min)))`
- **CHECK** `estrato_check1`: `CHECK ((punto_medio_supuesto >= (personal_min)::numeric))`
- **CHECK** `estrato_estrato_id_check`: `CHECK (((estrato_id >= 1) AND (estrato_id <= 7)))`
- **CHECK** `estrato_personal_min_check`: `CHECK ((personal_min >= 0))`
- **UNICA** `estrato_descripcion_key`: `UNIQUE (descripcion)`

### Tabla `cat.familia_proveeduria`

Vocabulario cerrado de familias funcionales de proveeduria (diez en el diseno del proyecto).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `familia_id` | smallint | No | PK |  |  |
| `nombre` | text | No | UK |  |  |

Reglas de integridad:

- **UNICA** `familia_proveeduria_nombre_key`: `UNIQUE (nombre)`

### Tabla `cat.industria_agrupada`

IA (automotriz), IE (electrica), IElect (electronica), Serv. SEIT y combinaciones 1-9 de la columna 19 de DENUE Enriquecido.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `codigo` | text | No | PK |  |  |
| `descripcion` | text | No |  |  |  |

### Tabla `cat.ipc`

Diccionario de insumos, productos y categorias (IPC) con tier preliminar y recomendado (444 en el diccionario del proyecto).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `ipc_id` | integer | No | PK |  |  |
| `nombre_ipc` | text | No | UK |  |  |
| `tier_preliminar` | smallint | Si | FK→cat.tier |  |  |
| `tier_recomendado` | smallint | Si | FK→cat.tier |  |  |
| `dictamen` | text | Si |  |  |  |

Reglas de integridad:

- **CHECK** `ipc_dictamen_check`: `CHECK ((dictamen = ANY (ARRAY['confirmado'::text, 'condicional'::text, 'requiere_evidencia'::text])))`
- **FK** `ipc_tier_preliminar_fkey`: `FOREIGN KEY (tier_preliminar) REFERENCES cat.tier(tier_id)`
- **FK** `ipc_tier_recomendado_fkey`: `FOREIGN KEY (tier_recomendado) REFERENCES cat.tier(tier_id)`
- **UNICA** `ipc_nombre_ipc_key`: `UNIQUE (nombre_ipc)`

### Tabla `cat.ipc_familia`

N:M: un IPC puede pertenecer a varias familias funcionales (separador | en el origen).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `ipc_id` | integer | No | PK, FK→cat.ipc |  |  |
| `familia_id` | smallint | No | PK, FK→cat.familia_proveeduria |  |  |

Reglas de integridad:

- **FK** `ipc_familia_familia_id_fkey`: `FOREIGN KEY (familia_id) REFERENCES cat.familia_proveeduria(familia_id)`
- **FK** `ipc_familia_ipc_id_fkey`: `FOREIGN KEY (ipc_id) REFERENCES cat.ipc(ipc_id) ON DELETE CASCADE`

### Tabla `cat.nivel_institucional`

Nivel de respaldo institucional parcial (score 3*IMMEX + 2*PROSEC + 1*ALTEX). El rotulo NUCLEO_CONFIRMADO esta pendiente de renombrar (decision del IIEc); como es una fila, el cambio es un UPDATE.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `codigo` | text | No | PK |  |  |
| `descripcion` | text | No |  |  |  |
| `orden` | smallint | No | UK |  |  |
| `score_min` | smallint | No |  |  |  |
| `score_max` | smallint | No |  |  |  |

Reglas de integridad:

- **CHECK** `nivel_institucional_check`: `CHECK (((score_max >= score_min) AND (score_max <= 6)))`
- **CHECK** `nivel_institucional_score_min_check`: `CHECK (((score_min >= 0) AND (score_min <= 6)))`
- **UNICA** `nivel_institucional_orden_key`: `UNIQUE (orden)`

### Tabla `cat.scian_nodo`

Arbol SCIAN Mexico 2023 (autorreferenciado). El padre es el prefijo un digito mas corto.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `codigo` | character varying(6) | No | PK |  |  |
| `nivel` | text | No |  |  |  |
| `padre` | character varying(6) | Si | FK→cat.scian_nodo |  |  |
| `nombre` | text | No |  |  |  |
| `clasificacion` | text | No |  | 'oficial'::text | oficial = INEGI; hibrida_iiec = ampliacion del proyecto para servicios SEIT. |

Reglas de integridad:

- **CHECK** `scian_nodo_check`: `CHECK ((((nivel = 'sector'::text) AND (length((codigo)::text) = 2)) OR ((nivel = 'subsector'::text) AND (length((codigo)::text) = 3)) OR ((nivel = 'rama'::text) AND (length((codigo)::text) = 4)) OR ((nivel = 'subrama'::text) AND (length((codigo)::text) = 5)) OR ((nivel = 'clase'::text) AND (length((codigo)::text) = 6))))`
- **CHECK** `scian_nodo_check1`: `CHECK (((padre IS NULL) OR ((length((padre)::text) = (length((codigo)::text) - 1)) AND ("left"((codigo)::text, length((padre)::text)) = (padre)::text))))`
- **CHECK** `scian_nodo_clasificacion_check`: `CHECK ((clasificacion = ANY (ARRAY['oficial'::text, 'hibrida_iiec'::text])))`
- **CHECK** `scian_nodo_codigo_check`: `CHECK (((codigo)::text ~ '^[0-9]{2,6}$'::text))`
- **CHECK** `scian_nodo_nivel_check`: `CHECK ((nivel = ANY (ARRAY['sector'::text, 'subsector'::text, 'rama'::text, 'subrama'::text, 'clase'::text])))`
- **FK** `scian_nodo_padre_fkey`: `FOREIGN KEY (padre) REFERENCES cat.scian_nodo(codigo)`

Indices:

- `scian_padre_ix`: `btree (padre)`

### Tabla `cat.tier`

Cadena OEM <- Tier 1 <- Tier 2 <- Tier 3. El OEM no es un tier: se codifica 0 por convencion tecnica. 9 = Sin informacion.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `tier_id` | smallint | No | PK |  |  |
| `nombre` | text | No | UK |  |  |

Reglas de integridad:

- **CHECK** `tier_tier_id_check`: `CHECK ((tier_id = ANY (ARRAY[0, 1, 2, 3, 9])))`
- **UNICA** `tier_nombre_key`: `UNIQUE (nombre)`

### Vista `cat.v_scian_huerfanos`

Nodos SCIAN sin padre (carga parcial del catalogo). Debe quedar vacia con el catalogo completo de INEGI.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `codigo` | character varying(6) | Si |  |  |  |
| `nivel` | text | Si |  |  |  |
| `nombre` | text | Si |  |  |  |

## Esquema `emp`

### Tabla `emp.empresa_grupo`

Grupo corporativo (empresas.csv / Monografias.csv). Una empresa posee muchas unidades economicas.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_empresa` | integer | No | PK | IDENTIDAD |  |
| `nombre_corporativo` | text | No | UK |  |  |
| `capital_origen` | text | Si |  |  | Pais de origen del capital (texto de la fuente; normalizacion ISO 3166 en ETL E3). |
| `presencia_mundial` | text | Si |  |  |  |
| `tipo_empresa` | text | Si |  |  |  |
| `clasif_interna` | text | Si |  |  |  |

Reglas de integridad:

- **UNICA** `empresa_grupo_nombre_corporativo_key`: `UNIQUE (nombre_corporativo)`

### Tabla `emp.evidencia_registro`

Una fila por UE y registro oficial/comercial (B2B, IMMEX, ALTEX, PROSEC). Sustituye las ~35 columnas en_*/_score/_rfc del CSV ancho.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_evidencia` | bigint | No | PK | IDENTIDAD |  |
| `id_ue` | integer | No | FK→emp.unidad_economica |  |  |
| `fuente` | text | No |  |  |  |
| `score_match` | numeric(5,2) | Si |  |  |  |
| `nombre_registro` | text | Si |  |  |  |
| `tipo_estatus` | text | Si |  |  |  |
| `rfc` | text | Si |  |  | RFC de personas morales (12 caracteres). Acceso restringido: no se publica en el visor. |
| `detalle` | jsonb | No |  | '{}'::jsonb |  |
| `id_fuente` | integer | Si | FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **CHECK** `evidencia_registro_fuente_check`: `CHECK ((fuente = ANY (ARRAY['B2B'::text, 'IMMEX'::text, 'ALTEX'::text, 'PROSEC'::text])))`
- **CHECK** `evidencia_registro_rfc_check`: `CHECK (((rfc IS NULL) OR (rfc ~ '^[A-ZÑ&]{3}[0-9]{6}[A-Z0-9]{3}$'::text)))`
- **CHECK** `evidencia_registro_score_match_check`: `CHECK (((score_match >= (0)::numeric) AND (score_match <= (100)::numeric)))`
- **FK** `evidencia_registro_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`
- **FK** `evidencia_registro_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES emp.unidad_economica(id_ue) ON DELETE CASCADE`
- **UNICA** `evidencia_registro_id_ue_fuente_key`: `UNIQUE (id_ue, fuente)`

Indices:

- `evidencia_fuente_ix`: `btree (fuente)`

### Tabla `emp.ue_correccion`

Bitacora append-only de correcciones de datos (p. ej. DAT-03: 4 longitudes sin punto decimal). Nunca se sobrescribe sin dejar rastro.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_correccion` | bigint | No | PK | IDENTIDAD |  |
| `id_ue` | integer | No | FK→emp.unidad_economica |  |  |
| `campo` | text | No |  |  |  |
| `valor_original` | text | No |  |  |  |
| `valor_corregido` | text | No |  |  |  |
| `regla` | text | No |  |  |  |
| `id_archivo_reporte` | text | Si | FK→meta.archivo_datos |  |  |
| `corregido_en` | timestamp with time zone | No |  | now() |  |

Reglas de integridad:

- **CHECK** `ue_correccion_check`: `CHECK ((valor_original <> valor_corregido))`
- **FK** `ue_correccion_id_archivo_reporte_fkey`: `FOREIGN KEY (id_archivo_reporte) REFERENCES meta.archivo_datos(ruta)`
- **FK** `ue_correccion_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES emp.unidad_economica(id_ue)`

### Tabla `emp.ue_familia`

Familias de proveeduria de la UE, derivadas de b2b_categorias -> IPC -> familia (ETL E5).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→emp.unidad_economica |  |  |
| `familia_id` | smallint | No | PK, FK→cat.familia_proveeduria |  |  |

Reglas de integridad:

- **FK** `ue_familia_familia_id_fkey`: `FOREIGN KEY (familia_id) REFERENCES cat.familia_proveeduria(familia_id)`
- **FK** `ue_familia_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES emp.unidad_economica(id_ue) ON DELETE CASCADE`

### Tabla `emp.ue_tier`

N:M UE-tier: conjunto de tiers posibles con exactamente un principal (indice unico parcial).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→emp.unidad_economica |  |  |
| `tier_id` | smallint | No | PK, FK→cat.tier |  |  |
| `es_principal` | boolean | No |  | false |  |
| `orden` | smallint | No |  | 1 |  |
| `fuente` | text | Si |  |  |  |

Reglas de integridad:

- **FK** `ue_tier_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES emp.unidad_economica(id_ue) ON DELETE CASCADE`
- **FK** `ue_tier_tier_id_fkey`: `FOREIGN KEY (tier_id) REFERENCES cat.tier(tier_id)`

Indices:

- `ue_tier_un_principal`: `btree (id_ue) WHERE es_principal`

### Tabla `emp.unidad_economica`

Registro maestro de unidades economicas. id_ue conserva la clave de DENUE Enriquecido (entero; con ceros a 4 digitos solo para mostrar).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK |  |  |
| `clee` | character(28) | Si | UK |  |  |
| `nombre` | text | No |  |  |  |
| `razon_social` | text | Si |  |  |  |
| `scian` | character varying(6) | Si | FK→cat.scian_nodo |  |  |
| `estrato_id` | smallint | Si | FK→cat.estrato |  |  |
| `cvegeo_mun` | character(5) | Si | FK→geo.municipio |  |  |
| `cve_loc` | character(4) | Si |  |  |  |
| `geom` | geometry(Point,4326) | Si |  |  | Punto WGS84 (lon, lat). Rango de Mexico verificado por CHECK; la pertenencia al municipio se verifica en el quality tester (advertencia). |
| `coord_corregida` | boolean | No |  | false | true si la coordenada fue corregida (DAT-03); detalle y valor original en emp.ue_correccion. |
| `id_empresa` | integer | Si | FK→emp.empresa_grupo |  |  |
| `industria_agrupada` | text | Si | FK→cat.industria_agrupada |  |  |
| `act_seit` | text | Si |  |  |  |
| `score_inst_parcial` | smallint | Si |  |  | Calculado en ETL como 3*IMMEX + 2*PROSEC + 1*ALTEX (0-6). No se importa de la fuente sin recalcular. |
| `nivel_inst_parcial` | text | Si | FK→cat.nivel_institucional |  |  |
| `origen` | text | No |  |  | Origen del registro: DENUE_ENRIQUECIDO (1,990), INEGI_EXTRACTO (extracto INEGI 14-09-2026) o FDM (base de armadoras). |
| `id_archivo_origen` | text | Si | FK→meta.archivo_datos |  |  |
| `fecha_corte_denue` | date | Si |  |  |  |

Reglas de integridad:

- **CHECK** `unidad_economica_check`: `CHECK (((origen <> 'DENUE_ENRIQUECIDO'::text) OR ((scian IS NOT NULL) AND (estrato_id IS NOT NULL) AND (cvegeo_mun IS NOT NULL) AND (geom IS NOT NULL) AND (industria_agrupada IS NOT NULL))))`
- **CHECK** `unidad_economica_clee_check`: `CHECK (((clee IS NULL) OR (clee ~ '^[0-9]{11}[0-9A-Z]{17}$'::text)))`
- **CHECK** `unidad_economica_geom_check`: `CHECK (((geom IS NULL) OR (((st_y((geom)::geometry) >= (14.3)::double precision) AND (st_y((geom)::geometry) <= (32.8)::double precision)) AND ((st_x((geom)::geometry) >= ('-118.6'::numeric)::double precision) AND (st_x((geom)::geometry) <= ('-86.6'::numeric)::double precision)))))`
- **CHECK** `unidad_economica_id_ue_check`: `CHECK ((id_ue > 0))`
- **CHECK** `unidad_economica_origen_check`: `CHECK ((origen = ANY (ARRAY['DENUE_ENRIQUECIDO'::text, 'INEGI_EXTRACTO'::text, 'FDM'::text])))`
- **CHECK** `unidad_economica_score_inst_parcial_check`: `CHECK (((score_inst_parcial >= 0) AND (score_inst_parcial <= 6)))`
- **FK** `unidad_economica_cvegeo_mun_fkey`: `FOREIGN KEY (cvegeo_mun) REFERENCES geo.municipio(cvegeo_mun)`
- **FK** `unidad_economica_estrato_id_fkey`: `FOREIGN KEY (estrato_id) REFERENCES cat.estrato(estrato_id)`
- **FK** `unidad_economica_id_archivo_origen_fkey`: `FOREIGN KEY (id_archivo_origen) REFERENCES meta.archivo_datos(ruta)`
- **FK** `unidad_economica_id_empresa_fkey`: `FOREIGN KEY (id_empresa) REFERENCES emp.empresa_grupo(id_empresa)`
- **FK** `unidad_economica_industria_agrupada_fkey`: `FOREIGN KEY (industria_agrupada) REFERENCES cat.industria_agrupada(codigo)`
- **FK** `unidad_economica_nivel_inst_parcial_fkey`: `FOREIGN KEY (nivel_inst_parcial) REFERENCES cat.nivel_institucional(codigo) ON UPDATE CASCADE`
- **FK** `unidad_economica_scian_fkey`: `FOREIGN KEY (scian) REFERENCES cat.scian_nodo(codigo)`
- **UNICA** `unidad_economica_clee_key`: `UNIQUE (clee)`

Indices:

- `ue_empresa_ix`: `btree (id_empresa) WHERE (id_empresa IS NOT NULL)`
- `ue_geom_gx`: `btree (geom)`
- `ue_mun_ix`: `btree (cvegeo_mun)`
- `ue_nombre_trgm`: `gin (nombre gin_trgm_ops)`
- `ue_scian_ix`: `btree (scian)`

### Vista `emp.v_ue_incompletas`

UE con campos clave vacios (los origenes distintos de DENUE_ENRIQUECIDO pueden tenerlos; deben resolverse antes de publicar).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | Si |  |  |  |
| `nombre` | text | Si |  |  |  |
| `origen` | text | Si |  |  |  |
| `faltantes` | text | Si |  |  |  |

### Vista `emp.v_ue_nivel_inconsistente`

UE cuyo score (3*IMMEX+2*PROSEC+1*ALTEX) cae fuera del rango del nivel institucional asignado.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | Si |  |  |  |
| `score_inst_parcial` | smallint | Si |  |  |  |
| `nivel_inst_parcial` | text | Si |  |  |  |

### Vista `emp.v_ue_sin_tier_principal`

_Sin descripcion_

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | Si |  |  |  |
| `nombre` | text | Si |  |  |  |

## Esquema `oem`

### Tabla `oem.contexto`

Texto de contexto de la monografia por dimension (historia, ambiental, social, economico) con su nivel de verificacion.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→oem.oem_planta |  |  |
| `dimension` | text | No | PK |  |  |
| `texto` | text | No |  |  |  |
| `nivel_verificacion` | text | No |  |  |  |

Reglas de integridad:

- **CHECK** `contexto_dimension_check`: `CHECK ((dimension = ANY (ARRAY['historia'::text, 'ambiental'::text, 'social'::text, 'economico'::text])))`
- **CHECK** `contexto_nivel_verificacion_check`: `CHECK ((nivel_verificacion = ANY (ARRAY['verificado'::text, 'parcial'::text, 'por_verificar'::text])))`
- **FK** `contexto_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE`

### Tabla `oem.contexto_fuente`

Cada afirmacion de contexto (monografia) cita una o varias fuentes: sin fuente no hay afirmacion publicable.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK |  |  |
| `dimension` | text | No | PK |  |  |
| `id_fuente` | integer | No | PK, FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **FK** `contexto_fuente_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`
- **FK** `contexto_fuente_id_ue_dimension_fkey`: `FOREIGN KEY (id_ue, dimension) REFERENCES oem.contexto(id_ue, dimension) ON DELETE CASCADE`

### Tabla `oem.evaluacion_urbana`

Resultado de cada criterio de la evaluacion urbana de una planta (metodologia del FDM), con su fuente.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→oem.oem_planta |  |  |
| `criterio` | text | No | PK |  |  |
| `resultado` | text | No |  |  |  |
| `texto` | text | Si |  |  |  |
| `id_fuente` | integer | Si | FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **CHECK** `evaluacion_urbana_resultado_check`: `CHECK ((resultado = ANY (ARRAY['CONFORME'::text, 'NO_CONFORME'::text, 'PARCIAL'::text, 'NO_EVALUABLE'::text])))`
- **FK** `evaluacion_urbana_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`
- **FK** `evaluacion_urbana_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE`

### Tabla `oem.inversion`

Inversion anunciada o realizada. Nunca se suman monedas distintas; sumable_en_planta marca lo que puede agregarse sin doble conteo.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_inversion` | integer | No | PK | IDENTIDAD |  |
| `id_ue` | integer | No | FK→oem.oem_planta |  |  |
| `tipo` | text | No |  |  |  |
| `concepto` | text | No |  |  |  |
| `monto` | numeric | Si |  |  |  |
| `moneda` | character(3) | Si |  |  |  |
| `anio` | smallint | Si |  |  |  |
| `ambito` | text | No |  |  |  |
| `sumable_en_planta` | boolean | No |  | false |  |
| `id_fuente` | integer | No | FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **CHECK** `inversion_anio_check`: `CHECK (((anio >= 1980) AND (anio <= 2100)))`
- **CHECK** `inversion_check`: `CHECK (((monto IS NULL) = (moneda IS NULL)))`
- **CHECK** `inversion_moneda_check`: `CHECK (((moneda IS NULL) OR (moneda ~ '^[A-Z]{3}$'::text)))`
- **CHECK** `inversion_monto_check`: `CHECK (((monto IS NULL) OR (monto >= (0)::numeric)))`
- **CHECK** `inversion_tipo_check`: `CHECK ((tipo = ANY (ARRAY['PRIVADA'::text, 'PUBLICA'::text, 'PUBLICA_ESPECIE'::text, 'PUBLICA_INCENTIVO'::text])))`
- **FK** `inversion_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`
- **FK** `inversion_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE`

Indices:

- `inversion_ue_ix`: `btree (id_ue)`

### Tabla `oem.oem_modelo`

Modelos fabricados por planta y su tren motriz (ICE, HEV, PHEV, BEV). Origen: Resumen_OEM_Automotriz_Mexico_2026.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→oem.oem_planta |  |  |
| `modelo` | text | No | PK |  |  |
| `tren_motriz` | text | No | PK |  |  |

Reglas de integridad:

- **CHECK** `oem_modelo_tren_motriz_check`: `CHECK ((tren_motriz = ANY (ARRAY['ICE'::text, 'HEV'::text, 'PHEV'::text, 'BEV'::text])))`
- **FK** `oem_modelo_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE`

### Tabla `oem.oem_planta`

Atributos de planta de una unidad economica OEM. Una UE es planta OEM como maximo una vez (1:0..1). Une cat_oem.csv y la Base de Armadoras normalizada.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→emp.unidad_economica |  |  |
| `marca` | text | Si |  |  | Solo una MARCA valida (nunca texto narrativo): lo narrativo vive en marca_nota / nombre_unidad_narrativa (DAT-08). |
| `oem_grupo` | text | Si |  |  |  |
| `segmento` | text | Si |  |  |  |
| `tipo_instalacion` | text | Si |  |  |  |
| `es_planta_ensamble` | boolean | Si |  |  |  |
| `en_oem_planta` | text | Si |  |  |  |
| `en_resumen_2026` | boolean | No |  | false |  |
| `inicio_operaciones` | smallint | Si |  |  |  |
| `pais_origen` | text | Si |  |  |  |
| `planta_inegi_cercana` | text | Si |  |  |  |
| `dist_planta_inegi_km` | numeric | Si |  |  |  |
| `marca_nota` | text | Si |  |  |  |
| `nombre_unidad_narrativa` | text | Si |  |  |  |
| `clee_nota` | text | Si |  |  |  |
| `alerta_identidad` | text | Si |  |  | DAT-09: la CLEE y la marca declarada no se pueden corroborar contra el extracto INEGI; requiere verificacion humana. No cambia el dato. |
| `alerta_identidad_nivel` | text | Si |  |  | Resultado del contraste de identidad (DAT-09). VERIFICADO_HUMANO: una persona confirmo la identidad con una fuente citada en verificacion_nota; la alerta original se conserva en alerta_identidad. |
| `verificacion_nota` | text | Si |  |  | Que se verifico y contra que fuente (cita APA 7 o referencia a doc.fuente_documental). Obligatoria si el nivel es VERIFICADO_HUMANO. |
| `verificado_por` | text | Si |  |  | Persona o rol que verifico la identidad. Obligatoria si el nivel es VERIFICADO_HUMANO. |
| `verificado_en` | date | Si |  |  | Fecha de la verificacion. Obligatoria si el nivel es VERIFICADO_HUMANO. |

Reglas de integridad:

- **CHECK** `oem_planta_alerta_identidad_nivel_check`: `CHECK ((alerta_identidad_nivel = ANY (ARRAY['COHERENTE'::text, 'REVISAR_NOMBRE'::text, 'REVISAR_GEO'::text, 'SIN_MARCA'::text, 'CLEE_NO_ENCONTRADA'::text, 'VERIFICADO_HUMANO'::text])))`
- **CHECK** `oem_planta_dist_planta_inegi_km_check`: `CHECK ((dist_planta_inegi_km >= (0)::numeric))`
- **CHECK** `oem_planta_en_oem_planta_check`: `CHECK ((en_oem_planta = ANY (ARRAY['SI'::text, 'NO'::text, 'POR_CONFIRMAR'::text])))`
- **CHECK** `oem_planta_inicio_operaciones_check`: `CHECK (((inicio_operaciones >= 1900) AND (inicio_operaciones <= 2100)))`
- **CHECK** `oem_planta_marca_check`: `CHECK (((marca IS NULL) OR ((length(marca) <= 40) AND (marca !~ '[«»:]'::text))))`
- **CHECK** `oem_planta_segmento_check`: `CHECK ((segmento = ANY (ARRAY['ligero'::text, 'pesado'::text])))`
- **CHECK** `oem_planta_tipo_instalacion_check`: `CHECK ((tipo_instalacion = ANY (ARRAY['ARMADORA'::text, 'MOTORES'::text, 'ALMACEN_LOGISTICA'::text, 'LABORATORIO'::text, 'PROVEEDOR'::text, 'CENTRO_CAPACITACION'::text, 'FUERA_DE_CATALOGO'::text])))`
- **CHECK** `oem_planta_verificacion_completa`: `CHECK (((alerta_identidad_nivel IS DISTINCT FROM 'VERIFICADO_HUMANO'::text) OR ((verificacion_nota IS NOT NULL) AND (verificado_por IS NOT NULL) AND (verificado_en IS NOT NULL))))`
- **FK** `oem_planta_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES emp.unidad_economica(id_ue)`

### Tabla `oem.planta_poligono`

N:M entre plantas y poligonos con trazabilidad del cruce. Una planta tiene como maximo un poligono confirmado; los PROBABLE_REVISAR esperan decision humana. FID_PDF no es llave confiable.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→oem.oem_planta |  |  |
| `fid_poligono` | smallint | No | PK, FK→oem.poligono_planta |  |  |
| `metodo` | text | No |  |  |  |
| `dist_m` | numeric | Si |  |  |  |
| `estado_enlace` | text | No |  |  |  |
| `poligono_compartido` | boolean | No |  | false |  |
| `revisado_por` | text | Si |  |  | Persona o rol que decidio el cruce. El metodo conserva como se propuso el cruce; la decision humana cambia solo estado_enlace. |
| `revisado_en` | timestamp with time zone | Si |  |  |  |
| `decision_nota` | text | Si |  |  | Motivo de la decision humana sobre el cruce. Requiere revisado_por. |

Reglas de integridad:

- **CHECK** `planta_poligono_check`: `CHECK (((revisado_por IS NULL) OR (revisado_en IS NOT NULL)))`
- **CHECK** `planta_poligono_decision_con_responsable`: `CHECK (((decision_nota IS NULL) OR (revisado_por IS NOT NULL)))`
- **CHECK** `planta_poligono_dist_m_check`: `CHECK ((dist_m >= (0)::numeric))`
- **CHECK** `planta_poligono_estado_enlace_check`: `CHECK ((estado_enlace = ANY (ARRAY['CONFIRMADO'::text, 'CONFIRMADO_ESPACIAL'::text, 'PROBABLE_REVISAR'::text])))`
- **CHECK** `planta_poligono_metodo_check`: `CHECK ((metodo = ANY (ARRAY['ID_POLIGONO_EXCEL+ESPACIAL'::text, 'FID_PDF_EXCEL+ESPACIAL'::text, 'ESPACIAL'::text, 'MANUAL'::text])))`
- **FK** `planta_poligono_fid_poligono_fkey`: `FOREIGN KEY (fid_poligono) REFERENCES oem.poligono_planta(fid_poligono)`
- **FK** `planta_poligono_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE`

Indices:

- `planta_poligono_un_confirmado`: `btree (id_ue) WHERE (estado_enlace = ANY (ARRAY['CONFIRMADO'::text, 'CONFIRMADO_ESPACIAL'::text]))`

### Tabla `oem.poligono_planta`

Poligono (huella satelital) de un centro automotriz: insumo georreferenciado de Nacional_Armadoras_INEGI_IIEc. Geometria valida, WGS84.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `fid_poligono` | smallint | No | PK |  |  |
| `cve_ent` | character(2) | Si | FK→geo.entidad |  |  |
| `marca` | text | No |  |  |  |
| `centro_nombre` | text | Si |  |  |  |
| `centro_tipo` | text | Si |  |  |  |
| `area_ha_declarada` | numeric | Si |  |  |  |
| `area_ha_calc` | numeric | No |  |  | Area recalculada en EPSG:6372 (hectareas). Se compara con area_ha_declarada en el quality tester. |
| `fecha_sat` | text | Si |  |  |  |
| `satelite` | text | Si |  |  |  |
| `geom` | geometry(MultiPolygon,4326) | No |  |  |  |
| `fuente_geometria` | text | No |  |  |  |
| `id_archivo_origen` | text | Si | FK→meta.archivo_datos |  |  |

Reglas de integridad:

- **CHECK** `poligono_planta_area_ha_calc_check`: `CHECK ((area_ha_calc > (0)::numeric))`
- **CHECK** `poligono_planta_area_ha_declarada_check`: `CHECK ((area_ha_declarada > (0)::numeric))`
- **CHECK** `poligono_planta_fid_poligono_check`: `CHECK ((fid_poligono > 0))`
- **CHECK** `poligono_planta_geom_check`: `CHECK (st_isvalid((geom)::geometry))`
- **FK** `poligono_planta_cve_ent_fkey`: `FOREIGN KEY (cve_ent) REFERENCES geo.entidad(cve_ent)`
- **FK** `poligono_planta_id_archivo_origen_fkey`: `FOREIGN KEY (id_archivo_origen) REFERENCES meta.archivo_datos(ruta)`

Indices:

- `poligono_geom_gx`: `btree (geom)`

### Tabla `oem.uso_suelo_serie`

Clase de uso de suelo y vegetacion (INEGI, series I-VII) bajo la planta. Reemplaza el calculo simulado de BUG-05.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | No | PK, FK→oem.oem_planta |  |  |
| `serie` | text | No | PK |  |  |
| `anio` | smallint | No |  |  |  |
| `clase` | text | No |  |  |  |

Reglas de integridad:

- **CHECK** `uso_suelo_serie_anio_check`: `CHECK (((anio >= 1980) AND (anio <= 2100)))`
- **CHECK** `uso_suelo_serie_serie_check`: `CHECK ((serie = ANY (ARRAY['I'::text, 'II'::text, 'III'::text, 'IV'::text, 'V'::text, 'VI'::text, 'VII'::text])))`
- **FK** `uso_suelo_serie_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE`

### Vista `oem.v_planta_poligono_pendiente`

Cruces planta-poligono que esperan decision humana.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | Si |  |  |  |
| `fid_poligono` | smallint | Si |  |  |  |
| `metodo` | text | Si |  |  |  |
| `dist_m` | numeric | Si |  |  |  |

### Vista `oem.v_planta_sin_poligono`

_Sin descripcion_

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_ue` | integer | Si |  |  |  |
| `marca` | text | Si |  |  |  |
| `tipo_instalacion` | text | Si |  |  |  |

## Esquema `red`

### Tabla `red.corrida_modelo`

Una corrida del modelo gravedad + balanceo IPFP. Estado legado_sin_parametros = corrida historica sin parametros guardados (la v2 actual): se conserva pero no es reproducible.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_corrida` | integer | No | PK | IDENTIDAD |  |
| `nombre` | text | No | UK |  |  |
| `estado` | text | No |  |  |  |
| `fecha` | timestamp with time zone | No |  | now() |  |
| `version_codigo` | text | Si |  |  |  |
| `hash_insumos` | character(64) | Si |  |  |  |
| `beta_t1_oem` | numeric | Si |  |  |  |
| `beta_t2_t1` | numeric | Si |  |  |  |
| `beta_t3_t2` | numeric | Si |  |  |  |
| `epsilon_km` | numeric | Si |  |  |  |
| `max_iter` | integer | Si |  |  |  |
| `tolerancia` | numeric | Si |  |  |  |
| `metodo_calibracion` | text | Si |  |  |  |
| `n_vinculos_calibracion` | integer | Si |  |  |  |
| `notas` | text | Si |  |  |  |

Reglas de integridad:

- **CHECK** `corrida_modelo_check`: `CHECK (((estado = 'legado_sin_parametros'::text) OR ((version_codigo IS NOT NULL) AND (hash_insumos IS NOT NULL) AND (beta_t1_oem IS NOT NULL) AND (beta_t2_t1 IS NOT NULL) AND (beta_t3_t2 IS NOT NULL) AND (epsilon_km IS NOT NULL) AND (max_iter IS NOT NULL) AND (tolerancia IS NOT NULL) AND (metodo_calibracion IS NOT NULL))))`
- **CHECK** `corrida_modelo_epsilon_km_check`: `CHECK ((epsilon_km > (0)::numeric))`
- **CHECK** `corrida_modelo_estado_check`: `CHECK ((estado = ANY (ARRAY['legado_sin_parametros'::text, 'reproducible'::text])))`
- **CHECK** `corrida_modelo_hash_insumos_check`: `CHECK (((hash_insumos IS NULL) OR (hash_insumos ~ '^[0-9a-f]{64}$'::text)))`
- **CHECK** `corrida_modelo_max_iter_check`: `CHECK ((max_iter > 0))`
- **CHECK** `corrida_modelo_n_vinculos_calibracion_check`: `CHECK ((n_vinculos_calibracion >= 0))`
- **CHECK** `corrida_modelo_tolerancia_check`: `CHECK ((tolerancia > (0)::numeric))`
- **UNICA** `corrida_modelo_nombre_key`: `UNIQUE (nombre)`

### Tabla `red.enlace_inferido`

Enlace proveedor -> comprador estimado por el modelo. NO es una medicion: el flujo es una estimacion y debe mostrarse con su confianza e intervalo p05-p95.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_corrida` | integer | No | PK, FK→red.corrida_modelo |  |  |
| `id_proveedor` | integer | No | PK, FK→emp.unidad_economica |  |  |
| `id_comprador` | integer | No | PK, FK→emp.unidad_economica |  |  |
| `tier_proveedor` | smallint | No | FK→cat.tier |  |  |
| `tier_comprador` | smallint | No | FK→cat.tier |  |  |
| `enlace` | text | Si |  | GENERADA | Derivada de los tiers: T1-OEM, T2-T1, T3-T2 (el OEM se codifica tier 0 por convencion tecnica). |
| `distancia_km` | numeric | No |  |  | Distancia calculada con las coordenadas vigentes de ambas UE en el momento de la corrida (DAT-03: 209 aristas de la v2 usaron una longitud erronea). |
| `flujo_estimado` | numeric | No |  |  |  |
| `participacion_comprador` | numeric | Si |  |  |  |
| `confiabilidad_nodal` | text | No |  |  | Confiabilidad de los NODOS (alta = ambos confirmados, media = uno, baja = ninguno). Distinta de confianza_enlace, que es del ENLACE. |
| `confianza_enlace` | text | No |  | 'inferido'::text |  |
| `flujo_p05` | numeric | Si |  |  |  |
| `flujo_p95` | numeric | Si |  |  |  |
| `prob_enlace` | numeric | Si |  |  |  |

Reglas de integridad:

- **CHECK** `enlace_inferido_check`: `CHECK ((id_proveedor <> id_comprador))`
- **CHECK** `enlace_inferido_check1`: `CHECK ((tier_comprador = (tier_proveedor - 1)))`
- **CHECK** `enlace_inferido_check2`: `CHECK (((flujo_p05 IS NULL) OR (flujo_p95 IS NULL) OR ((flujo_p05 <= flujo_estimado) AND (flujo_estimado <= flujo_p95))))`
- **CHECK** `enlace_inferido_confiabilidad_nodal_check`: `CHECK ((confiabilidad_nodal = ANY (ARRAY['alta'::text, 'media'::text, 'baja'::text])))`
- **CHECK** `enlace_inferido_confianza_enlace_check`: `CHECK ((confianza_enlace = ANY (ARRAY['confirmado'::text, 'probable'::text, 'inferido'::text])))`
- **CHECK** `enlace_inferido_distancia_km_check`: `CHECK ((distancia_km >= (0)::numeric))`
- **CHECK** `enlace_inferido_flujo_estimado_check`: `CHECK ((flujo_estimado > (0)::numeric))`
- **CHECK** `enlace_inferido_flujo_p05_check`: `CHECK ((flujo_p05 >= (0)::numeric))`
- **CHECK** `enlace_inferido_participacion_comprador_check`: `CHECK (((participacion_comprador >= (0)::numeric) AND (participacion_comprador <= (1)::numeric)))`
- **CHECK** `enlace_inferido_prob_enlace_check`: `CHECK (((prob_enlace >= (0)::numeric) AND (prob_enlace <= (1)::numeric)))`
- **CHECK** `enlace_inferido_tier_comprador_check`: `CHECK ((tier_comprador = ANY (ARRAY[0, 1, 2])))`
- **CHECK** `enlace_inferido_tier_proveedor_check`: `CHECK ((tier_proveedor = ANY (ARRAY[1, 2, 3])))`
- **FK** `enlace_inferido_id_comprador_fkey`: `FOREIGN KEY (id_comprador) REFERENCES emp.unidad_economica(id_ue)`
- **FK** `enlace_inferido_id_corrida_fkey`: `FOREIGN KEY (id_corrida) REFERENCES red.corrida_modelo(id_corrida) ON DELETE CASCADE`
- **FK** `enlace_inferido_id_proveedor_fkey`: `FOREIGN KEY (id_proveedor) REFERENCES emp.unidad_economica(id_ue)`
- **FK** `enlace_inferido_tier_comprador_fkey`: `FOREIGN KEY (tier_comprador) REFERENCES cat.tier(tier_id)`
- **FK** `enlace_inferido_tier_proveedor_fkey`: `FOREIGN KEY (tier_proveedor) REFERENCES cat.tier(tier_id)`

Indices:

- `enlace_comprador_ix`: `btree (id_corrida, id_comprador)`
- `enlace_proveedor_ix`: `btree (id_corrida, id_proveedor)`
- `enlace_tipo_ix`: `btree (id_corrida, enlace)`

### Tabla `red.metrica_nodo`

Metricas de red por UE y por corrida: grados, intermediacion (betweenness), PageRank y comunidad Louvain.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_corrida` | integer | No | PK, FK→red.corrida_modelo |  |  |
| `id_ue` | integer | No | PK, FK→emp.unidad_economica |  |  |
| `grado_in` | integer | No |  |  |  |
| `grado_out` | integer | No |  |  |  |
| `betweenness` | numeric | Si |  |  | Calculada con costo = 1/flujo (mayor flujo = menor costo). |
| `pagerank` | numeric | Si |  |  |  |
| `comunidad_louvain` | integer | Si |  |  |  |

Reglas de integridad:

- **CHECK** `metrica_nodo_betweenness_check`: `CHECK ((betweenness >= (0)::numeric))`
- **CHECK** `metrica_nodo_grado_in_check`: `CHECK ((grado_in >= 0))`
- **CHECK** `metrica_nodo_grado_out_check`: `CHECK ((grado_out >= 0))`
- **CHECK** `metrica_nodo_pagerank_check`: `CHECK ((pagerank >= (0)::numeric))`
- **FK** `metrica_nodo_id_corrida_fkey`: `FOREIGN KEY (id_corrida) REFERENCES red.corrida_modelo(id_corrida) ON DELETE CASCADE`
- **FK** `metrica_nodo_id_ue_fkey`: `FOREIGN KEY (id_ue) REFERENCES emp.unidad_economica(id_ue)`

### Tabla `red.mip_coeficiente`

Coeficientes tecnicos de la matriz insumo-producto (MIP INEGI 2018), sin diagonal (regla de rigor 3). INSUMO PENDIENTE: sin datos.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_coef` | integer | No | PK | IDENTIDAD |  |
| `scian_proveedor` | character varying(6) | No | FK→cat.scian_nodo |  |  |
| `scian_comprador` | character varying(6) | No | FK→cat.scian_nodo |  |  |
| `coeficiente_tecnico` | numeric | No |  |  |  |
| `anio_mip` | smallint | No |  |  |  |
| `id_fuente` | integer | No | FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **CHECK** `mip_coeficiente_anio_mip_check`: `CHECK (((anio_mip >= 1990) AND (anio_mip <= 2100)))`
- **CHECK** `mip_coeficiente_check`: `CHECK (((scian_proveedor)::text <> (scian_comprador)::text))`
- **CHECK** `mip_coeficiente_coeficiente_tecnico_check`: `CHECK ((coeficiente_tecnico >= (0)::numeric))`
- **FK** `mip_coeficiente_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`
- **FK** `mip_coeficiente_scian_comprador_fkey`: `FOREIGN KEY (scian_comprador) REFERENCES cat.scian_nodo(codigo)`
- **FK** `mip_coeficiente_scian_proveedor_fkey`: `FOREIGN KEY (scian_proveedor) REFERENCES cat.scian_nodo(codigo)`
- **UNICA** `mip_coeficiente_scian_proveedor_scian_comprador_anio_mip_key`: `UNIQUE (scian_proveedor, scian_comprador, anio_mip)`

### Vista `red.v_enlace_distancia_inconsistente`

Enlaces cuya distancia guardada no coincide (tolerancia 0.5 % o 1 km) con la gran circulo recalculada desde las coordenadas VIGENTES de las UE. Detecta corridas hechas con coordenadas erroneas (DAT-03).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_corrida` | integer | Si |  |  |  |
| `id_proveedor` | integer | Si |  |  |  |
| `id_comprador` | integer | Si |  |  |  |
| `enlace` | text | Si |  |  |  |
| `distancia_guardada_km` | numeric | Si |  |  |  |
| `distancia_recalculada_km` | double precision | Si |  |  |  |

### Vista `red.v_resumen_corrida`

_Sin descripcion_

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_corrida` | integer | Si |  |  |  |
| `nombre` | text | Si |  |  |  |
| `estado` | text | Si |  |  |  |
| `enlace` | text | Si |  |  |  |
| `n_enlaces` | bigint | Si |  |  |  |
| `distancia_media_km` | numeric | Si |  |  |  |
| `flujo_total` | numeric | Si |  |  |  |

### Tabla `red.vinculo_conocido`

Relacion proveedor-comprador DOCUMENTADA (no inferida). Sirve para calibrar beta y validar con holdout. Hoy sin datos.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_vinculo` | integer | No | PK | IDENTIDAD |  |
| `id_proveedor` | integer | No | FK→emp.unidad_economica |  |  |
| `id_comprador` | integer | No | FK→emp.unidad_economica |  |  |
| `tipo_evidencia` | text | No |  |  |  |
| `fecha_evidencia` | date | Si |  |  |  |
| `nivel_verificacion` | text | No |  |  |  |
| `id_fuente` | integer | No | FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **CHECK** `vinculo_conocido_check`: `CHECK ((id_proveedor <> id_comprador))`
- **CHECK** `vinculo_conocido_nivel_verificacion_check`: `CHECK ((nivel_verificacion = ANY (ARRAY['verificado'::text, 'parcial'::text, 'por_verificar'::text])))`
- **CHECK** `vinculo_conocido_tipo_evidencia_check`: `CHECK ((tipo_evidencia = ANY (ARRAY['directorio'::text, 'informe'::text, 'boletin'::text, 'B2B'::text])))`
- **FK** `vinculo_conocido_id_comprador_fkey`: `FOREIGN KEY (id_comprador) REFERENCES emp.unidad_economica(id_ue)`
- **FK** `vinculo_conocido_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`
- **FK** `vinculo_conocido_id_proveedor_fkey`: `FOREIGN KEY (id_proveedor) REFERENCES emp.unidad_economica(id_ue)`
- **UNICA** `vinculo_conocido_id_proveedor_id_comprador_id_fuente_key`: `UNIQUE (id_proveedor, id_comprador, id_fuente)`

## Esquema `doc`

### Tabla `doc.fuente_documental`

Fuente citable en APA 7. Una fuente es publicable solo si tiene sha256 de la copia verificada.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_fuente` | integer | No | PK | IDENTIDAD |  |
| `cita_apa7` | text | No |  |  |  |
| `tipo` | text | No |  |  |  |
| `url` | text | Si |  |  |  |
| `fecha_consulta` | date | No |  |  |  |
| `sha256` | character(64) | Si |  |  |  |
| `ruta_copia` | text | Si |  |  |  |
| `publicable` | boolean | Si |  | GENERADA | Derivada: true cuando existe sha256 (regla: ningun dato se publica sin fuente verificable). |
| `creado_en` | timestamp with time zone | No |  | now() |  |

Reglas de integridad:

- **CHECK** `fuente_documental_cita_apa7_check`: `CHECK ((length(btrim(cita_apa7)) >= 10))`
- **CHECK** `fuente_documental_sha256_check`: `CHECK (((sha256 IS NULL) OR (sha256 ~ '^[0-9a-f]{64}$'::text)))`
- **CHECK** `fuente_documental_tipo_check`: `CHECK ((tipo = ANY (ARRAY['base'::text, 'informe'::text, 'academica'::text, 'directorio'::text, 'normativa'::text, 'otro'::text])))`
- **CHECK** `fuente_documental_url_check`: `CHECK (((url IS NULL) OR (url ~* '^https?://'::text)))`

### Vista `doc.v_fuentes_no_publicables`

_Sin descripcion_

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id_fuente` | integer | Si |  |  |  |
| `cita_apa7` | text | Si |  |  |  |

## Esquema `meta`

### Tabla `meta.archivo_datos`

Catalogo de cada archivo de datos con huella sha256 (linaje: deriva_de). Resuelve las "tres versiones del directorio" (DAT-01).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `ruta` | text | No | PK |  |  |
| `escala` | text | Si |  |  |  |
| `nombre` | text | No |  |  |  |
| `fuente` | text | Si |  |  |  |
| `anio` | text | Si |  |  |  |
| `version` | text | Si |  |  |  |
| `formato` | text | No |  |  |  |
| `capa_id` | text | Si | FK→meta.capa |  |  |
| `sha256` | character(64) | No |  |  |  |
| `bytes` | bigint | No |  |  |  |
| `estado` | text | No |  | 'por_confirmar'::text |  |
| `id_fuente` | integer | Si | FK→doc.fuente_documental |  |  |
| `deriva_de` | text | Si | FK→meta.archivo_datos |  |  |
| `registrado_en` | timestamp with time zone | No |  | now() |  |

Reglas de integridad:

- **CHECK** `archivo_datos_bytes_check`: `CHECK ((bytes >= 0))`
- **CHECK** `archivo_datos_check`: `CHECK ((deriva_de IS DISTINCT FROM ruta))`
- **CHECK** `archivo_datos_estado_check`: `CHECK ((estado = ANY (ARRAY['verificado'::text, 'asumido'::text, 'por_confirmar'::text])))`
- **CHECK** `archivo_datos_sha256_check`: `CHECK ((sha256 ~ '^[0-9a-f]{64}$'::text))`
- **FK** `archivo_datos_capa_id_fkey`: `FOREIGN KEY (capa_id) REFERENCES meta.capa(capa_id)`
- **FK** `archivo_datos_deriva_de_fkey`: `FOREIGN KEY (deriva_de) REFERENCES meta.archivo_datos(ruta)`
- **FK** `archivo_datos_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`

### Tabla `meta.calidad_resultado`

Resultados del quality tester (ISO 19157-1: completitud, consistencia topologica, exactitud posicional).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `capa_id` | text | No | PK, FK→meta.capa |  |  |
| `prueba_id` | text | No | PK |  |  |
| `fecha` | timestamp with time zone | No | PK | now() |  |
| `valor` | numeric | Si |  |  |  |
| `umbral` | numeric | Si |  |  |  |
| `resultado` | text | No |  |  |  |
| `detalle` | text | Si |  |  |  |

Reglas de integridad:

- **CHECK** `calidad_resultado_resultado_check`: `CHECK ((resultado = ANY (ARRAY['APRUEBA'::text, 'FALLA'::text, 'ADVERTENCIA'::text, 'NO_APLICA'::text])))`
- **FK** `calidad_resultado_capa_id_fkey`: `FOREIGN KEY (capa_id) REFERENCES meta.capa(capa_id)`

### Tabla `meta.capa`

Metadatos ISO 19115-1 de cada capa geografica del visor. capa_id sigue Escala_Nombre_Fuente_Anio.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `capa_id` | text | No | PK |  |  |
| `titulo` | text | No |  |  |  |
| `escala` | text | No |  |  |  |
| `geometria_tipo` | text | No |  |  |  |
| `crs` | text | No |  | 'CRS84'::text |  |
| `llave_union` | text | Si |  |  | Campo que une la capa con la base: cve_ent / cvegeo_mun / id_ue / fid_poligono. |
| `anio` | smallint | Si |  |  |  |
| `resumen` | text | Si |  |  |  |
| `linaje` | text | Si |  |  |  |
| `extension` | geometry(Polygon,4326) | Si |  |  |  |
| `licencia` | text | Si |  |  |  |
| `clasificacion` | text | No |  | 'publica'::text |  |
| `id_fuente` | integer | Si | FK→doc.fuente_documental |  |  |

Reglas de integridad:

- **CHECK** `capa_anio_check`: `CHECK (((anio >= 1990) AND (anio <= 2100)))`
- **CHECK** `capa_capa_id_check`: `CHECK ((capa_id ~ '^[A-Za-z0-9]+(_[A-Za-z0-9]+){2,}$'::text))`
- **CHECK** `capa_clasificacion_check`: `CHECK ((clasificacion = ANY (ARRAY['publica'::text, 'institucional'::text, 'restringida'::text])))`
- **CHECK** `capa_crs_check`: `CHECK ((crs = ANY (ARRAY['CRS84'::text, 'EPSG:4326'::text, 'EPSG:6372'::text])))`
- **CHECK** `capa_escala_check`: `CHECK ((escala = ANY (ARRAY['Global'::text, 'Nacional'::text, 'Estatal'::text, 'Metropolitana'::text, 'Municipal'::text])))`
- **CHECK** `capa_geometria_tipo_check`: `CHECK ((geometria_tipo = ANY (ARRAY['Point'::text, 'MultiPoint'::text, 'LineString'::text, 'MultiLineString'::text, 'Polygon'::text, 'MultiPolygon'::text, 'Ninguna'::text])))`
- **FK** `capa_id_fuente_fkey`: `FOREIGN KEY (id_fuente) REFERENCES doc.fuente_documental(id_fuente)`

### Tabla `meta.migracion`

Control de versiones del esquema: una fila por migracion aplicada (aplicar_migraciones.py).

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `version` | text | No | PK |  |  |
| `descripcion` | text | No |  |  |  |
| `checksum` | character(64) | No |  |  |  |
| `aplicada_en` | timestamp with time zone | No |  | now() |  |
| `aplicada_por` | text | No |  | CURRENT_USER |  |

## Esquema `app`

### Tabla `app.api_cliente`

Clientes de la API (licenciamiento) con limite de peticiones por minuto; la clave se guarda como hash.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id` | uuid | No | PK | gen_random_uuid() |  |
| `nombre` | text | No | UK |  |  |
| `plan` | text | No |  |  |  |
| `limite_rpm` | integer | No |  | 60 |  |
| `api_key_hash` | character(64) | No | UK |  | Se guarda solo el sha256 de la clave; la clave se muestra una unica vez al crearla. |
| `activo` | boolean | No |  | true |  |
| `creado_en` | timestamp with time zone | No |  | now() |  |

Reglas de integridad:

- **CHECK** `api_cliente_api_key_hash_check`: `CHECK ((api_key_hash ~ '^[0-9a-f]{64}$'::text))`
- **CHECK** `api_cliente_limite_rpm_check`: `CHECK ((limite_rpm > 0))`
- **CHECK** `api_cliente_plan_check`: `CHECK ((plan = ANY (ARRAY['abierto'::text, 'institucional'::text, 'licenciado'::text])))`
- **UNICA** `api_cliente_api_key_hash_key`: `UNIQUE (api_key_hash)`
- **UNICA** `api_cliente_nombre_key`: `UNIQUE (nombre)`

### Tabla `app.bitacora`

Bitacora append-only: un disparador impide UPDATE y DELETE. La IP se guarda solo como hash.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id` | bigint | No | PK | IDENTIDAD |  |
| `ts` | timestamp with time zone | No |  | now() |  |
| `usuario_id` | uuid | Si | FK→app.usuario |  |  |
| `cliente_id` | uuid | Si | FK→app.api_cliente |  |  |
| `accion` | text | No |  |  |  |
| `recurso` | text | Si |  |  |  |
| `ip_hash` | character(64) | Si |  |  |  |

Reglas de integridad:

- **CHECK** `bitacora_ip_hash_check`: `CHECK (((ip_hash IS NULL) OR (ip_hash ~ '^[0-9a-f]{64}$'::text)))`
- **FK** `bitacora_cliente_id_fkey`: `FOREIGN KEY (cliente_id) REFERENCES app.api_cliente(id)`
- **FK** `bitacora_usuario_id_fkey`: `FOREIGN KEY (usuario_id) REFERENCES app.usuario(id)`

Indices:

- `bitacora_ts_ix`: `btree (ts)`

### Tabla `app.trabajo_render`

Cola de trabajos de renderizado de monografias, infografias y reportes.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id` | uuid | No | PK | gen_random_uuid() |  |
| `tipo` | text | No |  |  |  |
| `parametros` | jsonb | No |  | '{}'::jsonb |  |
| `estado` | text | No |  | 'pendiente'::text |  |
| `url_resultado` | text | Si |  |  |  |
| `creado` | timestamp with time zone | No |  | now() |  |
| `terminado` | timestamp with time zone | Si |  |  |  |

Reglas de integridad:

- **CHECK** `trabajo_render_check`: `CHECK (((estado <> 'listo'::text) OR (url_resultado IS NOT NULL)))`
- **CHECK** `trabajo_render_estado_check`: `CHECK ((estado = ANY (ARRAY['pendiente'::text, 'en_proceso'::text, 'listo'::text, 'error'::text])))`
- **CHECK** `trabajo_render_tipo_check`: `CHECK ((tipo = ANY (ARRAY['monografia'::text, 'infografia'::text, 'reporte'::text])))`

### Tabla `app.usuario`

Usuarios de la aplicacion. Solo hash Argon2; el acceso es unicamente via API.

| Columna | Tipo | Nulo | Clave | Defecto / generada | Descripcion |
|---|---|---|---|---|---|
| `id` | uuid | No | PK | gen_random_uuid() |  |
| `email` | citext | No | UK |  |  |
| `rol` | text | No |  |  |  |
| `hash_pw` | text | No |  |  | Solo hash Argon2 (el CHECK rechaza cualquier contrasena en claro). |
| `activo` | boolean | No |  | true |  |
| `creado_en` | timestamp with time zone | No |  | now() |  |

Reglas de integridad:

- **CHECK** `usuario_email_check`: `CHECK ((email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'::citext))`
- **CHECK** `usuario_hash_pw_check`: `CHECK ((hash_pw ~~ '$argon2%'::text))`
- **CHECK** `usuario_rol_check`: `CHECK ((rol = ANY (ARRAY['publico'::text, 'institucional'::text, 'admin'::text, 'licenciatario'::text])))`
- **UNICA** `usuario_email_key`: `UNIQUE (email)`
