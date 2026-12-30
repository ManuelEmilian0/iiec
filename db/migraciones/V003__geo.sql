-- V003 · Marco geoestadistico
CREATE TABLE geo.region (
    region_id  smallint PRIMARY KEY CHECK (region_id BETWEEN 1 AND 8),
    nombre     text NOT NULL UNIQUE,
    geom       geometry(MultiPolygon,4326) CHECK (geom IS NULL OR ST_IsValid(geom))
);
COMMENT ON TABLE geo.region IS 'Regiones del proyecto (esquema de 8 regiones de REGIONES.csv). No son regiones oficiales de INEGI.';

CREATE TABLE geo.entidad (
    cve_ent    char(2) PRIMARY KEY CHECK (cve_ent ~ '^(0[1-9]|[12][0-9]|3[0-2])$'),
    nombre     text NOT NULL,
    region_id  smallint NOT NULL REFERENCES geo.region(region_id),
    geom       geometry(MultiPolygon,4326) CHECK (geom IS NULL OR ST_IsValid(geom))
);
COMMENT ON COLUMN geo.entidad.cve_ent IS 'Clave de entidad INEGI de 2 digitos con cero a la izquierda (nunca entero).';

CREATE TABLE geo.municipio (
    cvegeo_mun char(5) PRIMARY KEY CHECK (cvegeo_mun ~ '^[0-9]{5}$'),
    cve_ent    char(2) NOT NULL REFERENCES geo.entidad(cve_ent),
    cve_mun    char(3) NOT NULL CHECK (cve_mun ~ '^[0-9]{3}$'),
    nombre     text NOT NULL,
    geom       geometry(MultiPolygon,4326) CHECK (geom IS NULL OR ST_IsValid(geom)),
    CHECK (cvegeo_mun = cve_ent || cve_mun)
);
COMMENT ON COLUMN geo.municipio.cvegeo_mun IS 'cve_ent || cve_mun (5 digitos). Llave de union de todas las capas municipales (cve_umun en GeoJSON).';
CREATE INDEX municipio_ent_ix  ON geo.municipio (cve_ent);
CREATE INDEX municipio_geom_gx ON geo.municipio USING gist (geom);
COMMENT ON TABLE geo.entidad   IS 'Las 32 entidades federativas (clave INEGI de 2 digitos) con su region del proyecto.';
COMMENT ON TABLE geo.municipio IS 'Municipios del Marco Geoestadistico (cvegeo_mun de 5 digitos). La geometria se carga aparte; la llave es lo que une todas las capas.';
