-- V005 · Empresas, unidades economicas y evidencia
CREATE TABLE emp.empresa_grupo (
    id_empresa         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre_corporativo text NOT NULL UNIQUE,
    capital_origen     text,
    presencia_mundial  text,
    tipo_empresa       text,
    clasif_interna     text
);
COMMENT ON TABLE emp.empresa_grupo IS 'Grupo corporativo (empresas.csv / Monografias.csv). Una empresa posee muchas unidades economicas.';
COMMENT ON COLUMN emp.empresa_grupo.capital_origen IS 'Pais de origen del capital (texto de la fuente; normalizacion ISO 3166 en ETL E3).';

CREATE TABLE emp.unidad_economica (
    id_ue                integer PRIMARY KEY CHECK (id_ue > 0),
    clee                 char(28) UNIQUE CHECK (clee IS NULL OR clee ~ '^[0-9]{11}[0-9A-Z]{17}$'),
    nombre               text NOT NULL,
    razon_social         text,
    scian                varchar(6) REFERENCES cat.scian_nodo(codigo),
    estrato_id           smallint REFERENCES cat.estrato(estrato_id),
    cvegeo_mun           char(5)  REFERENCES geo.municipio(cvegeo_mun),
    cve_loc              char(4),
    geom                 geometry(Point,4326),
    coord_corregida      boolean NOT NULL DEFAULT false,
    id_empresa           integer REFERENCES emp.empresa_grupo(id_empresa),
    industria_agrupada   text    REFERENCES cat.industria_agrupada(codigo),
    act_seit             text,
    score_inst_parcial   smallint CHECK (score_inst_parcial BETWEEN 0 AND 6),
    nivel_inst_parcial   text    REFERENCES cat.nivel_institucional(codigo) ON UPDATE CASCADE,
    origen               text NOT NULL CHECK (origen IN ('DENUE_ENRIQUECIDO','INEGI_EXTRACTO','FDM')),
    id_archivo_origen    text REFERENCES meta.archivo_datos(ruta),
    fecha_corte_denue    date,   -- opcional: el CSV no trae fecha; la version del archivo se identifica por id_archivo_origen (sha256)
    CHECK (geom IS NULL OR (ST_Y(geom) BETWEEN 14.3 AND 32.8 AND ST_X(geom) BETWEEN -118.6 AND -86.6)),   -- contrato 7_Reglas_Validacion
    -- Universo del directorio enriquecido: completitud estricta. Otros origenes pueden tener huecos, listados en emp.v_ue_incompletas.
    CHECK (origen <> 'DENUE_ENRIQUECIDO' OR (scian IS NOT NULL AND estrato_id IS NOT NULL AND cvegeo_mun IS NOT NULL AND geom IS NOT NULL
                                              AND industria_agrupada IS NOT NULL))
);
COMMENT ON TABLE  emp.unidad_economica IS 'Registro maestro de unidades economicas. id_ue conserva la clave de DENUE Enriquecido (entero; con ceros a 4 digitos solo para mostrar).';
COMMENT ON COLUMN emp.unidad_economica.geom IS 'Punto WGS84 (lon, lat). Rango de Mexico verificado por CHECK; la pertenencia al municipio se verifica en el quality tester (advertencia).';
COMMENT ON COLUMN emp.unidad_economica.coord_corregida IS 'true si la coordenada fue corregida (DAT-03); detalle y valor original en emp.ue_correccion.';
COMMENT ON COLUMN emp.unidad_economica.origen IS 'Origen del registro: DENUE_ENRIQUECIDO (1,990), INEGI_EXTRACTO (extracto INEGI 14-09-2026) o FDM (base de armadoras).';
COMMENT ON COLUMN emp.unidad_economica.score_inst_parcial IS 'Calculado en ETL como 3*IMMEX + 2*PROSEC + 1*ALTEX (0-6). No se importa de la fuente sin recalcular.';
CREATE INDEX ue_scian_ix     ON emp.unidad_economica (scian);
CREATE INDEX ue_mun_ix       ON emp.unidad_economica (cvegeo_mun);
CREATE INDEX ue_empresa_ix   ON emp.unidad_economica (id_empresa) WHERE id_empresa IS NOT NULL;
CREATE INDEX ue_geom_gx      ON emp.unidad_economica USING gist (geom);
CREATE INDEX ue_nombre_trgm  ON emp.unidad_economica USING gin (nombre gin_trgm_ops);

CREATE TABLE emp.ue_correccion (
    id_correccion   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ue           integer NOT NULL REFERENCES emp.unidad_economica(id_ue),
    campo           text    NOT NULL,
    valor_original  text    NOT NULL,
    valor_corregido text    NOT NULL,
    regla           text    NOT NULL,
    id_archivo_reporte text REFERENCES meta.archivo_datos(ruta),
    corregido_en    timestamptz NOT NULL DEFAULT now(),
    CHECK (valor_original <> valor_corregido)
);
COMMENT ON TABLE emp.ue_correccion IS 'Bitacora append-only de correcciones de datos (p. ej. DAT-03: 4 longitudes sin punto decimal). Nunca se sobrescribe sin dejar rastro.';

CREATE TABLE emp.ue_tier (
    id_ue        integer  NOT NULL REFERENCES emp.unidad_economica(id_ue) ON DELETE CASCADE,
    tier_id      smallint NOT NULL REFERENCES cat.tier(tier_id),
    es_principal boolean  NOT NULL DEFAULT false,
    orden        smallint NOT NULL DEFAULT 1,
    fuente       text,
    PRIMARY KEY (id_ue, tier_id)
);
CREATE UNIQUE INDEX ue_tier_un_principal ON emp.ue_tier (id_ue) WHERE es_principal;
COMMENT ON TABLE emp.ue_tier IS 'N:M UE-tier: conjunto de tiers posibles con exactamente un principal (indice unico parcial).';

CREATE TABLE emp.ue_familia (
    id_ue       integer  NOT NULL REFERENCES emp.unidad_economica(id_ue) ON DELETE CASCADE,
    familia_id  smallint NOT NULL REFERENCES cat.familia_proveeduria(familia_id),
    PRIMARY KEY (id_ue, familia_id)
);
COMMENT ON TABLE emp.ue_familia IS 'Familias de proveeduria de la UE, derivadas de b2b_categorias -> IPC -> familia (ETL E5).';

CREATE TABLE emp.evidencia_registro (
    id_evidencia   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ue          integer NOT NULL REFERENCES emp.unidad_economica(id_ue) ON DELETE CASCADE,
    fuente         text    NOT NULL CHECK (fuente IN ('B2B','IMMEX','ALTEX','PROSEC')),
    score_match    numeric(5,2) CHECK (score_match BETWEEN 0 AND 100),
    nombre_registro text,
    tipo_estatus   text,
    rfc            text CHECK (rfc IS NULL OR rfc ~ '^[A-ZÑ&]{3}[0-9]{6}[A-Z0-9]{3}$'),
    detalle        jsonb NOT NULL DEFAULT '{}'::jsonb,
    id_fuente      integer REFERENCES doc.fuente_documental(id_fuente),
    UNIQUE (id_ue, fuente)
);
COMMENT ON TABLE  emp.evidencia_registro IS 'Una fila por UE y registro oficial/comercial (B2B, IMMEX, ALTEX, PROSEC). Sustituye las ~35 columnas en_*/_score/_rfc del CSV ancho.';
COMMENT ON COLUMN emp.evidencia_registro.rfc IS 'RFC de personas morales (12 caracteres). Acceso restringido: no se publica en el visor.';
CREATE INDEX evidencia_fuente_ix ON emp.evidencia_registro (fuente);
