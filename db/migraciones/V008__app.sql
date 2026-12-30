-- V008 · Aplicacion (acceso solo a traves de la API; nunca directo desde el navegador)
CREATE TABLE app.usuario (
    id        uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email     citext NOT NULL UNIQUE CHECK (email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
    rol       text   NOT NULL CHECK (rol IN ('publico','institucional','admin','licenciatario')),
    hash_pw   text   NOT NULL CHECK (hash_pw LIKE '$argon2%'),
    activo    boolean NOT NULL DEFAULT true,
    creado_en timestamptz NOT NULL DEFAULT now()
);
COMMENT ON COLUMN app.usuario.hash_pw IS 'Solo hash Argon2 (el CHECK rechaza cualquier contrasena en claro).';

CREATE TABLE app.api_cliente (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre        text NOT NULL UNIQUE,
    plan          text NOT NULL CHECK (plan IN ('abierto','institucional','licenciado')),
    limite_rpm    integer NOT NULL DEFAULT 60 CHECK (limite_rpm > 0),
    api_key_hash  char(64) NOT NULL UNIQUE CHECK (api_key_hash ~ '^[0-9a-f]{64}$'),
    activo        boolean NOT NULL DEFAULT true,
    creado_en     timestamptz NOT NULL DEFAULT now()
);
COMMENT ON COLUMN app.api_cliente.api_key_hash IS 'Se guarda solo el sha256 de la clave; la clave se muestra una unica vez al crearla.';

CREATE TABLE app.bitacora (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ts         timestamptz NOT NULL DEFAULT now(),
    usuario_id uuid REFERENCES app.usuario(id),
    cliente_id uuid REFERENCES app.api_cliente(id),
    accion     text NOT NULL,
    recurso    text,
    ip_hash    char(64) CHECK (ip_hash IS NULL OR ip_hash ~ '^[0-9a-f]{64}$')
);
COMMENT ON TABLE app.bitacora IS 'Bitacora append-only: un disparador impide UPDATE y DELETE. La IP se guarda solo como hash.';
CREATE FUNCTION app.bloquear_modificacion() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'app.bitacora es de solo anexado (append-only): % no permitido', TG_OP; END $$;
CREATE TRIGGER bitacora_solo_anexar BEFORE UPDATE OR DELETE ON app.bitacora
    FOR EACH ROW EXECUTE FUNCTION app.bloquear_modificacion();
CREATE INDEX bitacora_ts_ix ON app.bitacora (ts);

CREATE TABLE app.trabajo_render (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    tipo          text NOT NULL CHECK (tipo IN ('monografia','infografia','reporte')),
    parametros    jsonb NOT NULL DEFAULT '{}'::jsonb,
    estado        text NOT NULL DEFAULT 'pendiente' CHECK (estado IN ('pendiente','en_proceso','listo','error')),
    url_resultado text,
    creado        timestamptz NOT NULL DEFAULT now(),
    terminado     timestamptz,
    CHECK (estado <> 'listo' OR url_resultado IS NOT NULL)
);
COMMENT ON TABLE app.usuario        IS 'Usuarios de la aplicacion. Solo hash Argon2; el acceso es unicamente via API.';
COMMENT ON TABLE app.api_cliente    IS 'Clientes de la API (licenciamiento) con limite de peticiones por minuto; la clave se guarda como hash.';
COMMENT ON TABLE app.trabajo_render IS 'Cola de trabajos de renderizado de monografias, infografias y reportes.';
