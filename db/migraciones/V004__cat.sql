-- V004 · Catalogos
CREATE TABLE cat.scian_nodo (
    codigo        varchar(6) PRIMARY KEY CHECK (codigo ~ '^[0-9]{2,6}$'),
    nivel         text NOT NULL CHECK (nivel IN ('sector','subsector','rama','subrama','clase')),
    padre         varchar(6) REFERENCES cat.scian_nodo(codigo),
    nombre        text NOT NULL,
    clasificacion text NOT NULL DEFAULT 'oficial' CHECK (clasificacion IN ('oficial','hibrida_iiec')),
    CHECK ((nivel = 'sector'    AND length(codigo) = 2) OR (nivel = 'subsector' AND length(codigo) = 3) OR
           (nivel = 'rama'      AND length(codigo) = 4) OR (nivel = 'subrama'   AND length(codigo) = 5) OR
           (nivel = 'clase'     AND length(codigo) = 6)),
    CHECK (padre IS NULL OR (length(padre) = length(codigo) - 1 AND left(codigo, length(padre)) = padre))
);
COMMENT ON TABLE  cat.scian_nodo IS 'Arbol SCIAN Mexico 2023 (autorreferenciado). El padre es el prefijo un digito mas corto.';
COMMENT ON COLUMN cat.scian_nodo.clasificacion IS 'oficial = INEGI; hibrida_iiec = ampliacion del proyecto para servicios SEIT.';
CREATE INDEX scian_padre_ix ON cat.scian_nodo (padre);

CREATE TABLE cat.estrato (
    estrato_id            smallint PRIMARY KEY CHECK (estrato_id BETWEEN 1 AND 7),
    descripcion           text NOT NULL UNIQUE,
    personal_min          integer NOT NULL CHECK (personal_min >= 0),
    personal_max          integer CHECK (personal_max IS NULL OR personal_max >= personal_min),
    punto_medio_supuesto  numeric NOT NULL CHECK (punto_medio_supuesto >= personal_min)
);
COMMENT ON TABLE  cat.estrato IS 'Estratos de personal ocupado de DENUE. Un directorio da rangos, no personal exacto.';
COMMENT ON COLUMN cat.estrato.punto_medio_supuesto IS 'SUPUESTO documentado: punto medio del rango; 251 y mas = 400. Todo calculo que lo use debe declararlo como estimado.';

CREATE TABLE cat.tier (
    tier_id     smallint PRIMARY KEY CHECK (tier_id IN (0,1,2,3,9)),
    nombre      text NOT NULL UNIQUE
);
COMMENT ON TABLE cat.tier IS 'Cadena OEM <- Tier 1 <- Tier 2 <- Tier 3. El OEM no es un tier: se codifica 0 por convencion tecnica. 9 = Sin informacion.';

CREATE TABLE cat.industria_agrupada (
    codigo       text PRIMARY KEY,
    descripcion  text NOT NULL
);
COMMENT ON TABLE cat.industria_agrupada IS 'IA (automotriz), IE (electrica), IElect (electronica), Serv. SEIT y combinaciones 1-9 de la columna 19 de DENUE Enriquecido.';

CREATE TABLE cat.nivel_institucional (
    codigo       text PRIMARY KEY,
    descripcion  text NOT NULL,
    orden        smallint NOT NULL UNIQUE,
    score_min    smallint NOT NULL CHECK (score_min BETWEEN 0 AND 6),
    score_max    smallint NOT NULL,
    CHECK (score_max BETWEEN score_min AND 6)
);
COMMENT ON TABLE cat.nivel_institucional IS 'Nivel de respaldo institucional parcial (score 3*IMMEX + 2*PROSEC + 1*ALTEX). El rotulo NUCLEO_CONFIRMADO esta pendiente de renombrar (decision del IIEc); como es una fila, el cambio es un UPDATE.';

CREATE TABLE cat.familia_proveeduria (
    familia_id  smallint PRIMARY KEY,
    nombre      text NOT NULL UNIQUE
);
COMMENT ON TABLE cat.familia_proveeduria IS 'Vocabulario cerrado de familias funcionales de proveeduria (diez en el diseno del proyecto).';

CREATE TABLE cat.ipc (
    ipc_id            integer PRIMARY KEY,
    nombre_ipc        text NOT NULL UNIQUE,
    tier_preliminar   smallint REFERENCES cat.tier(tier_id),
    tier_recomendado  smallint REFERENCES cat.tier(tier_id),
    dictamen          text CHECK (dictamen IN ('confirmado','condicional','requiere_evidencia'))
);
COMMENT ON TABLE cat.ipc IS 'Diccionario de insumos, productos y categorias (IPC) con tier preliminar y recomendado (444 en el diccionario del proyecto).';

CREATE TABLE cat.ipc_familia (
    ipc_id      integer  NOT NULL REFERENCES cat.ipc(ipc_id) ON DELETE CASCADE,
    familia_id  smallint NOT NULL REFERENCES cat.familia_proveeduria(familia_id),
    PRIMARY KEY (ipc_id, familia_id)
);
COMMENT ON TABLE cat.ipc_familia IS 'N:M: un IPC puede pertenecer a varias familias funcionales (separador | en el origen).';
