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

| Herramienta | Versión | Comprobar |
|---|---|---|
| Python | 3.12 (también funciona con 3.13) | `python --version` (macOS/Linux: `python3 --version`) |
| Docker Desktop | Reciente, con Docker Compose v2 | `docker --version` y `docker compose version` |
| Git | Reciente | `git --version` |

Docker se usa solo para levantar PostgreSQL 16. Si ya tiene PostgreSQL 16 instalado, puede usarlo
(vea «Sin Docker» más abajo).

## 2. Instalación paso a paso

Todos los comandos se ejecutan en la carpeta del repositorio.

**1. Clonar el repositorio**

```bash
git clone https://github.com/estebantr93-lab/appnuam.git
cd appnuam
```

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

**4. Crear el archivo `.env`**

Windows:

```powershell
copy .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

Los valores de `.env.example` sirven tal cual para desarrollo local. Si quiere, cambie las
contraseñas (sección 3).

**5. Levantar PostgreSQL 16**

```bash
docker compose up -d db
```

Espere unos segundos a que la base quede lista (`docker compose ps` debe mostrar `healthy`).

**6. Crear las tablas**

```bash
python manage.py migrate
```

Ejecuta `db/nuam_esquema_bd.sql` (tablas, vista `calificacion_vigente`, roles y políticas RLS) con
el usuario dueño de la base.

**7. Cargar los datos de prueba**

```bash
python manage.py cargar_datos_prueba
```

Crea los corredores, los usuarios de prueba, los instrumentos y publica las calificaciones de la
Bolsa simulada. Se puede ejecutar más de una vez sin duplicar nada.

**8. Levantar la aplicación**

```bash
python manage.py runserver
```

Abra http://127.0.0.1:8000 e ingrese con un usuario de la sección 5.

### Todo con Docker (aplicación y base)

```bash
docker compose up --build
```

Levanta la base y la aplicación (gunicorn, `DEBUG=False`), aplica las migraciones y carga los datos
de prueba al iniciar. Abra http://127.0.0.1:8000. Si el puerto 8000 está ocupado, defina `APP_PORT`
en `.env`. Para detener todo: `docker compose down` (agregue `-v` para borrar también los datos).

### Sin Docker

Con PostgreSQL 16 instalado, cree el usuario dueño y la base, y ajuste `DB_HOST`, `DB_PORT`,
`DB_ADMIN_USER` y `DB_ADMIN_PASSWORD` en `.env`:

```sql
CREATE ROLE nuam_admin LOGIN SUPERUSER PASSWORD 'cambiar_admin_local';
CREATE DATABASE nuam OWNER nuam_admin;
```

Luego siga desde el paso 6.

### Probar desde el celular

El computador y el celular deben estar en la misma red Wi-Fi.

1. Busque la IP del computador: en Windows, `ipconfig` («Dirección IPv4»); en macOS,
   `ipconfig getifaddr en0`. Por ejemplo, `192.168.1.50`.
2. Agréguela en `.env` (con su IP):
   ```
   DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost,192.168.1.50
   DJANGO_CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000,http://192.168.1.50:8000
   ```
3. Levante la aplicación con `python manage.py runserver 0.0.0.0:8000` (con Docker, `docker compose up --build`
   ya la deja disponible en la red).
4. En el celular abra `http://192.168.1.50:8000`.

Si no carga, permita el acceso a Python (o Docker) en el firewall de Windows para redes privadas.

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

- **Log de auditoría** (tabla `registro_log`): cada ingreso, modificación, eliminación, carga y acceso
  denegado, con el valor anterior y el nuevo. Lo consulta el Supervisor en la pantalla «Log».
- **Logs técnicos** (`logs/app.log`, con rotación): errores del servidor. Ante un error 500 el usuario
  solo ve una página genérica con un código de incidente; la traza queda en el archivo con ese código.
  Nunca se guardan contraseñas ni datos de sesión.

## Solución de problemas

| Síntoma | Solución |
|---|---|
| `port is already allocated` al levantar Docker | Ya hay un PostgreSQL en el puerto 5432. Cambie `DB_PORT` en `.env` (p. ej. `5433`) y vuelva a ejecutar `docker compose up -d db`. |
| PowerShell: «la ejecución de scripts está deshabilitada en este sistema» | Ejecute `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelva a activar `.venv`. |
| `password authentication failed for user "nuam_admin"` | La base de Docker se creó con otra contraseña. Corrija `.env` o borre el volumen: `docker compose down -v` y vuelva a levantarla. |
| `password authentication failed for user "app_mantenedor"` | Ejecute `python manage.py migrate`: sincroniza las contraseñas de los roles con `.env`. |
| La grilla sale vacía | Ejecute `python manage.py cargar_datos_prueba`. |
| Tildes rotas en un CSV | Guárdelo en Excel como **CSV UTF-8** y use `;` como separador. |
