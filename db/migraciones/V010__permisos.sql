-- V010 · Permisos minimos por rol de grupo
GRANT USAGE ON SCHEMA geo, cat, emp, oem, red, doc, meta TO iiec_lectura, iiec_etl, iiec_api;
GRANT SELECT ON ALL TABLES IN SCHEMA geo, cat, emp, oem, red, doc, meta TO iiec_lectura, iiec_api;
-- La API publica nunca lee datos de acceso restringido (RFC) ni el esquema app completo.
REVOKE SELECT ON emp.evidencia_registro FROM iiec_lectura, iiec_api;
GRANT SELECT (id_evidencia, id_ue, fuente, score_match, nombre_registro, tipo_estatus, detalle, id_fuente) ON emp.evidencia_registro TO iiec_lectura, iiec_api;
GRANT INSERT, UPDATE, DELETE, SELECT ON ALL TABLES IN SCHEMA geo, cat, emp, oem, red, doc, meta TO iiec_etl;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA emp, oem, red, doc, meta TO iiec_etl;
GRANT USAGE ON SCHEMA app TO iiec_api;
GRANT SELECT, INSERT, UPDATE ON app.usuario, app.api_cliente, app.trabajo_render TO iiec_api;
GRANT SELECT, INSERT ON app.bitacora TO iiec_api;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA app TO iiec_api;
ALTER DEFAULT PRIVILEGES IN SCHEMA geo, cat, emp, oem, red, doc, meta GRANT SELECT ON TABLES TO iiec_lectura, iiec_api;
