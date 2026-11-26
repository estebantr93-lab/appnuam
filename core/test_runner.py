"""Runner de pruebas: crea la base de pruebas con el usuario dueño y ejecuta las pruebas con
app_mantenedor, para que el RLS y los permisos del esquema se prueben igual que en producción.

Los datos de prueba (corredores, usuarios, instrumentos y la Bolsa) se cargan una vez, al crear
la base; cada prueba trabaja dentro de su propia transacción y se revierte al terminar.
"""
from django.core.management import call_command
from django.db import connections
from django.test.runner import DiscoverRunner

from .db import conexion_admin


class NuamTestRunner(DiscoverRunner):
    def setup_databases(self, **kwargs):
        with conexion_admin():
            configuracion = super().setup_databases(**kwargs)
            call_command("cargar_datos_prueba", verbosity=0)
        connections.close_all()
        return configuracion

    def teardown_databases(self, old_config, **kwargs):
        connections.close_all()
        with conexion_admin():
            super().teardown_databases(old_config, **kwargs)
