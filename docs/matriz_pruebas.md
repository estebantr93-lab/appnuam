# Matriz de pruebas

Resultados obtenidos el 26-11-2026 con `python manage.py test` (87 pruebas en verde) y con
`db/nuam_pruebas_bd.sql` sobre una base recién creada desde `db/nuam_esquema_bd.sql`.
Cada prueba automática está en `tests_integracion/test_flujos.py` con el ID en su nombre.

Usuarios y datos: los de `python manage.py cargar_datos_prueba` (ver README).

## Casos de la clase 11 · Ingreso en 3 pasos (HU-03)

| ID | Caso | Datos | Resultado esperado | Resultado obtenido | Fecha | Responsable |
|---|---|---|---|---|---|---|
| C11-1 | Ingreso del ejemplo del HDU | alumno@inacap.cl; EMPRESA-HDU 2025 sec. 10452; montos 8, 9, 10, 11, 25 y 30 del HDU | Graba con 0,52277431 · 0,17400052 · 0 · 0,30322517 · 0,19335488 · 0,04294924 y deja INGRESO en el log | Pasa: graba con los 6 factores esperados | 26-11-2026 | Christian Barrera |
| C11-2 | Suma de factores mayor que 1 | Factores directos 0,6 y 0,5 | No graba y muestra la suma 1,10000000 | Pasa: no graba; mensaje con 1,10000000 | 26-11-2026 | Christian Barrera |
| C11-3 | Secuencia no válida | Secuencia 9.999 | No graba: «La secuencia debe ser mayor a 10.000.» | Pasa | 26-11-2026 | Christian Barrera |
| C11-4 | Duplicado | Mismo evento dos veces | «Ya existe una calificación para este evento»; queda 1 | Pasa (también si el duplicado ocurre entre el paso 2 y Grabar) | 26-11-2026 | Christian Barrera |
| C11-5 | Aislamiento entre corredores | Ingreso de A; búsqueda de op_b | op_b no ve la calificación de A | Pasa | 26-11-2026 | Diego Monsalve |

## Casos de la clase 12 · Modificar, eliminar, carga masiva y log

| ID | Caso | Datos | Resultado esperado | Resultado obtenido | Fecha | Responsable |
|---|---|---|---|---|---|---|
| C12-1 | Modificar una propia (HU-05) | Cambiar el monto de la columna 9 | Recalcula, graba la fecha de modificación y deja MODIFICACION con antes y después | Pasa | 26-11-2026 | Christian Barrera |
| C12-2 | Abrir por URL una ajena | op_b abre `/calificaciones/<id de A>/modificar/` | 403, nada cambia, ACCESO_DENEGADO en el log | Pasa | 26-11-2026 | Diego Monsalve |
| C12-3 | Eliminar (HU-09) | GET y luego POST a `/eliminar/` | GET no hace nada (405); POST elimina y deja ELIMINACION con el valor anterior | Pasa | 26-11-2026 | Christian Barrera |
| C12-4 | Carga con errores (HU-06) | `carga_masiva_prueba_nuam.csv` | Vista previa fila por fila (5 errores); no graba nada | Pasa: coincide con `resultados_esperados.md` | 26-11-2026 | Christian Barrera |
| C12-5 | Carga válida dos veces | `carga_valida_montos_nuam.csv` ×2 | 3 calificaciones de origen Archivo; la 2.ª carga actualiza 3, sin duplicar | Pasa | 26-11-2026 | Christian Barrera |
| C12-6 | Consulta del log (HU-04) | supervisor_a, acción INGRESO | Ve las entradas de su corredor con antes y después | Pasa | 26-11-2026 | Tamara Berrios |

## Seguridad, funcionales y logs técnicos

| ID | Caso | Datos | Resultado esperado | Resultado obtenido | Fecha | Responsable |
|---|---|---|---|---|---|---|
| PS-01 | Acceso a datos ajenos | op_b: modificar y eliminar una de A por URL | 403 en ambos, 2 entradas ACCESO_DENEGADO de op_b, la de A intacta | Pasa | 26-11-2026 | Diego Monsalve |
| PS-02 | Fórmulas e inyección en el CSV | Descripciones `=1+1` y `@SUM(A1)`; instrumento `X' OR '1'='1' --` | Las fórmulas quedan como texto (`'=1+1`); la inyección es solo un instrumento inexistente; sin errores internos | Pasa | 26-11-2026 | Esteban Torres |
| PS-03 | Bloqueo al quinto intento (HU-14) | supervisor_a, 5 claves erróneas y luego la correcta | No entra; mensaje de cuenta bloqueada; intentos_fallidos = 5 | Pasa | 26-11-2026 | Diego Monsalve |
| PF-04 | Modificar una de la Bolsa | RETAIL-SUR, factores 0,65 y 0,35 | Crea copia MANUAL del corredor A; la de la Bolsa sigue en 0,70; el corredor B sigue viendo la de la Bolsa | Pasa | 26-11-2026 | Christian Barrera |
| PF-05 | Eliminar la propia vuelve a la Bolsa | Copia de EMPRESA-HDU y luego eliminarla | La grilla vuelve a mostrar la de la Bolsa (0,52277431) | Pasa | 26-11-2026 | Christian Barrera |
| LT-01 | Error 500 | Vista que falla a propósito, DEBUG=False | Página genérica con código de incidente, sin el detalle; traza con el mismo código en `logs/app.log` | Pasa | 26-11-2026 | Esteban Torres |

> PF-04 y PF-05 se definieron a partir de las reglas 7 y 8 de negocio. Si la guía de la clase
> describe otros casos con esos ID, hay que ajustar esta tabla y las pruebas.

## Pruebas del esquema (`db/nuam_pruebas_bd.sql`)

Se ejecutan como superusuario sobre una base recién creada con `db/nuam_esquema_bd.sql`.

| ID | Caso | Resultado esperado | Resultado obtenido | Fecha | Responsable |
|---|---|---|---|---|---|
| P1 | La Bolsa publica el ejemplo del HDU (app_bolsa_sim) | INSERT 1 | INSERT 0 1 | 26-11-2026 | Diego Monsalve |
| P2 | El corredor A ve la de la Bolsa | 1 fila BOLSA, suma 8 a 11 = 1 | BOLSA · 0,52277431 · 1,00000000 | 26-11-2026 | Diego Monsalve |
| P3 | A intenta modificar la de la Bolsa | 0 filas afectadas | UPDATE 0 | 26-11-2026 | Diego Monsalve |
| P4 | A crea su copia y la vista la prefiere | La vigente es MANUAL del corredor 1 | MANUAL · 1 · 0,52277431 | 26-11-2026 | Diego Monsalve |
| P5 | Suma 8 a 19 mayor que 1 | ERROR ck_suma_factores_8_19 | ERROR ck_suma_factores_8_19 | 26-11-2026 | Diego Monsalve |
| P6 | Factor mayor que 1 | ERROR check factor_20 | ERROR calificacion_factor_20_check | 26-11-2026 | Diego Monsalve |
| P7 | A inserta a nombre de B | ERROR RLS | ERROR row-level security policy | 26-11-2026 | Diego Monsalve |
| P8 | Upsert por llave | 1 fila de A, factor 0,6, ARCHIVO | 1 · 0,60000000 · ARCHIVO | 26-11-2026 | Diego Monsalve |
| P9 | Log de solo inserción | INSERT sí; UPDATE y DELETE denegados | INSERT 0 1; permission denied ×2 | 26-11-2026 | Tamara Berrios |
| P10 | B no ve lo de A | Solo la de la Bolsa; log visible 0 | BOLSA; 0 | 26-11-2026 | Diego Monsalve |
| P11 | A elimina y vuelve a ver la de la Bolsa | BOLSA; el log sigue (1) | BOLSA; 1 | 26-11-2026 | Diego Monsalve |
| P12 | Administrador sin corredor; operador sin corredor rechazado | 1 OK y 2 ERROR ck_usuario_corredor | INSERT 0 1; ERROR ×2 | 26-11-2026 | Diego Monsalve |
| P13 | Sesión del Administrador | Ve 1 de la Bolsa y 0 de corredores; no puede insertar | 1 · 0; ERROR RLS | 26-11-2026 | Diego Monsalve |
| P14 | El Administrador gestiona usuarios y su acceso denegado queda en el log | op_b inactivo; ACCESO_DENEGADO sin corredor | op_b f; ACCESO_DENEGADO · NULL | 26-11-2026 | Tamara Berrios |

> El archivo `db/nuam_pruebas_bd.sql` trae los casos P1 a P14. Si el informe define un P15,
> hay que agregarlo al archivo y a esta tabla.

## Pruebas unitarias por módulo

| Módulo | Archivo | Qué cubre |
|---|---|---|
| Login, roles y RLS | `core/tests/test_login_roles_rls.py` | login, error genérico, bloqueo, contador, sesión obligatoria, 403, RLS |
| Log | `auditoria/tests/test_servicios.py`, `test_consulta_log.py` | registrar(), solo inserción, aislamiento, rollback, consulta, gestión de usuarios |
| Cálculo | `calificaciones/tests/test_calculo.py` | ejemplo del HDU, «Sin montos», 1,10000000, 1,00000001 (fila 7), rangos |
| Ingreso, modificar, eliminar | `calificaciones/tests/test_ingreso.py`, `test_modificar_eliminar.py` | los 3 pasos, llave fija, copia de la Bolsa, eliminación |
| Carga masiva | `carga_masiva/tests/test_carga.py` | cada fila de `resultados_esperados.md`, recarga, rechazos, neutralización |
| Bolsa simulada | `integracion_bolsa/tests/test_bolsa.py` | interfaz, ejemplo del HDU, publicar dos veces sin duplicar |
