-- V009 · Vistas de calidad y de consumo. Las de calidad alimentan el quality tester: deben devolver 0 filas cuando el dato es sano.
CREATE VIEW emp.v_ue_incompletas AS
SELECT id_ue, nombre, origen,
       concat_ws(', ', CASE WHEN scian      IS NULL THEN 'sin scian' END, CASE WHEN estrato_id IS NULL THEN 'sin estrato' END,
                       CASE WHEN cvegeo_mun IS NULL THEN 'sin municipio' END, CASE WHEN geom IS NULL THEN 'sin coordenadas' END,
                       CASE WHEN clee       IS NULL THEN 'sin clee' END) AS faltantes
FROM emp.unidad_economica
WHERE scian IS NULL OR estrato_id IS NULL OR cvegeo_mun IS NULL OR geom IS NULL OR clee IS NULL;
COMMENT ON VIEW emp.v_ue_incompletas IS 'UE con campos clave vacios (los origenes distintos de DENUE_ENRIQUECIDO pueden tenerlos; deben resolverse antes de publicar).';

CREATE VIEW emp.v_ue_sin_tier_principal AS
SELECT u.id_ue, u.nombre FROM emp.unidad_economica u
WHERE u.origen = 'DENUE_ENRIQUECIDO' AND NOT EXISTS (SELECT 1 FROM emp.ue_tier t WHERE t.id_ue = u.id_ue AND t.es_principal);

CREATE VIEW emp.v_ue_nivel_inconsistente AS
SELECT u.id_ue, u.score_inst_parcial, u.nivel_inst_parcial FROM emp.unidad_economica u
JOIN cat.nivel_institucional n ON n.codigo = u.nivel_inst_parcial
WHERE u.score_inst_parcial IS NOT NULL AND u.score_inst_parcial NOT BETWEEN n.score_min AND n.score_max;
COMMENT ON VIEW emp.v_ue_nivel_inconsistente IS 'UE cuyo score (3*IMMEX+2*PROSEC+1*ALTEX) cae fuera del rango del nivel institucional asignado.';

CREATE VIEW cat.v_scian_huerfanos AS
SELECT codigo, nivel, nombre FROM cat.scian_nodo WHERE nivel <> 'sector' AND padre IS NULL;
COMMENT ON VIEW cat.v_scian_huerfanos IS 'Nodos SCIAN sin padre (carga parcial del catalogo). Debe quedar vacia con el catalogo completo de INEGI.';

CREATE VIEW doc.v_fuentes_no_publicables AS
SELECT id_fuente, cita_apa7 FROM doc.fuente_documental WHERE NOT publicable;

CREATE VIEW oem.v_planta_poligono_pendiente AS
SELECT p.id_ue, p.fid_poligono, p.metodo, p.dist_m FROM oem.planta_poligono p WHERE p.estado_enlace = 'PROBABLE_REVISAR';
COMMENT ON VIEW oem.v_planta_poligono_pendiente IS 'Cruces planta-poligono que esperan decision humana.';

CREATE VIEW oem.v_planta_sin_poligono AS
SELECT o.id_ue, o.marca, o.tipo_instalacion FROM oem.oem_planta o
WHERE NOT EXISTS (SELECT 1 FROM oem.planta_poligono p WHERE p.id_ue = o.id_ue AND p.estado_enlace IN ('CONFIRMADO','CONFIRMADO_ESPACIAL'));

CREATE VIEW red.v_enlace_distancia_inconsistente AS
SELECT e.id_corrida, e.id_proveedor, e.id_comprador, e.enlace, e.distancia_km AS distancia_guardada_km, d.km AS distancia_recalculada_km
FROM red.enlace_inferido e
JOIN emp.unidad_economica p ON p.id_ue = e.id_proveedor
JOIN emp.unidad_economica c ON c.id_ue = e.id_comprador
CROSS JOIN LATERAL (SELECT 2 * 6371.0088 * asin(sqrt(
        power(sin(radians(ST_Y(c.geom) - ST_Y(p.geom)) / 2), 2) +
        cos(radians(ST_Y(p.geom))) * cos(radians(ST_Y(c.geom))) * power(sin(radians(ST_X(c.geom) - ST_X(p.geom)) / 2), 2))) AS km) d
WHERE p.geom IS NOT NULL AND c.geom IS NOT NULL
  AND abs(e.distancia_km - d.km) > greatest(1.0, 0.005 * e.distancia_km);
COMMENT ON VIEW red.v_enlace_distancia_inconsistente IS 'Enlaces cuya distancia guardada no coincide (tolerancia 0.5 % o 1 km) con la gran circulo recalculada desde las coordenadas VIGENTES de las UE. Detecta corridas hechas con coordenadas erroneas (DAT-03).';

CREATE VIEW red.v_resumen_corrida AS
SELECT c.id_corrida, c.nombre, c.estado, e.enlace, count(*) AS n_enlaces, round(avg(e.distancia_km), 1) AS distancia_media_km, round(sum(e.flujo_estimado), 1) AS flujo_total
FROM red.corrida_modelo c JOIN red.enlace_inferido e USING (id_corrida) GROUP BY c.id_corrida, c.nombre, c.estado, e.enlace;
