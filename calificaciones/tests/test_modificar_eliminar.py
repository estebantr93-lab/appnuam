from decimal import Decimal

from django.test import TestCase

from auditoria.models import RegistroLog
from calificaciones.calculo import COLUMNAS
from calificaciones.models import Calificacion, CalificacionVigente
from calificaciones.tests.test_ingreso import MONTOS_HDU, PASO1, PASO2, PASO3, datos_paso1, flujo_ingreso
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

D = Decimal


def grabar_modificacion(cliente, pk, paso1=None, montos=None, factores=None):
    """Abre la modificación y recorre los 3 pasos con los datos cargados, cambiando lo indicado."""
    respuesta = cliente.get(f"/calificaciones/{pk}/modificar/")
    if respuesta.status_code != 302:
        return respuesta
    estado = cliente.session["ingreso"]
    datos1 = {k: v for k, v in estado["paso1"].items()}
    datos1.update(paso1 or {})
    respuesta = cliente.post(PASO1, datos1)
    if respuesta.status_code != 302:
        return respuesta
    estado = cliente.session["ingreso"]
    if estado["tipo"] == "MONTOS":
        actuales = {int(n): v for n, v in estado["montos"].items()}
        actuales.update(montos or {})
        datos2 = {f"m{n}": actuales[n] for n in COLUMNAS}
    else:
        actuales = {int(n): v for n, v in estado["factores"].items()}
        actuales.update(factores or {})
        datos2 = {f"f{n}": actuales[n] for n in COLUMNAS}
    datos2["accion"] = "siguiente"
    cliente.post(PASO2, datos2)
    guardados = cliente.session["ingreso"]["factores"]
    return cliente.post(PASO3, {**{f"f{n}": guardados[str(n)] for n in COLUMNAS}, "accion": "grabar"})


class ModificarTests(TestCase):
    def setUp(self):
        self.a = corredor("Corredor A")
        self.operador = cliente_con_sesion("alumno@inacap.cl")
        flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="15001"), montos=MONTOS_HDU)
        fijar_corredor(self.a)
        self.propia = Calificacion.objects.get(corredor=self.a, evento__secuencia_evento=15001)

    def test_caso1_modificar_columna_9_recalcula_y_deja_antes_y_despues(self):
        respuesta = grabar_modificacion(self.operador, self.propia.pk, montos={9: "128323756"})
        self.assertRedirects(respuesta, "/calificaciones/")
        fijar_corredor(self.a)
        modificada = Calificacion.objects.get(pk=self.propia.pk)
        total = D("192770580") + D("128323756") + D("111812860")
        self.assertEqual(modificada.factor_09, (D("128323756") / total).quantize(D("0.00000001")))
        self.assertEqual(modificada.monto_09, D("128323756"))
        self.assertIsNotNone(modificada.fecha_ultima_modificacion)
        entrada = RegistroLog.objects.get(accion="MODIFICACION", calificacion_id=self.propia.pk)
        self.assertEqual(entrada.valor_anterior["factor_09"], "0.17400052")
        self.assertEqual(entrada.valor_nuevo["factor_09"], str(modificada.factor_09))
        self.assertEqual(entrada.valor_anterior["monto_09"], "64161878.00000000")

    def test_la_llave_no_cambia_aunque_llegue_otra(self):
        grabar_modificacion(self.operador, self.propia.pk,
                            paso1={"secuencia": "19999", "instrumento": "OTRO", "descripcion": "Cambiada"})
        fijar_corredor(self.a)
        modificada = Calificacion.objects.get(pk=self.propia.pk)
        self.assertEqual(modificada.evento.secuencia_evento, 15001)
        self.assertEqual(modificada.evento.instrumento.codigo, "EMPRESA-HDU")
        self.assertEqual(modificada.descripcion, "Cambiada")

    def test_caso2_op_b_abre_por_url_una_de_a(self):
        cliente_b = cliente_con_sesion("op_b")
        respuesta = cliente_b.get(f"/calificaciones/{self.propia.pk}/modificar/")
        self.assertEqual(respuesta.status_code, 403)
        respuesta = cliente_b.post(f"/calificaciones/{self.propia.pk}/eliminar/")
        self.assertEqual(respuesta.status_code, 403)
        fijar_corredor(self.a)
        self.assertEqual(Calificacion.objects.get(pk=self.propia.pk).factor_09, D("0.17400052"))
        fijar_corredor(corredor("Corredor B"))
        self.assertEqual(RegistroLog.objects.filter(
            accion="ACCESO_DENEGADO", llave_registro=f"calificacion id={self.propia.pk}").count(), 2)

    def test_caso3_modificar_una_de_la_bolsa_crea_copia(self):
        fijar_corredor(self.a)
        bolsa = Calificacion.objects.get(corredor__isnull=True, evento__instrumento__codigo="MINERA-NORTE")
        respuesta = grabar_modificacion(self.operador, bolsa.pk, factores={8: "0.5", 9: "0.5"})
        self.assertRedirects(respuesta, "/calificaciones/")
        fijar_corredor(self.a)
        original = Calificacion.objects.get(pk=bolsa.pk)
        self.assertEqual(original.factor_08, D("0.61"))
        self.assertIsNone(original.fecha_ultima_modificacion)
        copia = Calificacion.objects.get(corredor=self.a, evento=bolsa.evento)
        self.assertEqual(copia.origen, "MANUAL")
        self.assertEqual(copia.factor_08, D("0.5"))
        vigente = CalificacionVigente.objects.get(evento=bolsa.evento)
        self.assertEqual(vigente.pk, copia.pk)
        entrada = RegistroLog.objects.get(accion="MODIFICACION", calificacion_id=copia.pk)
        self.assertEqual(entrada.valor_anterior["origen"], "BOLSA")

    def test_modificar_con_suma_mayor_que_1_no_graba(self):
        respuesta = grabar_modificacion(self.operador, self.propia.pk, montos={9: "0"})
        self.assertRedirects(respuesta, "/calificaciones/")  # suma = 1: válida
        cliente = self.operador
        cliente.get(f"/calificaciones/{self.propia.pk}/modificar/")
        cliente.post(PASO1, cliente.session["ingreso"]["paso1"])
        cliente.post(PASO2 + "?tipo=FACTORES")
        datos = {f"f{n}": "0" for n in COLUMNAS}
        datos.update({"f8": "0.7", "f9": "0.30000001", "accion": "grabar"})
        sesion = cliente.session
        sesion["ingreso"]["factores"] = {str(n): "0" for n in COLUMNAS}
        sesion.save()
        respuesta = cliente.post(PASO3, datos)
        self.assertContains(respuesta, "1,00000001")
        fijar_corredor(self.a)
        self.assertNotEqual(Calificacion.objects.get(pk=self.propia.pk).factor_09, D("0.30000001"))


class EliminarTests(TestCase):
    def setUp(self):
        self.a = corredor("Corredor A")
        self.operador = cliente_con_sesion("alumno@inacap.cl")
        # Copia propia de un evento que también tiene calificación de la Bolsa (EMPRESA-HDU 10450).
        flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="10450", fecha_pago="2025-05-12"),
                      factores={8: "0.5", 9: "0.5"})
        fijar_corredor(self.a)
        self.propia = Calificacion.objects.get(corredor=self.a, evento__secuencia_evento=10450)

    def test_eliminar_por_get_no_hace_nada(self):
        respuesta = self.operador.get(f"/calificaciones/{self.propia.pk}/eliminar/")
        self.assertEqual(respuesta.status_code, 405)
        fijar_corredor(self.a)
        self.assertTrue(Calificacion.objects.filter(pk=self.propia.pk).exists())

    def test_eliminar_por_post_deja_de_verse_y_queda_en_el_log(self):
        respuesta = self.operador.post(f"/calificaciones/{self.propia.pk}/eliminar/")
        self.assertRedirects(respuesta, "/calificaciones/")
        fijar_corredor(self.a)
        self.assertFalse(Calificacion.objects.filter(pk=self.propia.pk).exists())
        entrada = RegistroLog.objects.get(accion="ELIMINACION", calificacion_id=self.propia.pk)
        self.assertEqual(entrada.valor_anterior["factor_08"], "0.50000000")
        self.assertEqual(entrada.llave_registro, "ACCIONES|EMPRESA-HDU|2025|10450")
        # La grilla vuelve a mostrar la de la Bolsa.
        vigente = CalificacionVigente.objects.get(evento=self.propia.evento)
        self.assertEqual(vigente.origen, "BOLSA")

    def test_no_se_elimina_una_de_la_bolsa(self):
        fijar_corredor(self.a)
        bolsa = Calificacion.objects.get(corredor__isnull=True, evento__instrumento__codigo="RETAIL-SUR")
        respuesta = self.operador.post(f"/calificaciones/{bolsa.pk}/eliminar/")
        self.assertEqual(respuesta.status_code, 403)
        fijar_corredor(self.a)
        self.assertTrue(Calificacion.objects.filter(pk=bolsa.pk).exists())

    def test_consultor_no_elimina(self):
        respuesta = cliente_con_sesion("consultor_a").post(f"/calificaciones/{self.propia.pk}/eliminar/")
        self.assertEqual(respuesta.status_code, 403)
        fijar_corredor(self.a)
        self.assertTrue(Calificacion.objects.filter(pk=self.propia.pk).exists())

    def test_la_grilla_ofrece_eliminar_solo_las_propias(self):
        respuesta = self.operador.get("/calificaciones/")
        html = respuesta.content.decode()
        self.assertIn(f'data-url="/calificaciones/{self.propia.pk}/eliminar/"', html)
        self.assertEqual(html.count('data-url="/calificaciones/'), 1)  # las de la Bolsa no se ofrecen
