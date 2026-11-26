-- Pruebas del esquema con los datos del HDU (se ejecutan como superusuario y luego con los roles)
\set ON_ERROR_STOP 0
INSERT INTO corredor (nombre) VALUES ('Corredor A'), ('Corredor B');
INSERT INTO usuario (corredor_id, nombre_usuario, contrasena_hash, rol) VALUES
 (1,'op_a','hash','OPERADOR'), (2,'op_b','hash','OPERADOR');
INSERT INTO instrumento (codigo, mercado, inscrito_bolsa) VALUES ('COPEC','ACCIONES',TRUE);
INSERT INTO evento_capital (instrumento_id, ejercicio, secuencia_evento) VALUES (1, 2025, 10450);

\echo '--- P1: Bolsa publica (rol app_bolsa_sim) con factores del ejemplo del HDU'
SET ROLE app_bolsa_sim;
INSERT INTO calificacion (evento_id, origen, fecha_pago, factor_08, factor_09, factor_11, factor_25, factor_29)
VALUES (1,'BOLSA','2025-05-12',0.52277431,0.17400052,0.30322517,0.19335488,0.04294924);
RESET ROLE;

\echo '--- P2: corredor A ve la de la Bolsa'
SET ROLE app_mantenedor; SET app.corredor_id = '1';
SELECT origen, factor_08, factor_08+factor_09+factor_10+factor_11 AS suma_8_11 FROM calificacion_vigente;

\echo '--- P3: corredor A intenta modificar la de la Bolsa (esperado: 0 filas afectadas)'
UPDATE calificacion SET factor_08 = 0.5 WHERE origen = 'BOLSA';

\echo '--- P4: corredor A crea su copia local (RN-03) y la vista la prefiere (RN-01)'
INSERT INTO calificacion (evento_id, corredor_id, origen, fecha_pago, monto_08, monto_09, monto_11, factor_08, factor_09, factor_11)
VALUES (1,1,'MANUAL','2025-05-12',192770580,64161878,111812860,0.52277431,0.17400052,0.30322517);
SELECT origen, corredor_id, factor_08 FROM calificacion_vigente;

\echo '--- P5: suma de factores 8-19 > 1 (esperado: ERROR ck_suma_factores_8_19)'
UPDATE calificacion SET factor_12 = 0.10000000 WHERE corredor_id = 1;

\echo '--- P6: factor > 1 (esperado: ERROR check factor_20)'
UPDATE calificacion SET factor_20 = 1.5 WHERE corredor_id = 1;

\echo '--- P7: corredor A intenta insertar a nombre del corredor B (esperado: ERROR RLS)'
INSERT INTO calificacion (evento_id, corredor_id, origen, fecha_pago) VALUES (1,2,'MANUAL','2025-05-12');

\echo '--- P8: carga masiva: upsert por llave (actualiza la de A, no duplica)'
INSERT INTO carga_masiva (usuario_id, corredor_id, tipo, nombre_archivo, ruta_blob, hash_sha256)
VALUES (1,1,'FACTORES','f.csv','cargas/1/1.csv', repeat('a',64));
INSERT INTO calificacion (evento_id, corredor_id, carga_id, origen, fecha_pago, factor_08, factor_11)
VALUES (1,1,1,'ARCHIVO','2025-05-12',0.6,0.4)
ON CONFLICT (evento_id, corredor_id) WHERE corredor_id IS NOT NULL
DO UPDATE SET factor_08 = EXCLUDED.factor_08, factor_09 = 0, factor_11 = EXCLUDED.factor_11,
              origen = 'ARCHIVO', carga_id = EXCLUDED.carga_id, fecha_ultima_modificacion = now();
SELECT count(*) AS filas_corredor_a, max(factor_08) AS factor_08, max(origen) AS origen FROM calificacion WHERE corredor_id = 1;

\echo '--- P9: log de solo inserción'
INSERT INTO registro_log (usuario_id, corredor_id, accion, forma, calificacion_id, llave_registro, valor_nuevo)
VALUES (1,1,'MODIFICACION','ARCHIVO',2,'ACCIONES|COPEC|2025|10450','{"factor_08":"0.6"}');
UPDATE registro_log SET accion = 'INGRESO';
DELETE FROM registro_log;

\echo '--- P10: corredor B no ve lo de A (esperado: solo la de la Bolsa)'
SET app.corredor_id = '2';
SELECT origen, corredor_id FROM calificacion_vigente;
SELECT count(*) AS log_visible_para_b FROM registro_log;

\echo '--- P11: A elimina su calificación (D-04) y vuelve a ver la de la Bolsa; el log sigue'
SET app.corredor_id = '1';
DELETE FROM calificacion WHERE corredor_id = 1;
SELECT origen FROM calificacion_vigente;
SELECT count(*) AS log_de_a FROM registro_log;
RESET ROLE;

\echo '--- P12: Administrador de nuam: sin corredor (OK); un operador sin corredor se rechaza'
INSERT INTO usuario (corredor_id, nombre_usuario, contrasena_hash, rol) VALUES (NULL,'admin_nuam','hash','ADMINISTRADOR');
INSERT INTO usuario (corredor_id, nombre_usuario, contrasena_hash, rol) VALUES (NULL,'op_sin_corredor','hash','OPERADOR');
INSERT INTO usuario (corredor_id, nombre_usuario, contrasena_hash, rol) VALUES (1,'admin_de_corredor','hash','ADMINISTRADOR');

INSERT INTO calificacion (evento_id, corredor_id, origen, fecha_pago, factor_08) VALUES (1,1,'MANUAL','2025-05-12',1);
\echo '--- P13: sesión del Administrador (sin app.corredor_id): ve solo lo publicado por la Bolsa, nada de los corredores, y no puede crear calificaciones'
SET ROLE app_mantenedor; RESET app.corredor_id;
SELECT count(*) FILTER (WHERE corredor_id IS NULL) AS de_bolsa, count(*) FILTER (WHERE corredor_id IS NOT NULL) AS de_corredores FROM calificacion;
INSERT INTO calificacion (evento_id, corredor_id, origen, fecha_pago) VALUES (1,1,'MANUAL','2025-05-12');
\echo '--- P14: el Administrador gestiona usuarios de cualquier corredor y su acceso denegado queda en el log'
UPDATE usuario SET activo = FALSE WHERE nombre_usuario = 'op_b';
INSERT INTO registro_log (usuario_id, corredor_id, accion, forma, llave_registro) VALUES (3, NULL, 'ACCESO_DENEGADO', 'MANUAL', 'calificacion id=2');
RESET ROLE;
SELECT nombre_usuario, activo FROM usuario WHERE nombre_usuario = 'op_b';
SELECT accion, corredor_id FROM registro_log WHERE corredor_id IS NULL;
