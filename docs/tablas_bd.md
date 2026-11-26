# Tablas de la base de datos

Resumen de `db/nuam_esquema_bd.sql`, que es la fuente de verdad. PostgreSQL 16.

## Diagrama de relaciones

```
corredor 1───* usuario
corredor 1───* instrumento (solo los no inscritos en la Bolsa)
instrumento 1───* evento_capital
evento_capital 1───* calificacion      (una de la Bolsa + una por corredor)
corredor 1───* calificacion            (NULL = publicada por la Bolsa)
carga_masiva 1───* carga_fila          (composición: ON DELETE CASCADE)
carga_masiva 1───* calificacion        (solo origen ARCHIVO)
usuario 1───* registro_log ; corredor 1───* registro_log ; carga_masiva 1───* registro_log
```

## 1. `corredor`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | SERIAL | PK |
| nombre | VARCHAR(100) | NOT NULL, UNIQUE |

## 2. `usuario`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | SERIAL | PK |
| corredor_id | INT | FK corredor; NULL solo para el Administrador de nuam |
| nombre_usuario | VARCHAR(50) | NOT NULL, UNIQUE |
| contrasena_hash | VARCHAR(255) | NOT NULL (hash de Django) |
| rol | VARCHAR(13) | CONSULTOR, OPERADOR, SUPERVISOR o ADMINISTRADOR |
| activo | BOOLEAN | NOT NULL, por defecto TRUE (baja lógica) |
| intentos_fallidos | SMALLINT | 0 a 5; 5 = cuenta bloqueada |
| bloqueado_hasta | TIMESTAMPTZ | NULL |

`ck_usuario_corredor`: rol ADMINISTRADOR ⇔ sin corredor.

## 3. `instrumento`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | SERIAL | PK |
| corredor_id | INT | FK corredor; NULL = inscrito en la Bolsa |
| codigo | VARCHAR(50) | NOT NULL |
| mercado | VARCHAR(13) | ACCIONES, CFI o FONDOS_MUTUOS |
| inscrito_bolsa | BOOLEAN | NOT NULL; TRUE ⇔ corredor_id NULL |

Únicos: (codigo, mercado) entre los inscritos; (codigo, mercado, corredor_id) entre los locales.

## 4. `evento_capital`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | BIGSERIAL | PK |
| instrumento_id | INT | FK instrumento, NOT NULL |
| ejercicio | SMALLINT | 1900 a 9999 |
| secuencia_evento | BIGINT | > 0 (la aplicación exige > 10.000) |

`uq_evento`: (instrumento_id, ejercicio, secuencia_evento). Con el mercado del instrumento forma la llave
MERCADO|CODIGO|EJERCICIO|SECUENCIA.

## 5. `carga_masiva`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | BIGSERIAL | PK |
| usuario_id | INT | FK usuario, NOT NULL |
| corredor_id | INT | FK corredor, NOT NULL |
| tipo | VARCHAR(8) | MONTOS o FACTORES |
| nombre_archivo | VARCHAR(255) | NOT NULL |
| ruta_blob | VARCHAR(400) | NOT NULL, UNIQUE (`cargas/{corredor}/{carga}.csv`) |
| hash_sha256 | CHAR(64) | NOT NULL |
| fecha_hora | TIMESTAMPTZ | por defecto now() |
| estado | VARCHAR(14) | SUBIDA, RECHAZADA, PREVISUALIZADA, CON_ERRORES, LISTA, GRABADA, REVERTIDA o CANCELADA |
| insertadas, actualizadas | INT | por defecto 0 |

## 6. `carga_fila`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | BIGSERIAL | PK |
| carga_id | BIGINT | FK carga_masiva ON DELETE CASCADE |
| numero_fila | INT | > 0 (la primera fila de datos es la 2, como en Excel) |
| datos | JSONB | valores leídos de la fila |
| valida | BOOLEAN | NOT NULL |
| motivo_error | VARCHAR(300) | NULL si es válida |

`uq_fila`: (carga_id, numero_fila).

## 7. `calificacion`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | BIGSERIAL | PK |
| evento_id | BIGINT | FK evento_capital, NOT NULL |
| corredor_id | INT | FK corredor; NULL = Bolsa |
| carga_id | BIGINT | FK carga_masiva; solo con origen ARCHIVO |
| origen | VARCHAR(7) | BOLSA, MANUAL o ARCHIVO; BOLSA ⇔ sin corredor |
| fecha_pago | DATE | NOT NULL |
| descripcion | VARCHAR(200) | NULL |
| numero_dividendo | BIGINT | por defecto 0 |
| tipo_sociedad | CHAR(1) | A o C, NULL |
| valor_historico | NUMERIC(18,8) | NULL |
| factor_actualizacion | NUMERIC(12,8) | por defecto 0 |
| isfut | BOOLEAN | por defecto FALSE |
| monto_08 … monto_37 | NUMERIC(18,2) | NULL, ≥ 0 |
| factor_08 … factor_37 | NUMERIC(9,8) | por defecto 0, entre 0 y 1 |
| fecha_creacion | TIMESTAMPTZ | por defecto now() |
| fecha_ultima_modificacion | TIMESTAMPTZ | NULL |

- `ck_suma_factores_8_19`: factor_08 + … + factor_19 ≤ 1 (sin tolerancia).
- Únicos: una calificación de la Bolsa por evento y una por evento y corredor.

## 8. `registro_log`

| Columna | Tipo | Restricciones |
|---|---|---|
| id | BIGSERIAL | PK |
| usuario_id | INT | FK usuario, NOT NULL |
| corredor_id | INT | FK corredor; NULL = acción del Administrador de nuam |
| carga_id | BIGINT | FK carga_masiva, NULL |
| fecha_hora | TIMESTAMPTZ | por defecto now() |
| accion | VARCHAR(15) | INGRESO, MODIFICACION, ACTUALIZACION, ELIMINACION o ACCESO_DENEGADO |
| forma | VARCHAR(7) | MANUAL, ARCHIVO o SISTEMA |
| calificacion_id | BIGINT | sin FK (la calificación puede haberse eliminado) |
| llave_registro | VARCHAR(120) | MERCADO\|CODIGO\|EJERCICIO\|SECUENCIA |
| valor_anterior, valor_nuevo | JSONB | NULL |

Solo inserción: `app_mantenedor` no tiene UPDATE ni DELETE sobre esta tabla.

## Vista `calificacion_vigente`

Una fila por evento: la del corredor si existe; si no, la de la Bolsa. Se define con
`security_invoker = true`, así que respeta el RLS de quien consulta.

## Seguridad

| Rol | Uso | Permisos principales |
|---|---|---|
| dueño (`DB_ADMIN_USER`) | migraciones y datos de prueba | todo |
| `app_mantenedor` | la aplicación | lectura de catálogos; escritura de calificaciones, cargas y log (sin UPDATE/DELETE en el log) |
| `app_bolsa_sim` | simulador de la Bolsa | instrumento, evento_capital y calificaciones de la Bolsa |

RLS (con `FORCE`) en `calificacion`, `registro_log` y `carga_masiva`, según la variable de sesión
`app.corredor_id` que fija el middleware en cada solicitud: cada corredor ve lo suyo y lo de la Bolsa;
el Administrador de nuam (variable vacía) no ve calificaciones de ningún corredor.
