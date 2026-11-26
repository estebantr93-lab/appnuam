"""`python manage.py migrate` con el usuario dueño de la base (DB_ADMIN_* en .env).

La aplicación se conecta con app_mantenedor, que no puede crear tablas; por eso este comando
reemplaza al migrate de Django para cambiar las credenciales mientras corre. Al terminar, deja las
contraseñas de los roles app_mantenedor y app_bolsa_sim iguales a las de .env.
"""
from django.core.management.commands.migrate import Command as MigrateDjango

from core.db import conexion_admin, sql_roles_desde_env


class Command(MigrateDjango):
    def handle(self, *args, **options):
        with conexion_admin(options["database"]) as conexion:
            resultado = super().handle(*args, **options)
            conexion.ensure_connection()
            with conexion.cursor() as cursor:
                cursor.execute(sql_roles_desde_env(conexion.connection))
        return resultado
