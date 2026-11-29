# nuam · Mantenedor de calificaciones tributarias

Proyecto Integrado TIHV43 · Inacap La Serena · Unidad 3.

Aplicación web para que cada corredor ingrese, calcule, modifique, elimine y cargue de forma masiva
las calificaciones tributarias (factores de las columnas 8 a 37 de la DJ 1948), sin alterar las
publicadas por la Bolsa, con log de auditoría y aislamiento entre corredores (aplicación + RLS de
PostgreSQL).

Equipo: Tamara Berrios (Product Owner), Diego Monsalve (Scrum Master y plataforma),
Christian Barrera (Back End) y Esteban Torres (Front End y QA).

---

## 1. Requisitos

**Opción recomendada (solo Docker):** no necesita instalar Python ni PostgreSQL. Todo corre en
contenedores, así que funciona igual en Windows, macOS y Linux.

| Herramienta | Versión | Comprobar |
|---|---|---|
| Docker Desktop | Reciente, con Docker Compose v2 | `docker --version` y `docker compose version` |
| Git | Reciente | `git --version` |

**Opción alternativa (Python en el equipo):** además de lo anterior, Python 3.12 (también funciona
con 3.13): `python --version` (macOS/Linux: `python3 --version`).

## 2. Instalación con Docker (recomendada)

**1. Clonar el repositorio**

```bash
git clone https://github.com/estebantr93-lab/appnuam.git
cd appnuam
```

**2. Crear el archivo `.env`**

- Windows: `copy .env.example .env`
- macOS / Linux: `cp .env.example .env`

Los valores de `.env.example` sirven tal cual para probar.

**3. Levantar todo**

```bash
docker compose up --build
```

La primera vez tarda unos minutos (descarga las imágenes e instala las dependencias). Levanta
PostgreSQL 16 y la aplicación, crea las tablas y carga los datos de prueba. Cuando aparezca
`Listening at: http://0.0.0.0:8000`, abra **http://127.0.0.1:8000** e ingrese con un usuario de la
sección 5 (por ejemplo `alumno@inacap.cl` / `cambiar_clave_prueba`).

### Comandos con Docker

Se ejecutan en otra terminal, en la carpeta del repositorio, con la aplicación levantada.

| Para | Comando |
|---|---|
| Levantar en segundo plano | `docker compose up --build -d` |
| Ver los logs de la aplicación | `docker compose logs -f app` |
| Ejecutar las pruebas automáticas | `docker compose run --rm app python manage.py test` |
| Volver a los datos de prueba iniciales | `docker compose run --rm -e DJANGO_DEBUG=True app python manage.py recrear_base --sin-confirmar` |
| Generar actividad para ver el log | `docker compose run --rm app python manage.py generar_actividad_demo` |
| Publicar de nuevo la Bolsa simulada | `docker compose run --rm app python manage.py publicar_bolsa` |
| Detener | `docker compose down` |
| Detener y borrar todos los datos | `docker compose down -v` |

Si el puerto 8000 o el 5432 ya están ocupados, cambie `APP_PORT` o `DB_PORT` en `.env` y vuelva a
levantar.

### Modo desarrollo con Docker

Para programar: el código se monta en el contenedor y la aplicación se recarga sola al guardar.

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

En este modo `DEBUG=True`, así que `recrear_base` se ejecuta directo:
`docker compose exec app python manage.py recrear_base --sin-confirmar`.

## 2b. Instalación con Python (alternativa)

Use esta opción si prefiere ejecutar Django en su equipo. La base sigue en Docker.

**1. Clonar el repositorio y crear el `.env`** (pasos 1 y 2 de la sección anterior).

**2. Crear y activar el entorno virtual**

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**3. Instalar las dependencias**

```bash
pip install -r requirements.txt
```

**4. Levantar PostgreSQL 16**

```bash
docker compose up -d db
```

Espere unos segundos a que la base quede lista (`docker compose ps` debe mostrar `healthy`).

**5. Crear las tablas**

```bash
python manage.py migrate
```

Ejecuta `db/nuam_esquema_bd.sql` (tablas, vista `calificacion_vigente`, roles y políticas RLS) con
el usuario dueño de la base.

**6. Cargar los datos de prueba**

```bash
python manage.py cargar_datos_prueba
```

Crea los corredores, los usuarios de prueba, los instrumentos y publica las calificaciones de la
Bolsa simulada. Se puede ejecutar más de una vez sin duplicar nada.

**7. Levantar la aplicación**

```bash
python manage.py runserver
```

Abra http://127.0.0.1:8000 e ingrese con un usuario de la sección 5.

### Sin Docker

Con PostgreSQL 16 instalado, cree el usuario dueño y la base, y ajuste `DB_HOST`, `DB_PORT`,
`DB_ADMIN_USER` y `DB_ADMIN_PASSWORD` en `.env`:

```sql
CREATE ROLE nuam_admin LOGIN SUPERUSER PASSWORD 'cambiar_admin_local';
CREATE DATABASE nuam OWNER nuam_admin;
```

Luego siga desde el paso 5.

### Probar desde el celular

El computador y el celular deben estar en la misma red Wi-Fi.

1. Busque la IP del computador: en Windows, `ipconfig` («Dirección IPv4»); en macOS,
   `ipconfig getifaddr en0`. Por ejemplo, `192.168.1.50`.
2. Agréguela en `.env` (con su IP):
   ```
   DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,192.168.1.50
   DJANGO_CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000,http://192.168.1.50:8000
   ```
3. Con Docker, `docker compose up --build` ya la deja disponible en la red (si ya estaba levantada,
   reinicie con `docker compose up -d`). Con Python, use `python manage.py runserver 0.0.0.0:8000`.
4. En el celular abra `http://192.168.1.50:8000`.

Si no carga, permita el acceso a Docker (o Python) en el firewall de Windows para redes privadas.

### Recorrido de prueba

Con la contraseña de `SEED_PASSWORD` (`cambiar_clave_prueba`). Los archivos CSV están en `docs/datos/`.

| # | Qué hacer | Usuario | Resultado esperado |
|---|---|---|---|
| 1 | Iniciar sesión | `alumno@inacap.cl` | Entra al mantenedor y ve 7 calificaciones de la Bolsa |
| 2 | Equivocar la contraseña 5 veces y luego poner la correcta | `consultor_a` | No entra: la cuenta queda bloqueada |
| 3 | Reactivar la cuenta en «Usuarios» | `admin_nuam` | `consultor_a` vuelve a entrar |
| 4 | «+ Nueva calificación»: EMPRESA-HDU, secuencia 10452, montos col. 8 = 192.770.580, col. 9 = 64.161.878, col. 11 = 111.812.860, col. 25 = 71.298.705, col. 30 = 15.837.333 | `alumno@inacap.cl` | Factores 0,52277431 · 0,17400052 · 0 · 0,30322517 · 0,19335488 · 0,04294924; graba |
| 5 | Repetir el mismo ingreso | `alumno@inacap.cl` | «Ya existe una calificación para este evento» |
| 6 | «Ingresar factores directamente» con col. 8 = 0,6 y col. 9 = 0,5 | `alumno@inacap.cl` | No graba: la suma es 1,10000000 |
| 7 | Modificar una de origen Bolsa | `alumno@inacap.cl` | Crea una copia «Manual»; la de la Bolsa no cambia |
| 8 | Eliminar una propia | `alumno@inacap.cl` | Pide confirmación, deja de verse y queda en el log |
| 9 | Carga masiva de `carga_masiva_prueba_nuam.csv` | `alumno@inacap.cl` | 3 válidas y 5 con error; Grabar deshabilitado |
| 10 | Carga masiva de `carga_valida_montos_nuam.csv`, dos veces | `alumno@inacap.cl` | 3 calificaciones de origen Archivo, sin duplicados |
| 11 | Buscar | `op_b` | No ve nada de lo que ingresó el Corredor A |
| 12 | Revisar «Log» | `supervisor_a` | Cada cambio con el valor anterior y el nuevo |

El resultado esperado de cada fila de los CSV está en `docs/datos/resultados_esperados.md`.
Para volver a empezar con datos limpios: `python manage.py recrear_base`.

## 3. Variables de entorno (`.env`)

| Variable | Para qué |
|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta de Django. En producción, una larga y aleatoria. |
| `DJANGO_DEBUG` | `True` en local; `False` fuera de local. |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos, separados por coma. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes confiables para formularios (con `http://` o `https://`). |
| `DB_NAME`, `DB_HOST`, `DB_PORT` | Base PostgreSQL. Si el puerto 5432 está ocupado, use otro (p. ej. 5433). |
| `DB_ADMIN_USER`, `DB_ADMIN_PASSWORD` | Usuario dueño: solo para `migrate`, `recrear_base` y los datos de prueba. |
| `DB_APP_USER`, `DB_APP_PASSWORD` | Rol `app_mantenedor`, con el que trabaja la aplicación (sujeto a RLS). |
| `DB_BOLSA_USER`, `DB_BOLSA_PASSWORD` | Rol `app_bolsa_sim`, del simulador de la Bolsa. |
| `SEED_PASSWORD` | Contraseña de todos los usuarios de prueba. |
| `APP_PORT` | (Opcional) Puerto de la aplicación con `docker compose up`; por defecto 8000. |

`.env` nunca se sube al repositorio (está en `.gitignore`). `.env.example` no tiene secretos.

## 4. Base de datos y datos de prueba

| Comando | Qué hace |
|---|---|
| `python manage.py migrate` | Crea las tablas desde `db/nuam_esquema_bd.sql` con el usuario dueño. |
| `python manage.py cargar_datos_prueba` | Corredores, usuarios, instrumentos y calificaciones de la Bolsa. |
| `python manage.py publicar_bolsa` | Vuelve a publicar la Bolsa simulada (`integracion_bolsa/datos/bolsa.csv`); no duplica. |
| `python manage.py recrear_base` | Borra todo, recrea el esquema y carga los datos de prueba. Solo con `DEBUG=True`. |

Los archivos CSV para probar la carga masiva están en `docs/datos/`, con el resultado esperado de cada
fila en `docs/datos/resultados_esperados.md`.

## 5. Usuarios de prueba

Todos usan la contraseña definida en `SEED_PASSWORD` (en `.env.example`: `cambiar_clave_prueba`).

| Usuario | Rol | Corredor | Qué puede hacer |
|---|---|---|---|
| `alumno@inacap.cl` | Operador | Corredor A | Buscar, ingresar, modificar, eliminar y carga masiva |
| `consultor_a` | Consultor | Corredor A | Solo buscar |
| `supervisor_a` | Supervisor | Corredor A | Buscar y consultar el log |
| `op_b` | Operador | Corredor B | Como el operador, pero solo ve lo del corredor B |
| `admin_nuam` | Administrador nuam | — | Gestionar usuarios y reactivar cuentas bloqueadas |

La cuenta se bloquea al quinto intento fallido; solo `admin_nuam` la reactiva.

Cada usuario puede cambiar su contraseña desde el menú de la cuenta (su nombre, arriba a la derecha) →
**Cambiar contraseña**: mínimo 10 caracteres, con letras y números, distinta de la actual y del usuario,
y que no sea común. El cambio queda en el log (sin la contraseña). Ojo: al reiniciar el contenedor
(`docker compose restart app`) o ejecutar `cargar_datos_prueba`, los **usuarios de prueba** vuelven a la
contraseña de `SEED_PASSWORD`; así se recuperan cuentas de prueba bloqueadas u olvidadas.

La sesión se cierra tras 15 minutos sin actividad. Dos minutos antes aparece un aviso bajo la barra con
«Seguir conectado» y «No volver a mostrar» (se vuelve a activar en el botón «Aa» del pie).

## 6. Pruebas

```bash
python manage.py test
```

Las pruebas crean una base temporal (`test_nuam`) con el usuario dueño, cargan los datos de prueba y
se ejecutan con el rol `app_mantenedor`, así que el RLS se prueba igual que en producción.

Pruebas del esquema (P1 a P15), sobre una base vacía:

```bash
psql -h 127.0.0.1 -U nuam_admin -d postgres -c "CREATE DATABASE nuam_esquema"
psql -h 127.0.0.1 -U nuam_admin -d nuam_esquema -f db/nuam_esquema_bd.sql
psql -h 127.0.0.1 -U nuam_admin -d nuam_esquema -f db/nuam_pruebas_bd.sql
```

Si ya ejecutó `migrate`, el esquema avisa `role "app_mantenedor" already exists`: es esperable (los
roles son del servidor, no de la base) y no afecta las pruebas. Con Docker, sin `psql` instalado:

```bash
docker compose exec -T db psql -U nuam_admin -d postgres -c "CREATE DATABASE nuam_esquema"
docker compose exec -T db psql -U nuam_admin -d nuam_esquema < db/nuam_esquema_bd.sql
docker compose exec -T db psql -U nuam_admin -d nuam_esquema < db/nuam_pruebas_bd.sql
```

Cada push y pull request ejecuta en GitHub Actions (`.github/workflows/pruebas.yml`) el `migrate`,
las pruebas del esquema y `python manage.py test` sobre PostgreSQL 16.

## Documentación

| Documento | Contenido |
|---|---|
| `docs/implementacion.md` | Arquitectura, patrones, interfaces, base de datos, seguridad y despliegue |
| `docs/tablas_bd.md` | Tablas, restricciones, índices y RLS |
| `docs/plan_pruebas.md` | Plan y protocolo de pruebas, métricas y trazabilidad con las historias |
| `docs/matriz_pruebas.md` | Cada caso con su resultado esperado y obtenido |
| `docs/analisis_resultados.md` | Diferencias encontradas, causas, correcciones y recomendaciones |
| `CONTRIBUTING.md` | Roles, ramas, commits y revisión de pull requests |

## Estructura

```
config/              settings y urls
core/                usuarios, login con bloqueo, roles, middleware RLS, gestión de usuarios
calificaciones/      mantenedor, ingreso en 3 pasos, modificar, eliminar, calculo.py
carga_masiva/        subir, validar, vista previa y grabar archivos CSV
auditoria/           log de auditoría: registrar() y consulta
integracion_bolsa/   IFuenteBolsa, SimuladorBolsa y comando publicar_bolsa
db/                  nuam_esquema_bd.sql (fuente de verdad) y nuam_pruebas_bd.sql (P1 a P15)
docs/                tablas, HDU, prototipo, CSV de prueba y matriz de pruebas
tests_integracion/   pruebas de integración de punta a punta
```

## Logs

### Ver el log con datos

El log de auditoría se llena con las operaciones reales del corredor. Hay dos formas de verlo con datos:

1. **A mano (como en la demostración):** entre como `alumno@inacap.cl` e ingrese, modifique y elimine una
   calificación, o haga una carga masiva. Luego entre como `supervisor_a` y abra **Log**.
2. **Automática:** ejecute `python manage.py generar_actividad_demo` (con Docker:
   `docker compose run --rm app python manage.py generar_actividad_demo`). Hace esas mismas operaciones
   con los servicios de la aplicación (un ingreso del ejemplo del HDU, su modificación, una eliminación,
   la copia de una calificación de la Bolsa, una carga masiva y un acceso denegado). Entre como
   `supervisor_a` y abra **Log**: cada fila tiene el botón «Ver cambios» (o «Ver datos» en ingresos y eliminaciones).

El supervisor solo ve el log de su corredor. Las acciones del administrador (reactivar o desactivar
cuentas) quedan registradas sin corredor y no aparecen en esa pantalla.

### Tipos de log

- **Log de auditoría** (tabla `registro_log`): cada ingreso, modificación, eliminación, carga y acceso
  denegado, con el valor anterior y el nuevo. Lo consulta el Supervisor en la pantalla «Log».
- **Logs técnicos** (`logs/app.log`, con rotación): errores del servidor. Ante un error 500 el usuario
  solo ve una página genérica con un código de incidente; la traza queda en el archivo con ese código.
  Nunca se guardan contraseñas ni datos de sesión.

## Solución de problemas

| Síntoma | Solución |
|---|---|
| No puedo entrar: «Usuario o contraseña incorrectos» | Use exactamente `alumno@inacap.cl` y la contraseña de `SEED_PASSWORD` en su `.env` (en `.env.example`: `cambiar_clave_prueba`). Si se equivocó 5 veces, la cuenta quedó bloqueada: reinicie con `docker compose restart app` (con Python: `python manage.py cargar_datos_prueba`), que desbloquea los usuarios de prueba y les vuelve a poner esa contraseña. |
| `Cannot connect to the Docker daemon` o `error during connect` | Abra Docker Desktop y espere a que diga «Engine running»; luego repita el comando. |
| Windows: Docker Desktop pide WSL 2 | Acepte instalarlo (o ejecute `wsl --install` en PowerShell como administrador) y reinicie. |
| El contenedor `app` se detiene con `set: Illegal option -` o un `\r` en el error | El script quedó con fin de línea de Windows (clon anterior a `.gitattributes`). Vuelva a clonar el repositorio y ejecute `docker compose up --build`. |
| Cambié `.env` y no se nota | Reinicie: `docker compose up -d` (con cambios de contraseñas de la base: `docker compose down -v` y volver a levantar). |
| `port is already allocated` al levantar Docker | Ya hay un PostgreSQL en el puerto 5432. Cambie `DB_PORT` en `.env` (p. ej. `5433`) y vuelva a ejecutar `docker compose up -d db`. |
| PowerShell: «la ejecución de scripts está deshabilitada en este sistema» | Ejecute `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelva a activar `.venv`. |
| `password authentication failed for user "nuam_admin"` | La base de Docker se creó con otra contraseña. Corrija `.env` o borre el volumen: `docker compose down -v` y vuelva a levantarla. |
| `password authentication failed for user "app_mantenedor"` | Ejecute `python manage.py migrate`: sincroniza las contraseñas de los roles con `.env`. |
| La grilla sale vacía | Ejecute `python manage.py cargar_datos_prueba`. |
| Tildes rotas en un CSV | Guárdelo en Excel como **CSV UTF-8** y use `;` como separador. |
