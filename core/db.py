"""Conexión con el usuario dueño de la base.

La aplicación siempre trabaja con app_mantenedor (sujeto a RLS). Solo migrate, recrear_base,
la carga de datos de prueba y el runner de pruebas necesitan al usuario dueño (DB_ADMIN_* en .env).
"""
from contextlib import contextmanager

from django.conf import settings
from django.db import connections


@contextmanager
def conexion_admin(alias="default"):
    conexion = connections[alias]
    datos = conexion.settings_dict
    anterior = (datos["USER"], datos["PASSWORD"])
    if anterior[0] == settings.DB_ADMIN["USER"]:
        yield conexion
        return
    conexion.close()
    datos["USER"] = settings.DB_ADMIN["USER"]
    datos["PASSWORD"] = settings.DB_ADMIN["PASSWORD"]
    try:
        yield conexion
    finally:
        conexion.close()
        datos["USER"], datos["PASSWORD"] = anterior
