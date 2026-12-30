-- V006 · Plantas OEM, poligonos, inversion y contenido de monografia
CREATE TABLE oem.oem_planta (
    id_ue                 integer PRIMARY KEY REFERENCES emp.unidad_economica(id_ue),
    marca                 text CHECK (marca IS NULL OR (length(marca) <= 40 AND marca !~ '[«»:]')),
    oem_grupo             text,
    segmento              text CHECK (segmento IN ('ligero','pesado')),
    tipo_instalacion      text CHECK (tipo_instalacion IN ('ARMADORA','MOTORES','ALMACEN_LOGISTICA','LABORATORIO','PROVEEDOR','CENTRO_CAPACITACION','FUERA_DE_CATALOGO')),
    es_planta_ensamble    boolean,
    en_oem_planta         text CHECK (en_oem_planta IN ('SI','NO','POR_CONFIRMAR')),
    en_resumen_2026       boolean NOT NULL DEFAULT false,
    inicio_operaciones    smallint CHECK (inicio_operaciones BETWEEN 1900 AND 2100),
    pais_origen           text,
    planta_inegi_cercana  text,
    dist_planta_inegi_km  numeric CHECK (dist_planta_inegi_km >= 0),
    marca_nota            text,
    nombre_unidad_narrativa text,
    clee_nota             text,
    alerta_identidad      text,
    alerta_identidad_nivel text CHECK (alerta_identidad_nivel IN ('COHERENTE','REVISAR_NOMBRE','REVISAR_GEO','SIN_MARCA','CLEE_NO_ENCONTRADA'))
);
COMMENT ON TABLE  oem.oem_planta IS 'Atributos de planta de una unidad economica OEM. Una UE es planta OEM como maximo una vez (1:0..1). Une cat_oem.csv y la Base de Armadoras normalizada.';
COMMENT ON COLUMN oem.oem_planta.marca IS 'Solo una MARCA valida (nunca texto narrativo): lo narrativo vive en marca_nota / nombre_unidad_narrativa (DAT-08).';
COMMENT ON COLUMN oem.oem_planta.alerta_identidad IS 'DAT-09: la CLEE y la marca declarada no se pueden corroborar contra el extracto INEGI; requiere verificacion humana. No cambia el dato.';

CREATE TABLE oem.poligono_planta (
    fid_poligono       smallint PRIMARY KEY CHECK (fid_poligono > 0),
    cve_ent            char(2) REFERENCES geo.entidad(cve_ent),
    marca              text NOT NULL,
    centro_nombre      text,
    centro_tipo        text,
    area_ha_declarada  numeric CHECK (area_ha_declarada > 0),
    area_ha_calc       numeric NOT NULL CHECK (area_ha_calc > 0),
    fecha_sat          text,
    satelite           text,
    geom               geometry(MultiPolygon,4326) NOT NULL CHECK (ST_IsValid(geom)),
    fuente_geometria   text NOT NULL,
    id_archivo_origen  text REFERENCES meta.archivo_datos(ruta)
);
COMMENT ON TABLE  oem.poligono_planta IS 'Poligono (huella satelital) de un centro automotriz: insumo georreferenciado de Nacional_Armadoras_INEGI_IIEc. Geometria valida, WGS84.';
COMMENT ON COLUMN oem.poligono_planta.area_ha_calc IS 'Area recalculada en EPSG:6372 (hectareas). Se compara con area_ha_declarada en el quality tester.';
CREATE INDEX poligono_geom_gx ON oem.poligono_planta USING gist (geom);

CREATE TABLE oem.planta_poligono (
    id_ue          integer  NOT NULL REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE,
    fid_poligono   smallint NOT NULL REFERENCES oem.poligono_planta(fid_poligono),
    metodo         text     NOT NULL CHECK (metodo IN ('ID_POLIGONO_EXCEL+ESPACIAL','FID_PDF_EXCEL+ESPACIAL','ESPACIAL','MANUAL')),
    dist_m         numeric  CHECK (dist_m >= 0),
    estado_enlace  text     NOT NULL CHECK (estado_enlace IN ('CONFIRMADO','CONFIRMADO_ESPACIAL','PROBABLE_REVISAR')),
    poligono_compartido boolean NOT NULL DEFAULT false,
    revisado_por   text,
    revisado_en    timestamptz,
    PRIMARY KEY (id_ue, fid_poligono),
    CHECK (revisado_por IS NULL OR revisado_en IS NOT NULL)
);
CREATE UNIQUE INDEX planta_poligono_un_confirmado ON oem.planta_poligono (id_ue) WHERE estado_enlace IN ('CONFIRMADO','CONFIRMADO_ESPACIAL');
COMMENT ON TABLE oem.planta_poligono IS 'N:M entre plantas y poligonos con trazabilidad del cruce. Una planta tiene como maximo un poligono confirmado; los PROBABLE_REVISAR esperan decision humana. FID_PDF no es llave confiable.';

CREATE TABLE oem.oem_modelo (
    id_ue       integer NOT NULL REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE,
    modelo      text    NOT NULL,
    tren_motriz text    NOT NULL CHECK (tren_motriz IN ('ICE','HEV','PHEV','BEV')),
    PRIMARY KEY (id_ue, modelo, tren_motriz)
);

CREATE TABLE oem.uso_suelo_serie (
    id_ue   integer  NOT NULL REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE,
    serie   text     NOT NULL CHECK (serie IN ('I','II','III','IV','V','VI','VII')),
    anio    smallint NOT NULL CHECK (anio BETWEEN 1980 AND 2100),
    clase   text     NOT NULL,
    PRIMARY KEY (id_ue, serie)
);
COMMENT ON TABLE oem.uso_suelo_serie IS 'Clase de uso de suelo y vegetacion (INEGI, series I-VII) bajo la planta. Reemplaza el calculo simulado de BUG-05.';

CREATE TABLE oem.inversion (
    id_inversion  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ue         integer NOT NULL REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE,
    tipo          text    NOT NULL CHECK (tipo IN ('PRIVADA','PUBLICA','PUBLICA_ESPECIE','PUBLICA_INCENTIVO')),
    concepto      text    NOT NULL,
    monto         numeric CHECK (monto IS NULL OR monto >= 0),
    moneda        char(3) CHECK (moneda IS NULL OR moneda ~ '^[A-Z]{3}$'),
    anio          smallint CHECK (anio BETWEEN 1980 AND 2100),
    ambito        text    NOT NULL,
    sumable_en_planta boolean NOT NULL DEFAULT false,
    id_fuente     integer NOT NULL REFERENCES doc.fuente_documental(id_fuente),
    CHECK ((monto IS NULL) = (moneda IS NULL))
);
COMMENT ON TABLE  oem.inversion IS 'Inversion anunciada o realizada. Nunca se suman monedas distintas; sumable_en_planta marca lo que puede agregarse sin doble conteo.';
CREATE INDEX inversion_ue_ix ON oem.inversion (id_ue);

CREATE TABLE oem.evaluacion_urbana (
    id_ue      integer NOT NULL REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE,
    criterio   text    NOT NULL,
    resultado  text    NOT NULL CHECK (resultado IN ('CONFORME','NO_CONFORME','PARCIAL','NO_EVALUABLE')),
    texto      text,
    id_fuente  integer REFERENCES doc.fuente_documental(id_fuente),
    PRIMARY KEY (id_ue, criterio)
);

CREATE TABLE oem.contexto (
    id_ue               integer NOT NULL REFERENCES oem.oem_planta(id_ue) ON DELETE CASCADE,
    dimension           text    NOT NULL CHECK (dimension IN ('historia','ambiental','social','economico')),
    texto               text    NOT NULL,
    nivel_verificacion  text    NOT NULL CHECK (nivel_verificacion IN ('verificado','parcial','por_verificar')),
    PRIMARY KEY (id_ue, dimension)
);

CREATE TABLE oem.contexto_fuente (
    id_ue      integer NOT NULL,
    dimension  text    NOT NULL,
    id_fuente  integer NOT NULL REFERENCES doc.fuente_documental(id_fuente),
    PRIMARY KEY (id_ue, dimension, id_fuente),
    FOREIGN KEY (id_ue, dimension) REFERENCES oem.contexto(id_ue, dimension) ON DELETE CASCADE
);
COMMENT ON TABLE oem.contexto_fuente IS 'Cada afirmacion de contexto (monografia) cita una o varias fuentes: sin fuente no hay afirmacion publicable.';
COMMENT ON TABLE oem.oem_modelo         IS 'Modelos fabricados por planta y su tren motriz (ICE, HEV, PHEV, BEV). Origen: Resumen_OEM_Automotriz_Mexico_2026.';
COMMENT ON TABLE oem.evaluacion_urbana  IS 'Resultado de cada criterio de la evaluacion urbana de una planta (metodologia del FDM), con su fuente.';
COMMENT ON TABLE oem.contexto           IS 'Texto de contexto de la monografia por dimension (historia, ambiental, social, economico) con su nivel de verificacion.';
