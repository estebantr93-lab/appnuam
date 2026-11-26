"""`python manage.py migrate` con el usuario dueño de la base (DB_ADMIN_* en .env).

La aplicación se conecta con app_mantenedor, que no puede crear tablas; por eso este comando
reemplaza al migrate de Django solo para cambiar las credenciales mientras corre.
"""
from django.core.management.commands.migrate import Command as MigrateDjango

from core.db import conexion_admin


class Command(MigrateDjango):
    def handle(self, *args, **options):
        with conexion_admin(options["database"]):
            return super().handle(*args, **options)
