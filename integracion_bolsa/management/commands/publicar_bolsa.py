"""Publica las calificaciones de la Bolsa (origen BOLSA, sin corredor) con el rol app_bolsa_sim.

Inserta o actualiza por evento: ejecutarlo dos veces no duplica nada.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from calificaciones.columnas import COLUMNAS, campo_factor, campo_monto
from calificaciones.models import Calificacion, EventoCapital, Instrumento
from integracion_bolsa.fuente import SimuladorBolsa

ALIAS = "bolsa"


def publicar(fuente=None):
    fuente = fuente or SimuladorBolsa()
    insertadas = actualizadas = 0
    with transaction.atomic(using=ALIAS):
        for pub in fuente.publicaciones():
            instrumento, _ = Instrumento.objects.using(ALIAS).get_or_create(
                codigo=pub.instrumento, mercado=pub.mercado, corredor=None,
                defaults={"inscrito_bolsa": True},
            )
            evento, _ = EventoCapital.objects.using(ALIAS).get_or_create(
                instrumento=instrumento, ejercicio=pub.ejercicio, secuencia_evento=pub.secuencia,
            )
            valores = {
                "origen": "BOLSA",
                "fecha_pago": pub.fecha_pago,
                "numero_dividendo": pub.numero_dividendo,
                "valor_historico": pub.valor_historico,
                "descripcion": pub.descripcion,
            }
            for n in COLUMNAS:
                valores[campo_monto(n)] = pub.montos.get(n)
                valores[campo_factor(n)] = pub.factores[n]
            _, creada = Calificacion.objects.using(ALIAS).update_or_create(
                evento=evento, corredor=None, defaults=valores,
            )
            if creada:
                insertadas += 1
            else:
                actualizadas += 1
    return insertadas, actualizadas


class Command(BaseCommand):
    help = "Publica las calificaciones de la Bolsa simulada (integracion_bolsa/datos/bolsa.csv)."

    def handle(self, *args, **options):
        insertadas, actualizadas = publicar()
        self.stdout.write(self.style.SUCCESS(
            f"Bolsa publicada: {insertadas} nuevas, {actualizadas} actualizadas."
        ))
