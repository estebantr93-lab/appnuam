"""Genera actividad real del Corredor A para mostrar el log de auditoría.

No inserta entradas de log a mano: ejecuta las mismas operaciones que haría el operador en
pantalla (con los mismos servicios), y cada una deja su entrada en el log con el antes y el después.
Se puede ejecutar más de una vez: usa secuencias libres y la carga masiva pasa a actualizar.
"""
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.test import RequestFactory

from auditoria.servicios import registrar
from calificaciones import servicios
from calificaciones.calculo import COLUMNAS, calcular_factores
from calificaciones.models import Calificacion, EventoCapital
from carga_masiva import servicios as carga
from core.middleware import fijar_corredor_rls
from core.models import Usuario

MONTOS_HDU = {8: "192770580", 9: "64161878", 10: "0", 11: "111812860", 25: "71298705", 30: "15837333"}


def _solicitud(usuario):
    request = RequestFactory().post("/")
    request.user = usuario
    return request


def _montos(valores):
    return {n: Decimal(valores.get(n, "0")) for n in COLUMNAS}


def _secuencia_libre(desde):
    usadas = set(EventoCapital.objects.filter(
        instrumento__codigo="EMPRESA-HDU", ejercicio=2025, secuencia_evento__gte=desde,
    ).values_list("secuencia_evento", flat=True))
    secuencia = desde
    while secuencia in usadas:
        secuencia += 1
    return secuencia


def _datos(secuencia, descripcion):
    return {"mercado": "ACCIONES", "instrumento": "EMPRESA-HDU", "ejercicio": 2025, "secuencia": secuencia,
            "fecha_pago": date(2025, 5, 15), "numero_dividendo": 1, "valor_historico": None,
            "descripcion": descripcion, "tipo_sociedad": "A", "isfut": False}


class Command(BaseCommand):
    help = "Genera actividad real del Corredor A (ingreso, modificación, eliminación, carga) para el log."

    def handle(self, *args, **options):
        operador = Usuario.objects.get(nombre_usuario="alumno@inacap.cl")
        consultor = Usuario.objects.get(nombre_usuario="consultor_a")
        corredor = operador.corredor
        request = _solicitud(operador)
        fijar_corredor_rls(str(corredor.pk))
        try:
            # 1. Ingreso manual del ejemplo del HDU (INGRESO).
            montos = _montos(MONTOS_HDU)
            ingresada = servicios.grabar_ingreso(
                request, corredor, _datos(_secuencia_libre(20001), "Ejemplo del HDU (demo)"),
                montos, calcular_factores(montos))
            self.stdout.write(f"Ingreso: EMPRESA-HDU secuencia {ingresada.evento.secuencia_evento}")

            # 2. Modificación del monto de la columna 9 (MODIFICACION con antes y después).
            montos[9] = Decimal("128323756")
            servicios.grabar_modificacion(
                request, corredor, ingresada.pk,
                _datos(ingresada.evento.secuencia_evento, "Ejemplo del HDU (demo, modificado)"),
                montos, calcular_factores(montos))
            self.stdout.write("Modificación: columna 9 recalculada")

            # 3. Ingreso y eliminación (INGRESO + ELIMINACION).
            otra = servicios.grabar_ingreso(
                request, corredor, _datos(_secuencia_libre(20001), "Para eliminar (demo)"),
                _montos({8: "100"}), calcular_factores(_montos({8: "100"})))
            servicios.eliminar(request, corredor, otra.pk)
            self.stdout.write(f"Eliminación: EMPRESA-HDU secuencia {otra.evento.secuencia_evento}")

            # 4. Modificación de una calificación de la Bolsa: crea la copia del corredor.
            bolsa = Calificacion.objects.filter(corredor__isnull=True,
                                                evento__instrumento__codigo="MINERA-NORTE").first()
            if bolsa and not Calificacion.objects.filter(corredor=corredor, evento=bolsa.evento).exists():
                factores = bolsa.factores()
                factores[8], factores[9] = Decimal("0.6"), Decimal("0.4")
                servicios.grabar_modificacion(
                    request, corredor, bolsa.pk,
                    {**_datos(bolsa.evento.secuencia_evento, "Copia del corredor (demo)"),
                     "instrumento": "MINERA-NORTE", "fecha_pago": bolsa.fecha_pago},
                    None, factores)
                self.stdout.write("Copia de la Bolsa: MINERA-NORTE")

            # 5. Carga masiva del archivo válido (INGRESO o ACTUALIZACION por fila, forma ARCHIVO).
            archivo = settings.BASE_DIR / "docs" / "datos" / "carga_valida_montos_nuam.csv"
            subida = SimpleUploadedFile(archivo.name, archivo.read_bytes(), content_type="text/csv")
            cargada, rechazo = carga.subir_y_validar(request, corredor, "MONTOS", subida)
            if rechazo is None and carga.grabar(request, corredor, cargada):
                self.stdout.write(f"Carga masiva: {cargada.insertadas} nuevas, {cargada.actualizadas} actualizadas")

            # 6. Un consultor intenta entrar a una pantalla de operador (ACCESO_DENEGADO).
            registrar(_solicitud(consultor), "ACCESO_DENEGADO", "SISTEMA", "URL|/calificaciones/ingresar/")
            self.stdout.write("Acceso denegado: consultor_a en /calificaciones/ingresar/")
        finally:
            fijar_corredor_rls("")

        self.stdout.write(self.style.SUCCESS(
            "Listo. Entre como supervisor_a y abra «Log» para ver cada operación con el antes y el después."))
