from decimal import Decimal

from django.test import SimpleTestCase, TestCase

from calificaciones.models import Calificacion
from core.pruebas import corredor, fijar_corredor
from integracion_bolsa.fuente import IFuenteBolsa, SimuladorBolsa
from integracion_bolsa.management.commands.publicar_bolsa import publicar


class SimuladorTests(SimpleTestCase):
    def test_simulador_implementa_la_interfaz_y_calcula_el_ejemplo_del_hdu(self):
        fuente = SimuladorBolsa()
        self.assertIsInstance(fuente, IFuenteBolsa)
        hdu = next(p for p in fuente.publicaciones() if p.instrumento == "EMPRESA-HDU")
        self.assertEqual(hdu.factores[8], Decimal("0.52277431"))
        self.assertEqual(hdu.factores[30], Decimal("0.04294924"))


class PublicarBolsaTests(TestCase):
    databases = {"default", "bolsa"}

    def test_publicar_dos_veces_no_duplica(self):
        fijar_corredor(corredor("Corredor A"))
        antes = Calificacion.objects.filter(origen="BOLSA").count()
        insertadas, actualizadas = publicar()
        self.assertEqual(insertadas, 0)
        self.assertEqual(actualizadas, antes)
        self.assertEqual(Calificacion.objects.filter(origen="BOLSA").count(), antes)

    def test_las_de_la_bolsa_no_tienen_corredor(self):
        fijar_corredor(corredor("Corredor A"))
        self.assertTrue(Calificacion.objects.filter(origen="BOLSA").exists())
        self.assertFalse(Calificacion.objects.filter(origen="BOLSA", corredor__isnull=False).exists())
