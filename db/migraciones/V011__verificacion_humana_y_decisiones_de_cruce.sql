-- V011 · Verificacion humana de identidad de plantas OEM y bitacora de decisiones sobre cruces planta-poligono
-- Origen: decisiones del responsable del proyecto del 2026-12-09 (docs/DECISIONES_2026-12-09.md).
-- Aditiva: no modifica ni elimina datos; solo amplia un catalogo de valores y agrega columnas de trazabilidad.

ALTER TABLE oem.oem_planta DROP CONSTRAINT oem_planta_alerta_identidad_nivel_check;
ALTER TABLE oem.oem_planta ADD CONSTRAINT oem_planta_alerta_identidad_nivel_check
    CHECK (alerta_identidad_nivel IN ('COHERENTE','REVISAR_NOMBRE','REVISAR_GEO','SIN_MARCA','CLEE_NO_ENCONTRADA','VERIFICADO_HUMANO'));

ALTER TABLE oem.oem_planta
    ADD COLUMN verificacion_nota text,
    ADD COLUMN verificado_por    text,
    ADD COLUMN verificado_en     date;
ALTER TABLE oem.oem_planta ADD CONSTRAINT oem_planta_verificacion_completa
    CHECK (alerta_identidad_nivel IS DISTINCT FROM 'VERIFICADO_HUMANO'
           OR (verificacion_nota IS NOT NULL AND verificado_por IS NOT NULL AND verificado_en IS NOT NULL));
COMMENT ON COLUMN oem.oem_planta.alerta_identidad_nivel IS 'Resultado del contraste de identidad (DAT-09). VERIFICADO_HUMANO: una persona confirmo la identidad con una fuente citada en verificacion_nota; la alerta original se conserva en alerta_identidad.';
COMMENT ON COLUMN oem.oem_planta.verificacion_nota IS 'Que se verifico y contra que fuente (cita APA 7 o referencia a doc.fuente_documental). Obligatoria si el nivel es VERIFICADO_HUMANO.';
COMMENT ON COLUMN oem.oem_planta.verificado_por IS 'Persona o rol que verifico la identidad. Obligatoria si el nivel es VERIFICADO_HUMANO.';
COMMENT ON COLUMN oem.oem_planta.verificado_en IS 'Fecha de la verificacion. Obligatoria si el nivel es VERIFICADO_HUMANO.';

ALTER TABLE oem.planta_poligono ADD COLUMN decision_nota text;
ALTER TABLE oem.planta_poligono ADD CONSTRAINT planta_poligono_decision_con_responsable
    CHECK (decision_nota IS NULL OR revisado_por IS NOT NULL);
COMMENT ON COLUMN oem.planta_poligono.revisado_por IS 'Persona o rol que decidio el cruce. El metodo conserva como se propuso el cruce; la decision humana cambia solo estado_enlace.';
COMMENT ON COLUMN oem.planta_poligono.decision_nota IS 'Motivo de la decision humana sobre el cruce. Requiere revisado_por.';
