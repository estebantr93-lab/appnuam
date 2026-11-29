# Documentación de la implementación

Criterios 3.1.1 a 3.1.4. Cómo está construida la solución, por qué, y cómo se instala y opera.
La instalación paso a paso está en el README; la base de datos, en `docs/tablas_bd.md`.

## 1. Arquitectura

```
Navegador (computador o celular)
   │ HTTPS en la nube / HTTP en local
   ▼
gunicorn ── Django 5.2 (patrón MTV: Modelo · Plantilla · Vista)
   │   Middleware: seguridad y CSP · sesión · CSRF · autenticación · RLS por corredor · login obligatorio · incidentes
   │   Apps:  core · calificaciones · carga_masiva · auditoria · integracion_bolsa
   ▼
PostgreSQL 16 ── tablas, vista calificacion_vigente, RLS, roles (app_mantenedor, app_bolsa_sim)
Almacenamiento de archivos (media/ en local; Azure Blob Storage en la nube) ── CSV originales
logs/app.log ── logs técnicos con rotación
```

| App | Responsabilidad | Integrante |
|---|---|---|
| `core` | Usuario y corredor, login con bloqueo, roles, middleware RLS, gestión de usuarios, errores | Diego Monsalve |
| `calificaciones` | Cálculo (`calculo.py`), mantenedor, ingreso en 3 pasos, modificar, eliminar | Christian Barrera |
| `carga_masiva` | Subir, validar, vista previa y grabar archivos CSV | Christian Barrera |
| `auditoria` | `registrar()` y consulta del log | Tamara Berrios |
| `integracion_bolsa` | `IFuenteBolsa`, `SimuladorBolsa`, comando `publicar_bolsa` | Diego Monsalve |
| `templates/`, `static/` | Interfaz según el prototipo EVA 2 | Esteban Torres |

## 2. Patrones de diseño aplicados

| Patrón | Dónde | Para qué |
|---|---|---|
| MTV (MVC de Django) | Toda la app | Separar datos, presentación y control |
| Capa de servicios | `calificaciones/servicios.py`, `carga_masiva/servicios.py`, `auditoria/servicios.py` | La lógica de negocio y las transacciones no viven en las vistas; se reutilizan y se prueban solas |
| Función única de cálculo | `calificaciones/calculo.py` | Ingreso, modificación, carga y Bolsa calculan exactamente igual |
| Interfaz + implementación (Strategy) | `IFuenteBolsa` / `SimuladorBolsa` | Cambiar el simulador por la integración real sin tocar el resto |
| Decorador | `@rol_requerido` | Autorización declarativa por vista |
| Middleware | RLS, login obligatorio, CSP, incidentes | Políticas transversales aplicadas a todas las solicitudes |
| Asistente (wizard) con estado en sesión | Ingreso y modificación en 3 pasos | Volver atrás sin perder datos; la modificación reutiliza el mismo flujo |
| Unidad de trabajo (transacción atómica) | Grabar, modificar, eliminar, carga masiva | La operación y su entrada en el log se confirman juntas o no se confirma nada |

## 3. Interfaces (3.1.1)

Cada proceso del negocio tiene su pantalla, basada en el prototipo aprobado en la EVA 2:

| Proceso del negocio | HU | Pantalla | Roles |
|---|---|---|---|
| Ingresar al sistema de forma segura | HU-01, HU-14 | Login | Todos |
| Consultar calificaciones vigentes (propias + Bolsa) | HU-02 | Mantenedor con filtros y grilla 8 a 37 | Consultor, Operador, Supervisor |
| Ingresar una calificación calculando factores | HU-03 | Ingreso en 3 pasos | Operador |
| Corregir una calificación sin alterar la Bolsa | HU-05 | Modificar (mismos 3 pasos, llave fija) | Operador |
| Eliminar una calificación propia | HU-09 | Modal de confirmación | Operador |
| Cargar muchas calificaciones desde un archivo | HU-06 | Carga masiva + vista previa | Operador |
| Auditar los cambios | HU-04 | Log con antes y después | Supervisor |
| Administrar cuentas | HU-13 | Usuarios | Administrador nuam |

Lineamientos estéticos y funcionales aplicados en todas las pantallas:
- Colores corporativos naranjo, negro y blanco (#FF6B00, #111111, #FFFFFF) sobre la estructura del
  prototipo de la EVA 2; encabezado y menú comunes según el rol. Contraste WCAG AA verificado: el
  naranjo de relleno va con texto negro (6,6:1), el naranjo como texto usa #B13A00 sobre blanco (6,0:1).
- Barra superior con un solo menú de cuenta (inicial y nombre del usuario): muestra rol y corredor,
  accesos directos según el rol, «Cambiar contraseña» y «Cerrar sesión».
- Aviso de cierre por inactividad como notificación bajo la barra, solo cuando faltan 2 minutos, con
  cuenta regresiva, «Seguir conectado» y «No volver a mostrar».
- Gestión de usuarios agrupada por corredor (sin repetir el corredor en cada fila).
- Grilla: selector de columnas («Con valor», «8 a 19», «Todas»), columnas ordenables, sugerencias de
  instrumento, «Exportar CSV», «Ver detalle» y ayuda de primeros pasos.
- Ingreso: factores calculados mientras se escribe (misma regla que el servidor, con enteros exactos),
  pegar una fila de Excel, fechas DD-MM-AAAA y enlace a la calificación existente si hay duplicado.
- Carga masiva: «Solo errores», 100 filas por página, «Descargar errores (CSV)» e indicador de procesando.
- Log: tabla «campo · antes · después» con solo lo que cambió.
- Botón de modo oscuro en el pie de todas las pantallas (sigue la preferencia del sistema si la persona no
  ha elegido). Paleta oscura con contraste AA: texto #F2F2F0 sobre #1E1E1E (14,9:1) y naranjo #FF8A3D (7,1:1).
- Opciones de accesibilidad en el pie de todas las pantallas, incluido el login (botón «Aa»): texto más grande o más pequeño,
  alto contraste, subrayar enlaces y restablecer (se recuerdan en el navegador), más el enlace
  «Saltar al contenido» y respeto a la preferencia de reducir animaciones.
- Vocabulario del HDU («Grabar», «Calcular», «Buscar») y nombres de columna de la hoja «3.2 Homologacion columnas».
- Números con coma decimal y 8 decimales, alineados a la derecha (filtros `decimal_cl` y `miles_cl`).
- Grilla con ejercicio, instrumento y secuencia fijos y desplazamiento horizontal solo dentro de la tabla.
- Diseño adaptable (Bootstrap 5): funciona en ancho de celular; revisado a 390 px.
- Accesibilidad: cada campo con su `<label>`, errores junto al campo, `aria-live` en la suma y los
  mensajes, contraste de texto oscuro sobre fondo claro y foco visible.

## 4. Base de datos (3.1.2)

### Relacional y no relacional

- **Relacional (PostgreSQL 16):** 8 tablas con claves foráneas, restricciones CHECK, índices únicos
  parciales y una vista. Es el núcleo transaccional.
- **No relacional dentro del mismo motor:** columnas `JSONB` para datos de estructura variable:
  `registro_log.valor_anterior` y `valor_nuevo` (fotografía del registro antes y después) y
  `carga_fila.datos` (la fila original del archivo y su cálculo). Se consultan sin esquema fijo.
- **Archivos:** el CSV original de cada carga se guarda con el almacenamiento de archivos de Django
  (local en `media/`, Azure Blob Storage en la nube, con la misma interfaz) junto con su hash SHA-256.

### Normalización

| Forma normal | Cómo se cumple |
|---|---|
| 1FN | Valores atómicos. Las 30 columnas de montos y de factores no son un grupo repetitivo: cada una tiene un significado tributario distinto y fijo (columnas 8 a 37 del Certificado 70 / DJ 1948) |
| 2FN | Toda tabla tiene clave primaria simple (`id`); las llaves de negocio son índices únicos |
| 3FN | El instrumento (código, mercado) está en su tabla; el evento (instrumento, ejercicio, secuencia) también, y lo comparten la calificación de la Bolsa y las de cada corredor, así que no se repite; el corredor y el usuario están separados |

Redundancia controlada y justificada: se guardan los montos **y** los factores porque los factores
pueden ingresarse directamente (sin montos) y la Bolsa publica factores. La regla «suma 8 a 19 ≤ 1»
se protege en la base (`ck_suma_factores_8_19`), no solo en la aplicación.

### Optimización

| Elemento | Uso |
|---|---|
| `ux_calificacion_bolsa`, `ux_calificacion_corredor` (únicos parciales) | Una calificación de la Bolsa por evento y una por evento y corredor; también aceleran la búsqueda por evento |
| `ix_calificacion_corredor` | Filtro por corredor del RLS y de la grilla |
| `uq_evento` | Búsqueda del evento por instrumento, ejercicio y secuencia |
| `ix_log_corredor_fecha` | Consulta del log por corredor ordenada por fecha |
| Vista `calificacion_vigente` (`DISTINCT ON`) | La grilla obtiene la calificación vigente en una sola consulta |
| `select_related` y paginación de 50 | La grilla no hace una consulta por fila |
| Búsquedas en lote en la carga masiva | 5.000 filas: de 52 s a ≈ 15 s (ver `docs/analisis_resultados.md`, D-06) |

### En la nube

El diseño está preparado para Azure Database for PostgreSQL (PostgreSQL 16): no usa extensiones
especiales, los roles se crean de forma idempotente, las credenciales salen de variables de entorno
(en la nube, Azure Key Vault) y el almacenamiento de archivos cambia a Azure Blob Storage sin tocar el
código de negocio. El despliegue en la nube queda como siguiente paso (recomendación R-04); la guía
permite simularlo en local con Docker.

## 5. Seguridad (3.1.3)

| Amenaza (OWASP Top 10) | Medida implementada | Dónde | Prueba |
|---|---|---|---|
| A01 Control de acceso roto | Roles por vista (`@rol_requerido`), corredor siempre desde la sesión, filtro en el servidor **y** RLS en PostgreSQL; 403 + ACCESO_DENEGADO en el log | `core/permisos.py`, `core/middleware.py`, esquema | PS-01, C12-2, P7, P10, P13 |
| A02 Fallas criptográficas | Contraseñas con hash de Django (PBKDF2); HTTPS, HSTS y cookies seguras con `DJANGO_HTTPS=True` | `config/settings.py` | `check --deploy` |
| A03 Inyección | ORM y SQL parametrizado (nunca SQL concatenado); celdas CSV que empiezan con `= + - @` se neutralizan; plantillas con escape automático | `auditoria/servicios.py`, `carga_masiva/validacion.py` | PS-02 |
| A04 Diseño inseguro | Validación siempre en el servidor (la pantalla solo ayuda); la llave no se puede cambiar al modificar; carga todo o nada | `calificaciones/`, `carga_masiva/` | C11-2 con POST directo, `test_la_llave_no_cambia` |
| A05 Configuración insegura | `DEBUG=False` fuera de local, CSP sin `unsafe-inline`, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy`, `Permissions-Policy` | `core/seguridad.py`, settings | PS-04 |
| A07 Fallas de autenticación | Cambio de contraseña con reglas (10 caracteres, letras y números, no común, distinta del usuario y de la actual), bloqueo al quinto intento (solo el administrador reactiva), mensaje genérico, mismo costo de hash si el usuario no existe, sesión de 15 minutos, cookie HttpOnly y SameSite | `core/views.py` | PS-03, PS-05 |
| A08 Integridad de datos | Bootstrap con versión fija e integridad SRI; hash SHA-256 de cada archivo cargado; CSRF en todo formulario | plantillas, `carga_masiva/servicios.py` | PS-04 |
| A09 Registro y monitoreo | Log de auditoría de solo inserción (sin UPDATE ni DELETE para la app) y logs técnicos con código de incidente | `auditoria/`, `core/errores.py` | P9, LT-01 |
| Mínimo privilegio en la base | La app usa `app_mantenedor`; la Bolsa usa `app_bolsa_sim`; solo `migrate` usa el usuario dueño | `core/db.py` | P1 a P14 |
| Archivos maliciosos | Se valida el contenido (UTF-8, encabezado, 10 MB, 5.000 filas), no solo la extensión | `carga_masiva/validacion.py` | `test_xlsx_renombrado_se_rechaza`, BO-06, BO-07 |

## 6. Entorno de trabajo y despliegue (3.1.4)

| Entorno | Cómo se levanta | Para qué |
|---|---|---|
| Desarrollo | `docker compose up -d db` + `python manage.py runserver` | Programar y probar en local |
| Contenedores | `docker compose up --build` (PostgreSQL 16 + app con gunicorn, `DEBUG=False`, WhiteNoise) | Simular producción |
| Integración continua | GitHub Actions: PostgreSQL 16, `migrate`, pruebas del esquema y `python manage.py test` | Validar cada push y pull request |
| Nube (siguiente paso) | Azure App Service (contenedor) + Azure Database for PostgreSQL + Blob Storage + Key Vault | Operación real |

Configuración: todo sale de variables de entorno (`.env`, ver `.env.example`), sin credenciales en el
repositorio. Monitoreo: `logs/app.log` con rotación (5 archivos de 5 MB) y código de incidente por
error; en la nube se enviaría a Azure Monitor.

Comandos de operación:

| Comando | Uso |
|---|---|
| `python manage.py migrate` | Crea o actualiza las tablas y sincroniza las contraseñas de los roles |
| `python manage.py cargar_datos_prueba` | Datos ficticios para probar |
| `python manage.py publicar_bolsa` | Publica la Bolsa simulada |
| `python manage.py recrear_base` | Vuelve a empezar (solo con `DEBUG=True`) |
| `python manage.py check --deploy` | Revisión de seguridad antes de publicar |
