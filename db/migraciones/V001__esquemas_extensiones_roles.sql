-- V001 · Esquemas, extensiones y roles de grupo
-- Convenciones: nombres en snake_case sin acentos; claves INEGI como texto con ceros (char); geometrias en EPSG:4326 (CRS84, lon/lat);
-- areas y distancias metricas se calculan transformando a EPSG:6372 (ITRF2008 / LCC Mexico); fechas con zona horaria (timestamptz).
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pg_trgm;      -- busqueda aproximada de nombres (emparejamiento IMMEX/ALTEX/PROSEC/B2B)

CREATE SCHEMA geo;   COMMENT ON SCHEMA geo  IS 'Marco geoestadistico: regiones, entidades, municipios';
CREATE SCHEMA cat;   COMMENT ON SCHEMA cat  IS 'Catalogos y vocabularios controlados (SCIAN, estrato, tier, familias, IPC)';
CREATE SCHEMA emp;   COMMENT ON SCHEMA emp  IS 'Unidades economicas, empresas/grupos y evidencia de registros';
CREATE SCHEMA oem;   COMMENT ON SCHEMA oem  IS 'Plantas OEM (armadoras), poligonos, inversion y monografias de planta';
CREATE SCHEMA red;   COMMENT ON SCHEMA red  IS 'Red de proveeduria: corridas del modelo, enlaces inferidos, vinculos conocidos, metricas';
CREATE SCHEMA doc;   COMMENT ON SCHEMA doc  IS 'Fuentes documentales (APA 7) y trazabilidad';
CREATE SCHEMA meta;  COMMENT ON SCHEMA meta IS 'Metadatos de capas (ISO 19115-1), calidad (ISO 19157-1), catalogo de archivos y migraciones';
CREATE SCHEMA app;   COMMENT ON SCHEMA app  IS 'Aplicacion: usuarios, clientes API, bitacora, trabajos de renderizado (acceso solo via API)';

-- Roles de grupo (sin login). Los usuarios reales se agregan como miembros; nunca se concede superusuario a la aplicacion.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='iiec_lectura') THEN CREATE ROLE iiec_lectura NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='iiec_etl')     THEN CREATE ROLE iiec_etl NOLOGIN;     END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='iiec_api')     THEN CREATE ROLE iiec_api NOLOGIN;     END IF;
END $$;
