# Análisis de resultados: obtenidos versus esperados

Criterios 3.1.5.11, 3.1.6.12 y 3.1.6.13. Fuente de los resultados esperados: el ejemplo del HDU, las
reglas de negocio del diseño, `docs/datos/resultados_esperados.md`, el prototipo de la EVA 2 y las
métricas de `docs/plan_pruebas.md`.

## 1. Resumen

| Conjunto | Esperado | Obtenido | Estado |
|---|---|---|---|
| Pruebas automáticas | 136 aprobadas | 136 aprobadas | Cumple |
| Pruebas del esquema P1 a P14 | 14 con el resultado indicado en el SQL | 14 | Cumple |
| Filas de los CSV de prueba | 29 con el resultado de la tabla | 29 | Cumple |
| Ejemplo del HDU | 0,52277431 · 0,17400052 · 0 · 0,30322517 · 0,19335488 · 0,04294924; suma 1,00000000 | Idéntico | Cumple |
| Carga de 5.000 filas | < 30 s | ≈ 15 s | Cumple (después de corregir D-06) |
| Grilla con 5.007 calificaciones | < 2 s | 0,14 s | Cumple |
| `check --deploy` con HTTPS | Sin avisos de seguridad | 1 aviso opcional (HSTS preload) | Cumple con observación (D-09) |

Todas las diferencias se detectaron con una prueba o una revisión concreta, se analizó su causa y,
cuando correspondía, se corrigió el código y se agregó una prueba de regresión para que no vuelva.

## 2. Discrepancias detectadas

| ID | Dónde se detectó | Resultado esperado | Resultado obtenido | Causa | Corrección | Estado |
|---|---|---|---|---|---|---|
| D-01 | Pruebas de ingreso (C11), primera ejecución | El paso 2 acepta montos como «192.770.580» | 10 pruebas con `TypeError: object of type 'Decimal' has no len()` | Los campos de monto y factor heredaban de `CharField`, cuyo validador de largo se aplicaba al número ya convertido | Campo numérico propio que revisa el largo sobre el texto (`calificaciones/forms.py`) | Corregida; cubierta por C11-1 a C11-4 |
| D-02 | Revisión visual del log | Valores con 8 decimales («0.00000000») | El log mostraba «0E-8» | `str()` de un `Decimal` cero con exponente usa notación científica | `format(valor, "f")` en `auditoria/servicios.py` | Corregida; prueba `test_registrar_crea_la_fila_correcta` |
| D-03 | Revisión contra el prototipo, paso 3 | Fecha de pago DD-MM-AAAA (15-05-2025) | 2025-05-15 | El resumen usaba el formato ISO guardado en la sesión | Se formatea al mostrar | Corregida |
| D-04 | Revisión contra el prototipo, paso 1 | Ejercicio sugerido (2025) | Campo vacío | No había valor inicial | Se sugiere el año anterior (la DJ 1948 informa el año anterior) | Corregida |
| D-05 | Prueba del clon siguiendo solo el README | `migrate` deja las contraseñas de los roles iguales a `.env` (como decía el README) | Solo ocurría la primera vez | La migración corre una sola vez | El comando `migrate` sincroniza las contraseñas al terminar | Corregida y verificada |
| D-06 | Prueba de estrés ES-01 | Validar y grabar 5.000 filas en menos de 30 s | 52 s (11,8 validar + 40,6 grabar) | 3 a 5 consultas por fila (instrumento, evento, calificación existente) y la validación se repetía al grabar | Búsquedas en lote y creación de eventos con `bulk_create` | Corregida: 1,2 s + 13,9 s |
| D-07 | Revisión visual de la vista previa | Encabezado «Suma 8 a 19» en una línea | Se partía en dos | Columna angosta | `text-nowrap` | Corregida |
| D-08 | Prueba PS-02, primera versión | La inyección `'; DROP TABLE` queda como texto inofensivo | La fila se rechazó por «41 columnas» | Error del diseño de la prueba: el texto incluía «;», que es el separador del CSV. La aplicación se comportó bien | Se cambió el texto de ataque a uno sin «;» | Corregida (en la prueba) |
| D-09 | `python manage.py check --deploy` | Sin avisos | 4 avisos (HSTS, redirección HTTPS, cookies seguras) | En local se usa `http://`, donde esas opciones impiden entrar | Variable `DJANGO_HTTPS=True` para el servidor con certificado; queda 1 aviso opcional (HSTS preload) que se deja apagado a propósito | Corregida con observación |
| D-10 | Ejecución de `nuam_esquema_bd.sql` en un servidor que ya tiene la app | Sin errores | `role "app_mantenedor" already exists` | Los roles son del servidor, no de cada base | Comportamiento esperado; documentado en el README. La migración crea los roles de forma idempotente | Aceptada |
| D-11 | Revisión del protocolo de la guía | Pruebas del esquema P1 a P15 | El archivo trae P1 a P14 | El SQL entregado no incluye un caso P15 | Pendiente: el equipo debe confirmar si existe P15 en el informe | Abierta |
| D-12 | Instalación con Docker | `docker compose up --build` levanta la app desde un clon nuevo | Verificado el 29-11-2026: base y app arriba, migraciones y datos de prueba automáticos, login correcto, 97 pruebas en verde dentro del contenedor, modo desarrollo con recarga y `recrear_base` | Antes no se había podido probar en el entorno de desarrollo | Se probó con Docker 29; se agregó `.gitattributes` para que `docker/iniciar.sh` no quede con fin de línea CRLF al clonar en Windows (el contenedor no arrancaría) | Cerrada |

| D-13 | Prueba PS-07 (entradas no válidas) | Un monto «1e3» se rechaza | Se aceptaba como 1.000 | `Decimal` acepta notación científica, `NaN` e `Infinity` | Solo se aceptan dígitos con un separador decimal | Corregida; PS-07 |
| D-14 | Prueba PS-09 y revisión del login | Caracteres especiales rechazados por formato | El instrumento solo se rechazaba por «no existe»; la descripción aceptaba caracteres de control; el login aceptaba cualquier usuario | No había reglas de formato para esos textos | Reglas compartidas en `calificaciones/validadores.py` y en el login | Corregida; PS-06 y PS-09 |
| D-15 | Al aplicar D-13 | Los factores en cero viajan entre pasos | «0E-8» guardado en la sesión no se podía volver a leer | `str()` de un `Decimal` cero con exponente (mismo origen que D-02) | `format(valor, "f")` al guardar en la sesión | Corregida; toda la suite |
| D-16 | Uso real (celular) | «Alumno@inacap.cl» entra | Rechazado y, tras 5 intentos, cuenta bloqueada | El usuario distinguía mayúsculas y el teclado del celular pone la primera | El usuario se compara en minúsculas y sin espacios; el campo desactiva las mayúsculas automáticas | Corregida |

| D-17 | Revisión con el equipo | Cada usuario puede cambiar su contraseña | No existía la opción | No estaba en el alcance inicial | Pantalla «Cambiar contraseña» con reglas (10 caracteres, letras y números, no común, distinta del usuario y de la actual) y registro en el log | Corregida; PS-11 |
| D-18 | Prueba del navegador (PS-12) | Tras «No volver a mostrar», la opción de «Aa» aparece desactivada | Seguía marcada como activa | El menú no releía la preferencia guardada por otro script | Se relee al abrir el menú | Corregida |
| D-19 | Prueba PS-11 | Si la nueva es igual a la actual, siempre se avisa | El aviso no salía si otra regla también fallaba | Django quita el campo de los datos limpios al primer error | Se compara con el texto enviado | Corregida |

### Resultado que parece discrepancia y no lo es

La fila 7 de `carga_masiva_prueba_nuam.csv` (montos 4, 1 y 1) da 1,00000001 por el redondeo a 8
decimales y se rechaza. Es lo esperado: la regla 4 del diseño no admite tolerancia ni ajuste
automático del redondeo. El operador corrige el archivo (por ejemplo, subiéndolo como FACTORES con
0,66666666 · 0,16666667 · 0,16666667).

## 3. Análisis

- **Exactitud del cálculo:** no hubo diferencias. Usar `Decimal` desde texto y una sola función de
  cálculo para el ingreso, la modificación, la carga y la Bolsa elimina las diferencias entre módulos.
- **Seguridad:** el RLS y los permisos del esquema se comportaron igual en SQL (P1 a P14) que a través
  de la aplicación (PS-01, C11-5, C12-2). Que las pruebas corran con `app_mantenedor` y no con el
  usuario dueño es lo que da validez a ese resultado.
- **Las diferencias reales fueron de tres tipos:** un defecto de programación (D-01), detalles de
  presentación frente al prototipo (D-02, D-03, D-04, D-07) y rendimiento (D-06). Todas las de código
  tienen ahora una prueba que falla si reaparecen.
- **Documentación:** D-05 muestra el valor de probar la instalación desde cero: el README afirmaba
  algo que el código no hacía.

## 4. Recomendaciones

| # | Recomendación | Origen | Prioridad | Responsable sugerido |
|---|---|---|---|---|
| R-01 | Repetir `docker compose up --build` en un equipo Windows del equipo para confirmar el arranque con Docker Desktop | D-12 | Media | Diego Monsalve |
| R-02 | Confirmar si el informe define P15 y agregarlo a `db/nuam_pruebas_bd.sql` | D-11 | Alta | Diego Monsalve y Tamara Berrios |
| R-03 | Realizar PU-01 con tres usuarios y registrar tiempos y comentarios | Plan de pruebas | Alta | Esteban Torres |
| R-04 | Al pasar a la nube (Azure Database for PostgreSQL + App Service), activar `DJANGO_HTTPS=True` y guardar las claves en Key Vault | D-09 | Media | Diego Monsalve |
| R-05 | Insertar el log de la carga masiva en lote: hoy son 5.000 inserciones individuales (≈ 14 s); en lote bajaría a pocos segundos | D-06 | Media | Tamara Berrios |
| R-06 | Agregar un índice `registro_log (corredor_id, usuario_id)` si el log crece y se filtra mucho por usuario | Análisis de consultas | Baja | Diego Monsalve |
| R-07 | Medir la cobertura de código (`coverage`) y publicarla en el CI | Plan de pruebas | Baja | Esteban Torres |
| R-08 | Revisar cada cambio por pull request a `dev` con aprobación de otro integrante | Trabajo en equipo | Alta | Todo el equipo |
