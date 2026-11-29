"""Configuración del mantenedor de calificaciones tributarias nuam.

Todos los valores sensibles o propios de cada equipo se leen desde el archivo .env
(ver .env.example). Nunca se escriben credenciales en este archivo.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env(nombre, defecto=None):
    return os.environ.get(nombre, defecto)


def env_bool(nombre, defecto=False):
    valor = os.environ.get(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in ("1", "true", "si", "sí", "yes")


SECRET_KEY = env("DJANGO_SECRET_KEY", "solo-para-desarrollo-cambiar")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

INSTALLED_APPS = [
    # "core" va primero: su comando migrate reemplaza al de Django para usar el usuario dueño.
    "core",
    "calificaciones",
    "carga_masiva",
    "auditoria",
    "integracion_bolsa",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "core.seguridad.CabecerasSeguridadMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "core.middleware.CorredorRLSMiddleware",
    "core.middleware.LoginObligatorioMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "core.errores.IncidenteMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.sesion",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# Base de datos
#  - "default": la aplicación, con el rol app_mantenedor (sujeto a RLS).
#  - "bolsa": el simulador de la Bolsa, con el rol app_bolsa_sim.
#  - DB_ADMIN_*: usuario dueño; solo lo usan migrate, recrear_base y la carga de datos de prueba.
# ---------------------------------------------------------------------------
_DB_COMUN = {
    "ENGINE": "django.db.backends.postgresql",
    "NAME": env("DB_NAME", "nuam"),
    "HOST": env("DB_HOST", "127.0.0.1"),
    "PORT": env("DB_PORT", "5432"),
    "CONN_MAX_AGE": 0,
}

DATABASES = {
    "default": {
        **_DB_COMUN,
        "USER": env("DB_APP_USER", "app_mantenedor"),
        "PASSWORD": env("DB_APP_PASSWORD", ""),
        "TEST": {"NAME": "test_" + env("DB_NAME", "nuam"), "SERIALIZE": False},
    },
    "bolsa": {
        **_DB_COMUN,
        "USER": env("DB_BOLSA_USER", "app_bolsa_sim"),
        "PASSWORD": env("DB_BOLSA_PASSWORD", ""),
        "TEST": {"MIRROR": "default"},
    },
}

DB_ADMIN = {
    "USER": env("DB_ADMIN_USER", "nuam_admin"),
    "PASSWORD": env("DB_ADMIN_PASSWORD", ""),
}
DB_ROLES = {
    "app_mantenedor": env("DB_APP_PASSWORD", ""),
    "app_bolsa_sim": env("DB_BOLSA_PASSWORD", ""),
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
TEST_RUNNER = "core.test_runner.NuamTestRunner"

# ---------------------------------------------------------------------------
# Autenticación y sesión
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "core.Usuario"
AUTHENTICATION_BACKENDS = ["core.backends.BackendNuam"]
LOGIN_URL = "core:login"
LOGIN_REDIRECT_URL = "calificaciones:mantenedor"
MAX_INTENTOS_FALLIDOS = 5

SESSION_COOKIE_AGE = 900  # 15 minutos de inactividad
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "core.errores.error_csrf"
CSRF_COOKIE_HTTPONLY = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# Con HTTPS (servidor en la nube detrás de un certificado), DJANGO_HTTPS=True activa cookies solo
# por HTTPS, redirección de HTTP a HTTPS y HSTS. En local, con http://, queda en False.
HTTPS = env_bool("DJANGO_HTTPS", False)
SESSION_COOKIE_SECURE = HTTPS
CSRF_COOKIE_SECURE = HTTPS
SECURE_SSL_REDIRECT = HTTPS
SECURE_HSTS_SECONDS = 31536000 if HTTPS else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = HTTPS
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if HTTPS else None

# Reglas para las contraseñas nuevas (cambio de contraseña)
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
     "OPTIONS": {"user_attributes": ("nombre_usuario",)}},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "core.validadores.LetrasYNumerosValidator"},
]
AVISO_SESION_SEGUNDOS = 120  # el aviso de cierre por inactividad aparece cuando faltan 2 minutos

if "test" in sys.argv:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# ---------------------------------------------------------------------------
# Idioma, zona horaria y formato
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Archivos estáticos y archivos subidos (CSV de carga masiva)
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
# docs/datos se publica en /static/datos/ para descargar el archivo de ejemplo de la carga masiva.
STATICFILES_DIRS = [BASE_DIR / "static", ("datos", BASE_DIR / "docs" / "datos")]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
MEDIA_ROOT = Path(env("DJANGO_MEDIA_ROOT", BASE_DIR / "media"))
MEDIA_URL = "media/"

CARGA_MAX_BYTES = 10 * 1024 * 1024
CARGA_MAX_FILAS = 5000
DATA_UPLOAD_MAX_MEMORY_SIZE = CARGA_MAX_BYTES + 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = CARGA_MAX_BYTES + 1024 * 1024

SEED_PASSWORD = env("SEED_PASSWORD", "")

# ---------------------------------------------------------------------------
# Logs técnicos (aparte del log de auditoría registro_log)
# ---------------------------------------------------------------------------
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "detalle": {"format": "{asctime} {levelname} {name} {message}", "style": "{"},
    },
    "handlers": {
        "archivo": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOGS_DIR / "app.log",
            "maxBytes": 5 * 1024 * 1024,
            "backupCount": 5,
            "encoding": "utf-8",
            "formatter": "detalle",
        },
        "consola": {"class": "logging.StreamHandler", "formatter": "detalle"},
    },
    "loggers": {
        "django": {"handlers": ["archivo", "consola"], "level": "WARNING"},
        "django.request": {"handlers": ["archivo"], "level": "ERROR", "propagate": False},
        "nuam": {"handlers": ["archivo", "consola"], "level": "INFO"},
    },
}
