-- V007 · Red de proveeduria (OEM <- Tier 1 <- Tier 2 <- Tier 3)
CREATE TABLE red.corrida_modelo (
    id_corrida        integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre            text NOT NULL UNIQUE,
    estado            text NOT NULL CHECK (estado IN ('legado_sin_parametros','reproducible')),
    fecha             timestamptz NOT NULL DEFAULT now(),
    version_codigo    text,
    hash_insumos      char(64) CHECK (hash_insumos IS NULL OR hash_insumos ~ '^[0-9a-f]{64}$'),
    beta_t1_oem       numeric,
    beta_t2_t1        numeric,
    beta_t3_t2        numeric,
    epsilon_km        numeric CHECK (epsilon_km > 0),
    max_iter          integer CHECK (max_iter > 0),
    tolerancia        numeric CHECK (tolerancia > 0),
    metodo_calibracion text,
    n_vinculos_calibracion integer CHECK (n_vinculos_calibracion >= 0),
    notas             text,
    -- Una corrida es reproducible solo si guarda TODO lo necesario para repetirla (auditoria v2, prueba 13).
    CHECK (estado = 'legado_sin_parametros' OR
           (version_codigo IS NOT NULL AND hash_insumos IS NOT NULL AND beta_t1_oem IS NOT NULL AND beta_t2_t1 IS NOT NULL AND beta_t3_t2 IS NOT NULL
            AND epsilon_km IS NOT NULL AND max_iter IS NOT NULL AND tolerancia IS NOT NULL AND metodo_calibracion IS NOT NULL))
);
COMMENT ON TABLE  red.corrida_modelo IS 'Una corrida del modelo gravedad + balanceo IPFP. Estado legado_sin_parametros = corrida historica sin parametros guardados (la v2 actual): se conserva pero no es reproducible.';

CREATE TABLE red.enlace_inferido (
    id_corrida            integer  NOT NULL REFERENCES red.corrida_modelo(id_corrida) ON DELETE CASCADE,
    id_proveedor          integer  NOT NULL REFERENCES emp.unidad_economica(id_ue),
    id_comprador          integer  NOT NULL REFERENCES emp.unidad_economica(id_ue),
    tier_proveedor        smallint NOT NULL REFERENCES cat.tier(tier_id) CHECK (tier_proveedor IN (1,2,3)),
    tier_comprador        smallint NOT NULL REFERENCES cat.tier(tier_id) CHECK (tier_comprador IN (0,1,2)),
    enlace                text GENERATED ALWAYS AS (CASE WHEN tier_comprador = 0 THEN 'T' || tier_proveedor || '-OEM'
                                                         ELSE 'T' || tier_proveedor || '-T' || tier_comprador END) STORED,
    distancia_km          numeric  NOT NULL CHECK (distancia_km >= 0),
    flujo_estimado        numeric  NOT NULL CHECK (flujo_estimado > 0),
    participacion_comprador numeric CHECK (participacion_comprador BETWEEN 0 AND 1),
    confiabilidad_nodal   text     NOT NULL CHECK (confiabilidad_nodal IN ('alta','media','baja')),
    confianza_enlace      text     NOT NULL DEFAULT 'inferido' CHECK (confianza_enlace IN ('confirmado','probable','inferido')),
    flujo_p05             numeric  CHECK (flujo_p05 >= 0),
    flujo_p95             numeric,
    prob_enlace           numeric  CHECK (prob_enlace BETWEEN 0 AND 1),
    PRIMARY KEY (id_corrida, id_proveedor, id_comprador),
    CHECK (id_proveedor <> id_comprador),
    CHECK (tier_comprador = tier_proveedor - 1),
    CHECK (flujo_p05 IS NULL OR flujo_p95 IS NULL OR (flujo_p05 <= flujo_estimado AND flujo_estimado <= flujo_p95))
);
COMMENT ON TABLE  red.enlace_inferido IS 'Enlace proveedor -> comprador estimado por el modelo. NO es una medicion: el flujo es una estimacion y debe mostrarse con su confianza e intervalo p05-p95.';
COMMENT ON COLUMN red.enlace_inferido.enlace IS 'Derivada de los tiers: T1-OEM, T2-T1, T3-T2 (el OEM se codifica tier 0 por convencion tecnica).';
COMMENT ON COLUMN red.enlace_inferido.distancia_km IS 'Distancia calculada con las coordenadas vigentes de ambas UE en el momento de la corrida (DAT-03: 209 aristas de la v2 usaron una longitud erronea).';
COMMENT ON COLUMN red.enlace_inferido.confiabilidad_nodal IS 'Confiabilidad de los NODOS (alta = ambos confirmados, media = uno, baja = ninguno). Distinta de confianza_enlace, que es del ENLACE.';
CREATE INDEX enlace_proveedor_ix ON red.enlace_inferido (id_corrida, id_proveedor);
CREATE INDEX enlace_comprador_ix ON red.enlace_inferido (id_corrida, id_comprador);
CREATE INDEX enlace_tipo_ix      ON red.enlace_inferido (id_corrida, enlace);

CREATE TABLE red.vinculo_conocido (
    id_vinculo         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_proveedor       integer NOT NULL REFERENCES emp.unidad_economica(id_ue),
    id_comprador       integer NOT NULL REFERENCES emp.unidad_economica(id_ue),
    tipo_evidencia     text    NOT NULL CHECK (tipo_evidencia IN ('directorio','informe','boletin','B2B')),
    fecha_evidencia    date,
    nivel_verificacion text    NOT NULL CHECK (nivel_verificacion IN ('verificado','parcial','por_verificar')),
    id_fuente          integer NOT NULL REFERENCES doc.fuente_documental(id_fuente),
    CHECK (id_proveedor <> id_comprador),
    UNIQUE (id_proveedor, id_comprador, id_fuente)
);
COMMENT ON TABLE red.vinculo_conocido IS 'Relacion proveedor-comprador DOCUMENTADA (no inferida). Sirve para calibrar beta y validar con holdout. Hoy sin datos.';

CREATE TABLE red.mip_coeficiente (
    id_coef             integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    scian_proveedor     varchar(6) NOT NULL REFERENCES cat.scian_nodo(codigo),
    scian_comprador     varchar(6) NOT NULL REFERENCES cat.scian_nodo(codigo),
    coeficiente_tecnico numeric NOT NULL CHECK (coeficiente_tecnico >= 0),
    anio_mip            smallint NOT NULL CHECK (anio_mip BETWEEN 1990 AND 2100),
    id_fuente           integer NOT NULL REFERENCES doc.fuente_documental(id_fuente),
    CHECK (scian_proveedor <> scian_comprador),
    UNIQUE (scian_proveedor, scian_comprador, anio_mip)
);
COMMENT ON TABLE red.mip_coeficiente IS 'Coeficientes tecnicos de la matriz insumo-producto (MIP INEGI 2018), sin diagonal (regla de rigor 3). INSUMO PENDIENTE: sin datos.';

CREATE TABLE red.metrica_nodo (
    id_corrida      integer NOT NULL REFERENCES red.corrida_modelo(id_corrida) ON DELETE CASCADE,
    id_ue           integer NOT NULL REFERENCES emp.unidad_economica(id_ue),
    grado_in        integer NOT NULL CHECK (grado_in >= 0),
    grado_out       integer NOT NULL CHECK (grado_out >= 0),
    betweenness     numeric CHECK (betweenness >= 0),
    pagerank        numeric CHECK (pagerank >= 0),
    comunidad_louvain integer,
    PRIMARY KEY (id_corrida, id_ue)
);
COMMENT ON COLUMN red.metrica_nodo.betweenness IS 'Calculada con costo = 1/flujo (mayor flujo = menor costo).';
COMMENT ON TABLE red.metrica_nodo IS 'Metricas de red por UE y por corrida: grados, intermediacion (betweenness), PageRank y comunidad Louvain.';
