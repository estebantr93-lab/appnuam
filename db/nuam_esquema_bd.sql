-- =====================================================================
-- nuam · Mantenedor de Calificaciones Tributarias
-- Modelo de datos estructurado (Actividad 4, CE 2.1.4) · PostgreSQL >= 15 (S-12)
-- Decisiones: D-04 (eliminación física + log), D-06 a D-09. Supuestos: S-04, S-05, S-09 a S-12.
-- =====================================================================

-- ---------- 1. Corredor ----------
CREATE TABLE corredor (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(100) NOT NULL UNIQUE
);

-- ---------- 2. Usuario (baja lógica: activo; el Administrador es de nuam y no tiene corredor) ----------
CREATE TABLE usuario (
    id                 SERIAL PRIMARY KEY,
    corredor_id        INT NULL REFERENCES corredor(id),   -- NULL = Administrador de nuam (D-11)
    nombre_usuario     VARCHAR(50)  NOT NULL UNIQUE,
    contrasena_hash    VARCHAR(255) NOT NULL,
    rol                VARCHAR(13)  NOT NULL
                       CHECK (rol IN ('CONSULTOR','OPERADOR','SUPERVISOR','ADMINISTRADOR')),
    activo             BOOLEAN  NOT NULL DEFAULT TRUE,
    intentos_fallidos  SMALLINT NOT NULL DEFAULT 0 CHECK (intentos_fallidos BETWEEN 0 AND 5),
    bloqueado_hasta    TIMESTAMPTZ NULL,
    CONSTRAINT ck_usuario_corredor CHECK ((rol = 'ADMINISTRADOR') = (corredor_id IS NULL))
);

-- ---------- 3. Instrumento (no inscrito = pertenece a un corredor) ----------
CREATE TABLE instrumento (
    id              SERIAL PRIMARY KEY,
    corredor_id     INT NULL REFERENCES corredor(id),
    codigo          VARCHAR(50) NOT NULL,
    mercado         VARCHAR(13) NOT NULL CHECK (mercado IN ('ACCIONES','CFI','FONDOS_MUTUOS')),
    inscrito_bolsa  BOOLEAN NOT NULL,
    CONSTRAINT ck_instrumento_inscrito CHECK (inscrito_bolsa = (corredor_id IS NULL))
);
CREATE UNIQUE INDEX ux_instrumento_bolsa    ON instrumento (codigo, mercado) WHERE corredor_id IS NULL;
CREATE UNIQUE INDEX ux_instrumento_corredor ON instrumento (codigo, mercado, corredor_id) WHERE corredor_id IS NOT NULL;

-- ---------- 4. Evento de capital (llave S-04: mercado + instrumento + ejercicio + secuencia) ----------
CREATE TABLE evento_capital (
    id                BIGSERIAL PRIMARY KEY,
    instrumento_id    INT NOT NULL REFERENCES instrumento(id),
    ejercicio         SMALLINT NOT NULL CHECK (ejercicio BETWEEN 1900 AND 9999),
    secuencia_evento  BIGINT NOT NULL CHECK (secuencia_evento > 0),
    CONSTRAINT uq_evento UNIQUE (instrumento_id, ejercicio, secuencia_evento)
);

-- ---------- 5. Carga masiva y sus filas ----------
CREATE TABLE carga_masiva (
    id              BIGSERIAL PRIMARY KEY,
    usuario_id      INT NOT NULL REFERENCES usuario(id),
    corredor_id     INT NOT NULL REFERENCES corredor(id),
    tipo            VARCHAR(8)  NOT NULL CHECK (tipo IN ('MONTOS','FACTORES')),
    nombre_archivo  VARCHAR(255) NOT NULL,
    ruta_blob       VARCHAR(400) NOT NULL UNIQUE,
    hash_sha256     CHAR(64)     NOT NULL,
    fecha_hora      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    estado          VARCHAR(14)  NOT NULL DEFAULT 'SUBIDA'
                    CHECK (estado IN ('SUBIDA','RECHAZADA','PREVISUALIZADA','CON_ERRORES','LISTA','GRABADA','REVERTIDA','CANCELADA')),
    insertadas      INT NOT NULL DEFAULT 0,
    actualizadas    INT NOT NULL DEFAULT 0
);

CREATE TABLE carga_fila (
    id            BIGSERIAL PRIMARY KEY,
    carga_id      BIGINT NOT NULL REFERENCES carga_masiva(id) ON DELETE CASCADE,  -- composición
    numero_fila   INT NOT NULL CHECK (numero_fila > 0),
    datos         JSONB NOT NULL,
    valida        BOOLEAN NOT NULL,
    motivo_error  VARCHAR(300) NULL,
    CONSTRAINT uq_fila UNIQUE (carga_id, numero_fila)
);

-- ---------- 6. Calificación tributaria (Bolsa: corredor_id NULL) ----------
CREATE TABLE calificacion (
    id                         BIGSERIAL PRIMARY KEY,
    evento_id                  BIGINT NOT NULL REFERENCES evento_capital(id),
    corredor_id                INT    NULL REFERENCES corredor(id),
    carga_id                   BIGINT NULL REFERENCES carga_masiva(id),
    origen                     VARCHAR(7) NOT NULL CHECK (origen IN ('BOLSA','MANUAL','ARCHIVO')),
    fecha_pago                 DATE NOT NULL,
    descripcion                VARCHAR(200) NULL,
    numero_dividendo           BIGINT NOT NULL DEFAULT 0,
    tipo_sociedad              CHAR(1) NULL CHECK (tipo_sociedad IN ('A','C')),
    valor_historico            NUMERIC(18,8) NULL,                 -- S-11
    factor_actualizacion       NUMERIC(12,8) NOT NULL DEFAULT 0,   -- S-11
    isfut                      BOOLEAN NOT NULL DEFAULT FALSE,
    monto_08  NUMERIC(18,2) NULL CHECK (monto_08 >= 0),
    monto_09  NUMERIC(18,2) NULL CHECK (monto_09 >= 0),
    monto_10  NUMERIC(18,2) NULL CHECK (monto_10 >= 0),
    monto_11  NUMERIC(18,2) NULL CHECK (monto_11 >= 0),
    monto_12  NUMERIC(18,2) NULL CHECK (monto_12 >= 0),
    monto_13  NUMERIC(18,2) NULL CHECK (monto_13 >= 0),
    monto_14  NUMERIC(18,2) NULL CHECK (monto_14 >= 0),
    monto_15  NUMERIC(18,2) NULL CHECK (monto_15 >= 0),
    monto_16  NUMERIC(18,2) NULL CHECK (monto_16 >= 0),
    monto_17  NUMERIC(18,2) NULL CHECK (monto_17 >= 0),
    monto_18  NUMERIC(18,2) NULL CHECK (monto_18 >= 0),
    monto_19  NUMERIC(18,2) NULL CHECK (monto_19 >= 0),
    monto_20  NUMERIC(18,2) NULL CHECK (monto_20 >= 0),
    monto_21  NUMERIC(18,2) NULL CHECK (monto_21 >= 0),
    monto_22  NUMERIC(18,2) NULL CHECK (monto_22 >= 0),
    monto_23  NUMERIC(18,2) NULL CHECK (monto_23 >= 0),
    monto_24  NUMERIC(18,2) NULL CHECK (monto_24 >= 0),
    monto_25  NUMERIC(18,2) NULL CHECK (monto_25 >= 0),
    monto_26  NUMERIC(18,2) NULL CHECK (monto_26 >= 0),
    monto_27  NUMERIC(18,2) NULL CHECK (monto_27 >= 0),
    monto_28  NUMERIC(18,2) NULL CHECK (monto_28 >= 0),
    monto_29  NUMERIC(18,2) NULL CHECK (monto_29 >= 0),
    monto_30  NUMERIC(18,2) NULL CHECK (monto_30 >= 0),
    monto_31  NUMERIC(18,2) NULL CHECK (monto_31 >= 0),
    monto_32  NUMERIC(18,2) NULL CHECK (monto_32 >= 0),
    monto_33  NUMERIC(18,2) NULL CHECK (monto_33 >= 0),
    monto_34  NUMERIC(18,2) NULL CHECK (monto_34 >= 0),
    monto_35  NUMERIC(18,2) NULL CHECK (monto_35 >= 0),
    monto_36  NUMERIC(18,2) NULL CHECK (monto_36 >= 0),
    monto_37  NUMERIC(18,2) NULL CHECK (monto_37 >= 0),
    factor_08 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_08 BETWEEN 0 AND 1),
    factor_09 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_09 BETWEEN 0 AND 1),
    factor_10 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_10 BETWEEN 0 AND 1),
    factor_11 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_11 BETWEEN 0 AND 1),
    factor_12 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_12 BETWEEN 0 AND 1),
    factor_13 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_13 BETWEEN 0 AND 1),
    factor_14 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_14 BETWEEN 0 AND 1),
    factor_15 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_15 BETWEEN 0 AND 1),
    factor_16 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_16 BETWEEN 0 AND 1),
    factor_17 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_17 BETWEEN 0 AND 1),
    factor_18 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_18 BETWEEN 0 AND 1),
    factor_19 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_19 BETWEEN 0 AND 1),
    factor_20 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_20 BETWEEN 0 AND 1),
    factor_21 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_21 BETWEEN 0 AND 1),
    factor_22 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_22 BETWEEN 0 AND 1),
    factor_23 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_23 BETWEEN 0 AND 1),
    factor_24 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_24 BETWEEN 0 AND 1),
    factor_25 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_25 BETWEEN 0 AND 1),
    factor_26 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_26 BETWEEN 0 AND 1),
    factor_27 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_27 BETWEEN 0 AND 1),
    factor_28 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_28 BETWEEN 0 AND 1),
    factor_29 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_29 BETWEEN 0 AND 1),
    factor_30 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_30 BETWEEN 0 AND 1),
    factor_31 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_31 BETWEEN 0 AND 1),
    factor_32 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_32 BETWEEN 0 AND 1),
    factor_33 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_33 BETWEEN 0 AND 1),
    factor_34 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_34 BETWEEN 0 AND 1),
    factor_35 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_35 BETWEEN 0 AND 1),
    factor_36 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_36 BETWEEN 0 AND 1),
    factor_37 NUMERIC(9,8) NOT NULL DEFAULT 0 CHECK (factor_37 BETWEEN 0 AND 1),
    fecha_creacion             TIMESTAMPTZ NOT NULL DEFAULT now(),
    fecha_ultima_modificacion  TIMESTAMPTZ NULL,
    CONSTRAINT ck_suma_factores_8_19 CHECK (factor_08 + factor_09 + factor_10 + factor_11 + factor_12 + factor_13 + factor_14 + factor_15 + factor_16 + factor_17 + factor_18 + factor_19 <= 1),            -- RN-05, S-03
    CONSTRAINT ck_origen_corredor CHECK ((origen = 'BOLSA') = (corredor_id IS NULL)), -- RN-03
    CONSTRAINT ck_carga_archivo CHECK (carga_id IS NULL OR origen = 'ARCHIVO')
);
CREATE UNIQUE INDEX ux_calificacion_bolsa    ON calificacion (evento_id) WHERE corredor_id IS NULL;
CREATE UNIQUE INDEX ux_calificacion_corredor ON calificacion (evento_id, corredor_id) WHERE corredor_id IS NOT NULL;
CREATE INDEX ix_calificacion_corredor ON calificacion (corredor_id);

-- ---------- 7. Registro de log (solo inserción; sin FK a calificación, D-09) ----------
CREATE TABLE registro_log (
    id               BIGSERIAL PRIMARY KEY,
    usuario_id       INT NOT NULL REFERENCES usuario(id),
    corredor_id      INT NULL REFERENCES corredor(id),   -- NULL = acción de un usuario de nuam (D-11)
    carga_id         BIGINT NULL REFERENCES carga_masiva(id),
    fecha_hora       TIMESTAMPTZ NOT NULL DEFAULT now(),
    accion           VARCHAR(15) NOT NULL
                     CHECK (accion IN ('INGRESO','MODIFICACION','ACTUALIZACION','ELIMINACION','ACCESO_DENEGADO')),
    forma            VARCHAR(7)  NOT NULL CHECK (forma IN ('MANUAL','ARCHIVO','SISTEMA')),
    calificacion_id  BIGINT NULL,
    llave_registro   VARCHAR(120) NOT NULL,
    valor_anterior   JSONB NULL,
    valor_nuevo      JSONB NULL
);
CREATE INDEX ix_log_corredor_fecha ON registro_log (corredor_id, fecha_hora);

-- ---------- 8. Consulta integrada: calificación vigente (RN-01) ----------
CREATE VIEW calificacion_vigente WITH (security_invoker = true) AS
SELECT DISTINCT ON (c.evento_id) c.*
FROM calificacion c
ORDER BY c.evento_id, (c.corredor_id IS NULL);   -- primero la del corredor, si existe

-- ---------- 9. Seguridad: rol de la aplicación y RLS (RNF-02, RNF-03, RNF-04) ----------
-- La aplicación fija app.corredor_id en cada solicitud. En la sesión del Administrador de nuam no se fija:
-- NULLIF(current_setting(..., true), '') devuelve NULL (variable ausente o vacía) y las políticas no le muestran ninguna calificación (mínimo privilegio, D-11).
CREATE ROLE app_mantenedor LOGIN PASSWORD 'cambiar-en-key-vault' NOBYPASSRLS;
CREATE ROLE app_bolsa_sim  LOGIN PASSWORD 'cambiar-en-key-vault' NOBYPASSRLS;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO app_mantenedor, app_bolsa_sim;
GRANT SELECT ON corredor, instrumento, evento_capital, calificacion_vigente TO app_mantenedor;
GRANT SELECT, INSERT, UPDATE ON usuario, carga_masiva TO app_mantenedor;
GRANT SELECT, INSERT, UPDATE, DELETE ON carga_fila, calificacion TO app_mantenedor;
GRANT INSERT ON instrumento, evento_capital TO app_mantenedor;
GRANT SELECT, INSERT ON registro_log TO app_mantenedor;          -- sin UPDATE ni DELETE: solo inserción
GRANT SELECT, INSERT, UPDATE ON instrumento, evento_capital, calificacion TO app_bolsa_sim;

ALTER TABLE calificacion ENABLE ROW LEVEL SECURITY;
ALTER TABLE calificacion FORCE  ROW LEVEL SECURITY;
CREATE POLICY cal_ver ON calificacion FOR SELECT TO app_mantenedor
    USING (corredor_id IS NULL OR corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int);
CREATE POLICY cal_ins ON calificacion FOR INSERT TO app_mantenedor
    WITH CHECK (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int);
CREATE POLICY cal_upd ON calificacion FOR UPDATE TO app_mantenedor
    USING (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int)
    WITH CHECK (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int);
CREATE POLICY cal_del ON calificacion FOR DELETE TO app_mantenedor
    USING (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int);
CREATE POLICY cal_bolsa ON calificacion FOR ALL TO app_bolsa_sim
    USING (corredor_id IS NULL) WITH CHECK (corredor_id IS NULL);

ALTER TABLE registro_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE registro_log FORCE  ROW LEVEL SECURITY;
CREATE POLICY log_corredor ON registro_log FOR ALL TO app_mantenedor
    USING (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int)
    WITH CHECK (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int);
-- Sesión de un usuario de nuam (sin app.corredor_id): solo puede agregar entradas sin corredor (p. ej. ACCESO_DENEGADO)
CREATE POLICY log_nuam ON registro_log FOR INSERT TO app_mantenedor
    WITH CHECK (corredor_id IS NULL AND NULLIF(current_setting('app.corredor_id', true), '') IS NULL);

ALTER TABLE carga_masiva ENABLE ROW LEVEL SECURITY;
ALTER TABLE carga_masiva FORCE  ROW LEVEL SECURITY;
CREATE POLICY carga_corredor ON carga_masiva FOR ALL TO app_mantenedor
    USING (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int)
    WITH CHECK (corredor_id = NULLIF(current_setting('app.corredor_id', true), '')::int);
