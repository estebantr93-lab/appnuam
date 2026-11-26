"""Crea las tablas ejecutando db/nuam_esquema_bd.sql, la fuente de verdad del modelo de datos.

- Los roles app_mantenedor y app_bolsa_sim se crean de forma idempotente (bloque DO que revisa
  pg_roles) y sus contraseñas se toman de .env, para que el runner de pruebas pueda crear su base.
- Se agregan los permisos que app_mantenedor necesita sobre las tablas propias de Django.
"""
import re

from django.conf import settings
from django.db import migrations
from psycopg import sql as psql

ARCHIVO_ESQUEMA = settings.BASE_DIR / "db" / "nuam_esquema_bd.sql"
ROLES = ("app_mantenedor", "app_bolsa_sim")


def _roles_idempotentes(conexion_psycopg):
    sentencias = []
    for rol in ROLES:
        sentencias.append(
            "DO $$ BEGIN "
            f"IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{rol}') THEN "
            f"CREATE ROLE {rol} LOGIN NOBYPASSRLS; "
            "END IF; END $$;"
        )
        clave = settings.DB_ROLES[rol]
        sentencias.append(
            psql.SQL("ALTER ROLE {} LOGIN NOBYPASSRLS PASSWORD {};")
            .format(psql.Identifier(rol), psql.Literal(clave))
            .as_string(conexion_psycopg)
        )
    return "\n".join(sentencias)


def aplicar_esquema(apps, schema_editor):
    conexion = schema_editor.connection
    esquema = ARCHIVO_ESQUEMA.read_text(encoding="utf-8")
    # Los CREATE ROLE del archivo se reemplazan por la versión idempotente.
    esquema = re.sub(r"^CREATE ROLE [^;]*;\s*$", "", esquema, flags=re.MULTILINE)
    with conexion.cursor() as cursor:
        cursor.execute(_roles_idempotentes(conexion.connection))
        cursor.execute("GRANT USAGE ON SCHEMA public TO app_mantenedor, app_bolsa_sim;")
        cursor.execute(esquema)
        cursor.execute(
            """
            GRANT SELECT, INSERT, UPDATE, DELETE ON django_session TO app_mantenedor;
            GRANT SELECT ON django_content_type, django_migrations,
                            auth_permission, auth_group, auth_group_permissions TO app_mantenedor;
            GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO app_mantenedor, app_bolsa_sim;
            """
        )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
        ("calificaciones", "0001_initial"),
        ("carga_masiva", "0001_initial"),
        ("auditoria", "0001_initial"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("sessions", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(aplicar_esquema, migrations.RunPython.noop),
    ]
