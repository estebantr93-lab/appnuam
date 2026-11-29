# Matriz de pruebas

Resultados obtenidos con `python manage.py test` (136 pruebas en verde al 29-11-2026) y con
`db/nuam_pruebas_bd.sql` sobre una base recién creada desde `db/nuam_esquema_bd.sql`.
Cada prueba automática está en `tests_integracion/` con el ID en su nombre. El plan y el protocolo
están en `docs/plan_pruebas.md`; el análisis de las diferencias encontradas, en
`docs/analisis_resultados.md`.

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
| PS-04 | Cabeceras de seguridad | Cualquier página con sesión | CSP sin `unsafe-inline`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`; sin scripts ni estilos incrustados; Bootstrap con SRI | Pasa | 27-11-2026 | Esteban Torres |
| PS-05 | Cookie de sesión | Login correcto | Cookie HttpOnly, SameSite=Lax y duración de 900 s | Pasa | 27-11-2026 | Diego Monsalve |
| PS-06 | Login con caracteres no permitidos | `' OR '1'='1`, `<script>`, espacios, 51 caracteres, `ñ`, carácter nulo; contraseñas con inyección | Mensaje genérico, no entra, se muestra escapado; los usuarios inválidos no bloquean cuentas reales | Pasa | 29-11-2026 | Diego Monsalve |
| PS-07 | Ingreso manual con entradas no válidas | Instrumento con `<`, espacio o `ñ`; secuencia, ejercicio, dividendo, fecha y valor histórico mal escritos; descripción con saltos de línea o carácter nulo; montos `1e3`, `NaN`, `Infinity`, negativos | No avanza de paso; error junto al campo; no graba | Pasa | 29-11-2026 | Christian Barrera |
| PS-08 | HTML en la descripción | `<b>negrita</b><img src=x>` | Se graba y se muestra como texto escapado | Pasa | 29-11-2026 | Esteban Torres |
| PS-09 | Carga masiva con caracteres no permitidos | 11 filas: instrumento con `<script>`, inyección o espacio; tabulador en la descripción; `1e3` y HTML en montos; ejercicio, mercado, fecha y secuencia mal escritos | Cada fila con su motivo exacto; una descripción con acentos, símbolos y HTML es válida | Pasa | 29-11-2026 | Christian Barrera |
| PS-10 | Gestión de usuarios con parámetros manipulados | IDs no numéricos o negativos en la URL, GET en vez de POST, ID inexistente | 404, 405 o redirección sin cambios | Pasa | 29-11-2026 | Tamara Berrios |
| PS-11 | Cambio de contraseña | Clave actual errónea; nueva corta, solo números, sin números, común, parecida al usuario o igual a la actual; repetición distinta; cambio válido | Cada regla rechazada con su mensaje bajo «Contraseña nueva»; con el cambio válido la clave antigua deja de servir, la sesión sigue y el log registra el cambio sin la contraseña | Pasa | 29-11-2026 | Diego Monsalve |
| PS-12 | Aviso de cierre de sesión | Reloj adelantado 13:30 en el navegador | Aviso con cuenta regresiva; «Seguir conectado» renueva la sesión (POST, 204); «No volver a mostrar» lo apaga y se reactiva en «Aa» | Pasa | 29-11-2026 | Esteban Torres |
| UX-01 | Selector de columnas y «Ver detalle» | «Con valor», «8 a 19», «Todas»; detalle de una de la Bolsa y de una ajena | Muestra solo las columnas pedidas; el detalle trae las 30 columnas con nombre; una ajena da 403 | Pasa | 29-11-2026 | Esteban Torres |
| UX-02 | Vista previa grande | 153 filas (3 con error) | 100 por página, errores primero, filtro «Solo errores» y descarga de errores en CSV (con fórmulas neutralizadas); otro corredor recibe 403 | Pasa | 29-11-2026 | Christian Barrera |
| UX-03 | Indicador de procesando | Validar y Grabar una carga | Botones deshabilitados, «Procesando…» y aviso «No cierre esta página» | Pasa (verificado en navegador) | 29-11-2026 | Esteban Torres |
| UX-04 | Log legible | Modificación de una calificación | Tabla campo · antes · después solo con lo que cambió; «Ver todos los campos»; sin JSON crudo | Pasa | 29-11-2026 | Tamara Berrios |
| UX-05 | Fechas DD-MM-AAAA | «15052025» escrito; «31-02-2025»; filtros del log | Se completa como 15-05-2025; fecha inválida con mensaje; filtros aceptan DD-MM-AAAA | Pasa | 29-11-2026 | Esteban Torres |
| UX-06 | Cálculo en vivo y pegar desde Excel | Montos del HDU escritos y pegados | Factores en pantalla iguales a los del servidor (0,52277431 · 0,17400052 · 0,30322517; suma 1,00000000) | Pasa (verificado en navegador) | 29-11-2026 | Christian Barrera |
| UX-07 | Duplicado con enlace | Mismo evento dos veces | Aviso con «Ver la existente» y «Modificar la existente» | Pasa | 29-11-2026 | Christian Barrera |
| UX-08 | Búsqueda | Sugerencias de instrumento, orden por columna, exportar | Lista de sugerencias; orden asc./desc. con aria-sort; un orden no permitido se ignora; CSV para Excel solo con lo del corredor y de la Bolsa | Pasa | 29-11-2026 | Esteban Torres |
| UX-09 | Ayuda de primeros pasos | Primera visita y después de «Entendido» | Se muestra la primera vez; luego solo con «¿Cómo leer la grilla?» | Pasa (verificado en navegador) | 29-11-2026 | Esteban Torres |
| LT-01 | Error 500 | Vista que falla a propósito, DEBUG=False | Página genérica con código de incidente, sin el detalle; traza con el mismo código en `logs/app.log` | Pasa | 26-11-2026 | Esteban Torres |

## Pruebas de borde y estrés (`tests_integracion/test_borde_estres.py`)

| ID | Caso | Datos | Resultado esperado | Resultado obtenido | Fecha | Responsable |
|---|---|---|---|---|---|---|
| BO-01 | Límite de la secuencia | 10.000 y 10.001 (pantalla y CSV) | 10.000 se rechaza; 10.001 se acepta | Pasa | 27-11-2026 | Christian Barrera |
| BO-02 | Límite de la suma 8 a 19 | 0,33333333 + 0,33333333 + 0,33333334 = 1 y una variante que da 1,00000001 | 1,00000000 graba; 1,00000001 no | Pasa | 27-11-2026 | Christian Barrera |
| BO-03 | Límite de un factor | 1 y 1,00000001 | 1 graba; 1,00000001 no | Pasa | 27-11-2026 | Christian Barrera |
| BO-04 | Decimales de un monto | 600,25 y 600,255 | 2 decimales sí; 3 no | Pasa | 27-11-2026 | Christian Barrera |
| BO-05 | Largo de la descripción | 200 y 201 caracteres | 200 sí; 201 no | Pasa | 27-11-2026 | Esteban Torres |
| BO-06 | Máximo de filas | 5.000 y 5.001 filas | 5.000 LISTA; 5.001 RECHAZADA | Pasa | 27-11-2026 | Esteban Torres |
| BO-07 | Tamaño del archivo | Archivo de más de 10 MB | RECHAZADA: «supera el máximo de 10 MB» | Pasa | 27-11-2026 | Esteban Torres |
| ES-01 | Estrés: volumen máximo | 5.000 filas válidas; grilla con 5.007 calificaciones | Validar + grabar < 30 s; página de la grilla < 2 s | Pasa: 1,2 s + 13,9 s; 0,14 s (antes de optimizar: 52 s, ver D-06) | 27-11-2026 | Diego Monsalve |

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
