"""Borra y vuelve a crear el esquema desde db/nuam_esquema_bd.sql y carga los datos de prueba.

Solo funciona con DEBUG=True: nunca debe ejecutarse sobre una base real.
"""
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from core.db import conexion_admin


class Command(BaseCommand):
    help = "Recrea la base desde cero (solo con DEBUG=True) y carga los datos de prueba."

    def add_arguments(self, parser):
        parser.add_argument("--sin-confirmar", action="store_true",
                            help="No pide confirmación (para scripts).")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("recrear_base solo funciona con DJANGO_DEBUG=True.")
        nombre = settings.DATABASES["default"]["NAME"]
        if not options["sin_confirmar"]:
            respuesta = input(f"Se borrarán TODOS los datos de la base «{nombre}». Escriba SI para continuar: ")
            if respuesta.strip().upper() != "SI":
                raise CommandError("Cancelado.")

        with conexion_admin() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            self.stdout.write("Esquema borrado.")

        call_command("migrate", verbosity=0)
        self.stdout.write("Esquema creado desde db/nuam_esquema_bd.sql.")
        call_command("cargar_datos_prueba", verbosity=options["verbosity"])
