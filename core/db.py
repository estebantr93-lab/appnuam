"""Conexión con el usuario dueño de la base.

La aplicación siempre trabaja con app_mantenedor (sujeto a RLS). Solo migrate, recrear_base,
la carga de datos de prueba y el runner de pruebas necesitan al usuario dueño (DB_ADMIN_* en .env).
"""
from contextlib import contextmanager

from django.conf import settings
from django.db import connections
from psycopg import sql as psql

ROLES_APLICACION = ("app_mantenedor", "app_bolsa_sim")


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


def sql_roles_desde_env(conexion_psycopg):
    """Crea los roles si no existen (idempotente) y les asigna la contraseña definida en .env."""
    sentencias = []
    for rol in ROLES_APLICACION:
        sentencias.append(
            "DO $$ BEGIN "
            f"IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') THEN "
            f"CREATE ROLE {rol} LOGIN NOBYPASSRLS; "
            "END IF; END $$;"
        )
        sentencias.append(
            psql.SQL("ALTER ROLE {} LOGIN NOBYPASSRLS PASSWORD {};")
            .format(psql.Identifier(rol), psql.Literal(settings.DB_ROLES[rol]))
            .as_string(conexion_psycopg)
        )
    return "\n".join(sentencias)
