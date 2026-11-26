#!/bin/sh
# Inicio del contenedor de la aplicación: migraciones, datos de prueba (opcional) y gunicorn.
set -e

python manage.py migrate --noinput

if [ "${CARGAR_DATOS_PRUEBA:-1}" = "1" ]; then
    python manage.py cargar_datos_prueba
fi

exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-3}" \
    --access-logfile -
