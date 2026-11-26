"""Utilidades compartidas por las pruebas automáticas."""
from django.conf import settings
from django.db import connection
from django.test import Client

from calificaciones.models import Calificacion, EventoCapital, Instrumento
from core.models import Corredor, Usuario


def usuario(nombre):
    return Usuario.objects.get(nombre_usuario=nombre)


def corredor(nombre):
    return Corredor.objects.get(nombre=nombre)


def fijar_corredor(corredor_obj):
    """Simula lo que hace el middleware: fija app.corredor_id para las políticas RLS."""
    valor = "" if corredor_obj is None else str(corredor_obj.pk)
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.corredor_id', %s, false)", [valor])


def cliente_con_sesion(nombre):
    cliente = Client()
    respuesta = cliente.post("/login/", {"nombre_usuario": nombre, "contrasena": settings.SEED_PASSWORD})
    assert respuesta.status_code == 302, f"No se pudo iniciar sesión como {nombre}"
    return cliente


def crear_calificacion_manual(corredor_obj, codigo="EMPRESA-HDU", mercado="ACCIONES",
                              ejercicio=2025, secuencia=20001, **factores):
    """Crea una calificación MANUAL del corredor (con RLS fijado para ese corredor)."""
    fijar_corredor(corredor_obj)
    instrumento = Instrumento.objects.get(codigo=codigo, mercado=mercado, corredor=None)
    evento, _ = EventoCapital.objects.get_or_create(
        instrumento=instrumento, ejercicio=ejercicio, secuencia_evento=secuencia)
    datos = {"factor_08": factores.pop("factor_08", "0.6"), "factor_09": factores.pop("factor_09", "0.4")}
    datos.update(factores)
    return Calificacion.objects.create(
        evento=evento, corredor=corredor_obj, origen="MANUAL", fecha_pago="2025-05-15", **datos)
