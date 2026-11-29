from decimal import Decimal

from django.test import TestCase

from auditoria.models import RegistroLog
from calificaciones.calculo import COLUMNAS
from calificaciones.models import Calificacion, CalificacionVigente, Instrumento
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

D = Decimal
PASO1 = "/calificaciones/ingreso/paso-1/"
PASO2 = "/calificaciones/ingreso/paso-2/"
PASO3 = "/calificaciones/ingreso/paso-3/"
MONTOS_HDU = {8: "192.770.580", 9: "64.161.878", 10: "0", 11: "111.812.860", 25: "71.298.705", 30: "15.837.333"}


def datos_paso1(**cambios):
    datos = {
        "mercado": "ACCIONES", "ejercicio": "2025", "instrumento": "EMPRESA-HDU",
        "fecha_pago": "2025-05-15", "secuencia": "10452", "numero_dividendo": "112",
        "valor_historico": "", "descripcion": "Dividendo 112", "tipo_sociedad": "A", "isfut": "0",
    }
    datos.update(cambios)
    return datos


def flujo_ingreso(cliente, paso1=None, montos=None, factores=None):
    """Recorre los 3 pasos como lo haría el operador y devuelve la respuesta de Grabar."""
    cliente.get("/calificaciones/ingresar/")
    respuesta = cliente.post(PASO1, paso1 or datos_paso1())
    if respuesta.status_code != 302:
        return respuesta
    if montos is not None:
        datos = {f"m{n}": montos.get(n, "") for n in COLUMNAS}
    else:
        cliente.get(PASO2 + "?tipo=FACTORES")
        datos = {f"f{n}": factores.get(n, "0") for n in COLUMNAS}
    datos["accion"] = "siguiente"
    respuesta = cliente.post(PASO2, datos)
    if respuesta.status_code != 302:
        return respuesta
    guardados = cliente.session["ingreso"]["factores"]
    datos = {f"f{n}": guardados[str(n)] for n in COLUMNAS}
    datos["accion"] = "grabar"
    return cliente.post(PASO3, datos)


def calificaciones_de(corredor_obj):
    fijar_corredor(corredor_obj)
    return Calificacion.objects.filter(corredor=corredor_obj)


class MantenedorTests(TestCase):
    def test_grilla_muestra_la_bolsa_y_filtra(self):
        cliente = cliente_con_sesion("consultor_a")
        respuesta = cliente.get("/calificaciones/")
        self.assertContains(respuesta, "EMPRESA-HDU")
        self.assertContains(respuesta, "0,52277431")
        respuesta = cliente.get("/calificaciones/", {"mercado": "CFI"})
        self.assertContains(respuesta, 'class="fijo fijo-2">CFI-RENTA-LOCAL')
        self.assertNotContains(respuesta, 'class="fijo fijo-2">EMPRESA-HDU')
        respuesta = cliente.get("/calificaciones/", {"ejercicio": "1999"})
        self.assertContains(respuesta, "No se encontraron registros para los filtros seleccionados")

    def test_filtro_invalido_no_rompe(self):
        cliente = cliente_con_sesion("consultor_a")
        respuesta = cliente.get("/calificaciones/", {"ejercicio": "abc", "mercado": "OTRO"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "No se encontraron registros")

    def test_consultor_no_ve_botones_de_edicion(self):
        respuesta = cliente_con_sesion("consultor_a").get("/calificaciones/")
        self.assertNotContains(respuesta, "Nueva calificación")
        respuesta = cliente_con_sesion("alumno@inacap.cl").get("/calificaciones/")
        self.assertContains(respuesta, "Nueva calificación")


class IngresoTests(TestCase):
    """Casos 1 a 5 de la clase 11 y validación en el servidor."""

    def test_caso1_ejemplo_del_hdu_graba_con_los_factores_esperados(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        respuesta = flujo_ingreso(cliente, montos=MONTOS_HDU)
        self.assertRedirects(respuesta, "/calificaciones/")
        a = corredor("Corredor A")
        calificacion = calificaciones_de(a).get(evento__secuencia_evento=10452)
        self.assertEqual(calificacion.origen, "MANUAL")
        self.assertEqual(calificacion.factor_08, D("0.52277431"))
        self.assertEqual(calificacion.factor_09, D("0.17400052"))
        self.assertEqual(calificacion.factor_10, D("0"))
        self.assertEqual(calificacion.factor_11, D("0.30322517"))
        self.assertEqual(calificacion.factor_25, D("0.19335488"))
        self.assertEqual(calificacion.factor_30, D("0.04294924"))
        self.assertEqual(calificacion.monto_08, D("192770580"))
        entrada = RegistroLog.objects.get(accion="INGRESO", calificacion_id=calificacion.pk)
        self.assertEqual(entrada.forma, "MANUAL")
        self.assertEqual(entrada.llave_registro, "ACCIONES|EMPRESA-HDU|2025|10452")
        self.assertEqual(entrada.valor_nuevo["factor_08"], "0.52277431")

    def test_caso2_suma_1_10_no_graba(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        respuesta = flujo_ingreso(cliente, factores={8: "0,6", 9: "0,5"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "1,10000000")
        self.assertFalse(calificaciones_de(corredor("Corredor A")).filter(
            evento__secuencia_evento=10452).exists())

    def test_caso3_secuencia_9999_no_graba(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        respuesta = flujo_ingreso(cliente, paso1=datos_paso1(secuencia="9999"), montos=MONTOS_HDU)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "La secuencia debe ser mayor a 10.000.")
        self.assertFalse(calificaciones_de(corredor("Corredor A")).exists())

    def test_caso4_duplicado_no_graba(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        flujo_ingreso(cliente, montos=MONTOS_HDU)
        respuesta = flujo_ingreso(cliente, montos=MONTOS_HDU)
        self.assertContains(respuesta, "Ya existe una calificación para este evento")
        self.assertEqual(calificaciones_de(corredor("Corredor A")).count(), 1)

    def test_caso4b_duplicado_detectado_al_grabar(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        cliente.get("/calificaciones/ingresar/")
        cliente.post(PASO1, datos_paso1())
        datos = {f"m{n}": MONTOS_HDU.get(n, "") for n in COLUMNAS}
        datos["accion"] = "siguiente"
        cliente.post(PASO2, datos)
        # Mientras tanto se graba la misma calificación desde otra sesión.
        flujo_ingreso(cliente_con_sesion("alumno@inacap.cl"), montos=MONTOS_HDU)
        guardados = cliente.session["ingreso"]["factores"]
        respuesta = cliente.post(PASO3, {**{f"f{n}": guardados[str(n)] for n in COLUMNAS}, "accion": "grabar"})
        self.assertContains(respuesta, "Ya existe una calificación para este evento")
        self.assertEqual(calificaciones_de(corredor("Corredor A")).count(), 1)

    def test_caso5_corredor_b_no_ve_lo_de_a(self):
        flujo_ingreso(cliente_con_sesion("alumno@inacap.cl"),
                      paso1=datos_paso1(secuencia="10999"), montos=MONTOS_HDU)
        respuesta = cliente_con_sesion("op_b").get("/calificaciones/", {"instrumento": "EMPRESA-HDU"})
        self.assertNotContains(respuesta, "10.999")
        respuesta = cliente_con_sesion("consultor_a").get("/calificaciones/", {"instrumento": "EMPRESA-HDU"})
        self.assertContains(respuesta, "10.999")

    def test_post_que_se_salta_la_pantalla_con_suma_1_10_no_graba(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        cliente.get("/calificaciones/ingresar/")
        cliente.post(PASO1, datos_paso1())
        sesion = cliente.session
        sesion["ingreso"]["factores"] = {str(n): "0" for n in COLUMNAS}
        sesion.save()
        datos = {f"f{n}": "0" for n in COLUMNAS}
        datos.update({"f8": "0.6", "f9": "0.5", "accion": "grabar"})
        respuesta = cliente.post(PASO3, datos)
        self.assertContains(respuesta, "1,10000000")
        self.assertFalse(calificaciones_de(corredor("Corredor A")).exists())

    def test_sin_montos_en_8_a_19(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        respuesta = flujo_ingreso(cliente, montos={25: "1000"})
        self.assertContains(respuesta, "Sin montos")

    def test_instrumento_nuevo_se_crea_como_local_del_corredor(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        respuesta = flujo_ingreso(cliente, paso1=datos_paso1(instrumento="local-uno"), montos={8: "10"})
        self.assertRedirects(respuesta, "/calificaciones/")
        instrumento = Instrumento.objects.get(codigo="LOCAL-UNO")
        self.assertFalse(instrumento.inscrito_bolsa)
        self.assertEqual(instrumento.corredor, corredor("Corredor A"))

    def test_volver_atras_no_pierde_datos(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        cliente.get("/calificaciones/ingresar/")
        cliente.post(PASO1, datos_paso1(descripcion="No se pierde"))
        respuesta = cliente.post(PASO2, {"m8": "100", "accion": "volver"})
        self.assertRedirects(respuesta, PASO1)
        self.assertContains(cliente.get(PASO1), "No se pierde")
        self.assertContains(cliente.get(PASO2), 'value="100"')

    def test_consultor_no_puede_ingresar(self):
        cliente = cliente_con_sesion("consultor_a")
        self.assertEqual(cliente.post(PASO3, {"accion": "grabar"}).status_code, 403)

    def test_vigente_prefiere_la_del_corredor(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        flujo_ingreso(cliente, paso1=datos_paso1(secuencia="10450", fecha_pago="2025-05-12"),
                      factores={8: "0.5", 9: "0.5"})
        fijar_corredor(corredor("Corredor A"))
        vigente = CalificacionVigente.objects.get(evento__secuencia_evento=10450)
        self.assertEqual(vigente.origen, "MANUAL")
