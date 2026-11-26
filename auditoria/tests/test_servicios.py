from decimal import Decimal

from django.db import DatabaseError, transaction
from django.test import RequestFactory, TestCase

from auditoria.models import RegistroLog
from auditoria.servicios import llave_registro, registrar
from calificaciones.models import Calificacion
from core.pruebas import corredor, crear_calificacion_manual, fijar_corredor, usuario


def solicitud_de(nombre):
    request = RequestFactory().get("/")
    request.user = usuario(nombre)
    return request


class RegistrarTests(TestCase):
    def test_registrar_crea_la_fila_correcta(self):
        fijar_corredor(corredor("Corredor A"))
        registrar(
            solicitud_de("alumno@inacap.cl"), "INGRESO", "MANUAL", "ACCIONES|EMPRESA-HDU|2025|20001",
            calificacion_id=99,
            valor_nuevo={"factor_08": Decimal("0.5227743"), "factor_09": Decimal("0"),
                         "contrasena": "secreta", "fecha": None},
        )
        entrada = RegistroLog.objects.get(calificacion_id=99)
        self.assertEqual(entrada.usuario, usuario("alumno@inacap.cl"))
        self.assertEqual(entrada.corredor, corredor("Corredor A"))
        self.assertEqual(entrada.accion, "INGRESO")
        self.assertEqual(entrada.forma, "MANUAL")
        self.assertEqual(entrada.llave_registro, "ACCIONES|EMPRESA-HDU|2025|20001")
        self.assertEqual(entrada.valor_nuevo["factor_08"], "0.52277430")
        self.assertEqual(entrada.valor_nuevo["factor_09"], "0.00000000")
        self.assertNotIn("contrasena", entrada.valor_nuevo)
        self.assertIsNone(entrada.valor_anterior)

    def test_administrador_queda_sin_corredor(self):
        fijar_corredor(None)
        registrar(solicitud_de("admin_nuam"), "MODIFICACION", "SISTEMA", "USUARIO|op_b")
        # El log del Administrador no lo ve ningún corredor (RLS): se revisa con SQL del dueño en P14.
        fijar_corredor(corredor("Corredor A"))
        self.assertFalse(RegistroLog.objects.filter(llave_registro="USUARIO|op_b").exists())

    def test_llave_registro(self):
        calificacion = crear_calificacion_manual(corredor("Corredor A"), secuencia=20002)
        self.assertEqual(llave_registro(calificacion), "ACCIONES|EMPRESA-HDU|2025|20002")

    def test_app_mantenedor_no_puede_modificar_ni_borrar_el_log(self):
        fijar_corredor(corredor("Corredor A"))
        registrar(solicitud_de("alumno@inacap.cl"), "INGRESO", "MANUAL", "X|Y|2025|20003")
        with self.assertRaises(DatabaseError), transaction.atomic():
            RegistroLog.objects.filter(llave_registro="X|Y|2025|20003").update(accion="ELIMINACION")
        with self.assertRaises(DatabaseError), transaction.atomic():
            RegistroLog.objects.filter(llave_registro="X|Y|2025|20003").delete()
        self.assertTrue(RegistroLog.objects.filter(llave_registro="X|Y|2025|20003").exists())

    def test_corredor_b_no_ve_el_log_de_a(self):
        fijar_corredor(corredor("Corredor A"))
        registrar(solicitud_de("alumno@inacap.cl"), "INGRESO", "MANUAL", "X|Y|2025|20004")
        fijar_corredor(corredor("Corredor B"))
        self.assertFalse(RegistroLog.objects.filter(llave_registro="X|Y|2025|20004").exists())

    def test_si_la_operacion_falla_el_log_tampoco_queda(self):
        a = corredor("Corredor A")
        calificacion = crear_calificacion_manual(a, secuencia=20005)
        with self.assertRaises(DatabaseError), transaction.atomic():
            registrar(solicitud_de("alumno@inacap.cl"), "MODIFICACION", "MANUAL", "X|Y|2025|20005")
            # La base rechaza la suma 8 a 19 mayor que 1.
            Calificacion.objects.filter(pk=calificacion.pk).update(factor_10=Decimal("0.5"))
        fijar_corredor(a)
        self.assertFalse(RegistroLog.objects.filter(llave_registro="X|Y|2025|20005").exists())
