-- V002 · Trazabilidad documental y metadatos (se crea primero: lo referencian casi todas las demas tablas)
CREATE TABLE doc.fuente_documental (
    id_fuente       integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    cita_apa7       text    NOT NULL CHECK (length(btrim(cita_apa7)) >= 10),
    tipo            text    NOT NULL CHECK (tipo IN ('base','informe','academica','directorio','normativa','otro')),
    url             text    CHECK (url IS NULL OR url ~* '^https?://'),
    fecha_consulta  date    NOT NULL,
    sha256          char(64) CHECK (sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$'),
    ruta_copia      text,
    publicable      boolean GENERATED ALWAYS AS (sha256 IS NOT NULL) STORED,
    creado_en       timestamptz NOT NULL DEFAULT now()
);
COMMENT ON TABLE  doc.fuente_documental IS 'Fuente citable en APA 7. Una fuente es publicable solo si tiene sha256 de la copia verificada.';
COMMENT ON COLUMN doc.fuente_documental.publicable IS 'Derivada: true cuando existe sha256 (regla: ningun dato se publica sin fuente verificable).';

CREATE TABLE meta.capa (
    capa_id        text PRIMARY KEY CHECK (capa_id ~ '^[A-Za-z0-9]+(_[A-Za-z0-9]+){2,}$'),
    titulo         text NOT NULL,
    escala         text NOT NULL CHECK (escala IN ('Global','Nacional','Estatal','Metropolitana','Municipal')),
    geometria_tipo text NOT NULL CHECK (geometria_tipo IN ('Point','MultiPoint','LineString','MultiLineString','Polygon','MultiPolygon','Ninguna')),
    crs            text NOT NULL DEFAULT 'CRS84' CHECK (crs IN ('CRS84','EPSG:4326','EPSG:6372')),
    llave_union    text,
    anio           smallint CHECK (anio BETWEEN 1990 AND 2100),
    resumen        text,
    linaje         text,
    extension      geometry(Polygon,4326),
    licencia       text,
    clasificacion  text NOT NULL DEFAULT 'publica' CHECK (clasificacion IN ('publica','institucional','restringida')),
    id_fuente      integer REFERENCES doc.fuente_documental(id_fuente)
);
COMMENT ON TABLE  meta.capa IS 'Metadatos ISO 19115-1 de cada capa geografica del visor. capa_id sigue Escala_Nombre_Fuente_Anio.';
COMMENT ON COLUMN meta.capa.llave_union IS 'Campo que une la capa con la base: cve_ent | cvegeo_mun | id_ue | fid_poligono.';

CREATE TABLE meta.archivo_datos (
    ruta        text PRIMARY KEY,
    escala      text,
    nombre      text NOT NULL,
    fuente      text,
    anio        text,
    version     text,
    formato     text NOT NULL,
    capa_id     text REFERENCES meta.capa(capa_id),
    sha256      char(64) NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    bytes       bigint   NOT NULL CHECK (bytes >= 0),
    estado      text     NOT NULL DEFAULT 'por_confirmar' CHECK (estado IN ('verificado','asumido','por_confirmar')),
    id_fuente   integer  REFERENCES doc.fuente_documental(id_fuente),
    deriva_de   text     REFERENCES meta.archivo_datos(ruta),
    registrado_en timestamptz NOT NULL DEFAULT now(),
    CHECK (deriva_de IS DISTINCT FROM ruta)
);
COMMENT ON TABLE meta.archivo_datos IS 'Catalogo de cada archivo de datos con huella sha256 (linaje: deriva_de). Resuelve las "tres versiones del directorio" (DAT-01).';

CREATE TABLE meta.calidad_resultado (
    capa_id   text        NOT NULL REFERENCES meta.capa(capa_id),
    prueba_id text        NOT NULL,
    fecha     timestamptz NOT NULL DEFAULT now(),
    valor     numeric,
    umbral    numeric,
    resultado text        NOT NULL CHECK (resultado IN ('APRUEBA','FALLA','ADVERTENCIA','NO_APLICA')),
    detalle   text,
    PRIMARY KEY (capa_id, prueba_id, fecha)
);
COMMENT ON TABLE meta.calidad_resultado IS 'Resultados del quality tester (ISO 19157-1: completitud, consistencia topologica, exactitud posicional).';

CREATE TABLE meta.migracion (
    version      text PRIMARY KEY,
    descripcion  text NOT NULL,
    checksum     char(64) NOT NULL,
    aplicada_en  timestamptz NOT NULL DEFAULT now(),
    aplicada_por text NOT NULL DEFAULT current_user
);
COMMENT ON TABLE meta.migracion IS 'Control de versiones del esquema: una fila por migracion aplicada (aplicar_migraciones.py).';
