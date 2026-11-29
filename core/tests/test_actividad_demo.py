import shutil
import tempfile
from io import StringIO

from django.core.management import call_command
from django.test import TestCase, override_settings

from auditoria.models import RegistroLog
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="nuam_demo_")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class ActividadDemoTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def test_genera_entradas_reales_en_el_log_del_corredor_a(self):
        call_command("generar_actividad_demo", stdout=StringIO())
        fijar_corredor(corredor("Corredor A"))
        acciones = set(RegistroLog.objects.values_list("accion", flat=True))
        self.assertEqual(acciones, {"INGRESO", "MODIFICACION", "ELIMINACION", "ACCESO_DENEGADO"})
        self.assertTrue(RegistroLog.objects.filter(forma="ARCHIVO").exists())
        respuesta = cliente_con_sesion("supervisor_a").get("/auditoria/log/")
        self.assertContains(respuesta, "Ver antes y después")
        # Se puede repetir: la segunda carga actualiza en vez de duplicar.
        call_command("generar_actividad_demo", stdout=StringIO())
        fijar_corredor(corredor("Corredor A"))
        self.assertEqual(RegistroLog.objects.filter(accion="ACTUALIZACION", forma="ARCHIVO").count(), 3)
