"""Carga los datos ficticios de prueba: corredores, usuarios, instrumentos y la Bolsa simulada.

Se puede ejecutar varias veces: no duplica. Corredores, usuarios e instrumentos se crean con el
usuario dueño; las calificaciones de la Bolsa, con el rol app_bolsa_sim (alias "bolsa").
"""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from calificaciones.models import Instrumento
from core.db import conexion_admin
from core.models import Corredor, Usuario
from integracion_bolsa.management.commands.publicar_bolsa import publicar

CORREDORES = ["Corredor A", "Corredor B"]

USUARIOS = [
    ("alumno@inacap.cl", Usuario.OPERADOR, "Corredor A"),
    ("consultor_a", Usuario.CONSULTOR, "Corredor A"),
    ("supervisor_a", Usuario.SUPERVISOR, "Corredor A"),
    ("op_b", Usuario.OPERADOR, "Corredor B"),
    ("admin_nuam", Usuario.ADMINISTRADOR, None),
]

# Inscritos en la Bolsa. MINERA-SUR no existe a propósito (lo usan los CSV de prueba).
INSTRUMENTOS = {
    "ACCIONES": ["EMPRESA-HDU", "MINERA-NORTE", "RETAIL-SUR", "ENERGIA-CENTRO",
                 "BANCO-ANDINO", "VINA-VALLE", "PUERTO-AUSTRAL"],
    "CFI": ["CFI-RENTA-LOCAL", "CFI-INMOB-SUR"],
    "FONDOS_MUTUOS": ["FM-BALANCEADO"],
}


class Command(BaseCommand):
    help = "Carga corredores, usuarios por rol, instrumentos y calificaciones de la Bolsa (datos ficticios)."

    def handle(self, *args, **options):
        clave = settings.SEED_PASSWORD
        if not clave:
            raise CommandError("Defina SEED_PASSWORD en el archivo .env")

        with conexion_admin(), transaction.atomic():
            corredores = {}
            for nombre in CORREDORES:
                corredores[nombre], _ = Corredor.objects.get_or_create(nombre=nombre)

            for nombre_usuario, rol, corredor in USUARIOS:
                usuario = Usuario.objects.filter(nombre_usuario=nombre_usuario).first() or Usuario(
                    nombre_usuario=nombre_usuario)
                usuario.rol = rol
                usuario.corredor = corredores.get(corredor)
                usuario.is_active = True
                usuario.intentos_fallidos = 0
                usuario.bloqueado_hasta = None
                usuario.set_password(clave)
                usuario.save()

            for mercado, codigos in INSTRUMENTOS.items():
                for codigo in codigos:
                    Instrumento.objects.get_or_create(
                        codigo=codigo, mercado=mercado, corredor=None, defaults={"inscrito_bolsa": True}
                    )

        insertadas, actualizadas = publicar()
        if options["verbosity"]:
            self.stdout.write(self.style.SUCCESS(
                f"Datos de prueba listos: {len(CORREDORES)} corredores, {len(USUARIOS)} usuarios, "
                f"Bolsa con {insertadas} nuevas y {actualizadas} actualizadas."
            ))
