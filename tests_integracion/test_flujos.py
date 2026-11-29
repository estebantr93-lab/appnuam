"""Pruebas de integración de punta a punta con el Client de Django.

Cada prueba lleva en su nombre el ID de docs/matriz_pruebas.md.
"""
import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import Client, TestCase, override_settings

from auditoria.models import RegistroLog
from calificaciones.calculo import COLUMNAS
from calificaciones.models import Calificacion, CalificacionVigente
from calificaciones.tests.test_ingreso import MONTOS_HDU, datos_paso1, flujo_ingreso
from calificaciones.tests.test_modificar_eliminar import grabar_modificacion
from carga_masiva.models import CargaMasiva
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor, usuario

D = Decimal
DATOS = Path(settings.BASE_DIR) / "docs" / "datos"
MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="nuam_integracion_")


def propias(nombre_corredor):
    c = corredor(nombre_corredor)
    fijar_corredor(c)
    return Calificacion.objects.filter(corredor=c)


class Clase11Tests(TestCase):
    """Casos 1 a 5 de la clase 11: ingreso en 3 pasos."""

    def setUp(self):
        self.operador = cliente_con_sesion("alumno@inacap.cl")

    def test_C11_1_ejemplo_del_hdu(self):
        respuesta = flujo_ingreso(self.operador, montos=MONTOS_HDU)
        self.assertRedirects(respuesta, "/calificaciones/")
        cal = propias("Corredor A").get(evento__secuencia_evento=10452)
        self.assertEqual([cal.factor_08, cal.factor_09, cal.factor_10, cal.factor_11, cal.factor_25, cal.factor_30],
                         [D("0.52277431"), D("0.17400052"), D("0"), D("0.30322517"), D("0.19335488"), D("0.04294924")])

    def test_C11_2_suma_mayor_que_1(self):
        respuesta = flujo_ingreso(self.operador, factores={8: "0,6", 9: "0,5"})
        self.assertContains(respuesta, "1,10000000")
        self.assertFalse(propias("Corredor A").exists())

    def test_C11_3_secuencia_9999(self):
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="9999"), montos=MONTOS_HDU)
        self.assertContains(respuesta, "La secuencia debe ser mayor a 10.000.")
        self.assertFalse(propias("Corredor A").exists())

    def test_C11_4_duplicado(self):
        flujo_ingreso(self.operador, montos=MONTOS_HDU)
        respuesta = flujo_ingreso(self.operador, montos=MONTOS_HDU)
        self.assertContains(respuesta, "Ya existe una calificación para este evento")
        self.assertEqual(propias("Corredor A").count(), 1)

    def test_C11_5_aislamiento_entre_corredores(self):
        flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="10999"), montos=MONTOS_HDU)
        respuesta = cliente_con_sesion("op_b").get("/calificaciones/", {"instrumento": "EMPRESA-HDU"})
        self.assertNotContains(respuesta, "10.999")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class Clase12Tests(TestCase):
    """Casos 1 a 6 de la clase 12: modificar, eliminar, carga masiva y log."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.operador = cliente_con_sesion("alumno@inacap.cl")

    def ingresar_hdu(self, secuencia="17001"):
        flujo_ingreso(self.operador, paso1=datos_paso1(secuencia=secuencia), montos=MONTOS_HDU)
        return propias("Corredor A").get(evento__secuencia_evento=int(secuencia))

    def subir(self, nombre, tipo="MONTOS"):
        archivo = SimpleUploadedFile(nombre, (DATOS / nombre).read_bytes(), content_type="text/csv")
        self.operador.post("/carga/", {"tipo": tipo, "archivo": archivo})
        fijar_corredor(corredor("Corredor A"))
        return CargaMasiva.objects.order_by("-id").first()

    def test_C12_1_modificar_recalcula_y_deja_antes_y_despues(self):
        cal = self.ingresar_hdu()
        grabar_modificacion(self.operador, cal.pk, montos={9: "128323756"})
        modificada = propias("Corredor A").get(pk=cal.pk)
        self.assertNotEqual(modificada.factor_09, cal.factor_09)
        self.assertIsNotNone(modificada.fecha_ultima_modificacion)
        entrada = RegistroLog.objects.get(accion="MODIFICACION", calificacion_id=cal.pk)
        self.assertEqual(entrada.valor_anterior["factor_09"], "0.17400052")
        self.assertEqual(entrada.valor_nuevo["factor_09"], str(modificada.factor_09))

    def test_C12_2_acceso_por_url_a_una_ajena(self):
        cal = self.ingresar_hdu()
        cliente_b = cliente_con_sesion("op_b")
        self.assertEqual(cliente_b.get(f"/calificaciones/{cal.pk}/modificar/").status_code, 403)
        self.assertEqual(propias("Corredor A").get(pk=cal.pk).factor_09, D("0.17400052"))

    def test_C12_3_eliminar_con_confirmacion(self):
        cal = self.ingresar_hdu()
        self.assertEqual(self.operador.get(f"/calificaciones/{cal.pk}/eliminar/").status_code, 405)
        self.assertTrue(propias("Corredor A").filter(pk=cal.pk).exists())
        self.operador.post(f"/calificaciones/{cal.pk}/eliminar/")
        self.assertFalse(propias("Corredor A").filter(pk=cal.pk).exists())
        self.assertTrue(RegistroLog.objects.filter(accion="ELIMINACION", calificacion_id=cal.pk).exists())

    def test_C12_4_carga_con_errores_no_graba(self):
        carga = self.subir("carga_masiva_prueba_nuam.csv")
        self.assertEqual(carga.estado, "CON_ERRORES")
        self.assertEqual(carga.filas.filter(valida=False).count(), 5)
        self.operador.post(f"/carga/{carga.pk}/grabar/")
        self.assertFalse(propias("Corredor A").exists())

    def test_C12_5_carga_valida_dos_veces_sin_duplicar(self):
        for _ in range(2):
            carga = self.subir("carga_valida_montos_nuam.csv")
            self.operador.post(f"/carga/{carga.pk}/grabar/")
        self.assertEqual(propias("Corredor A").filter(origen="ARCHIVO").count(), 3)

    def test_C12_6_supervisor_consulta_el_log(self):
        self.ingresar_hdu("17006")
        respuesta = cliente_con_sesion("supervisor_a").get("/auditoria/log/", {"accion": "INGRESO"})
        self.assertContains(respuesta, "ACCIONES|EMPRESA-HDU|2025|17006")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class SeguridadTests(TestCase):
    def test_PS_01_acceso_a_datos_ajenos(self):
        flujo_ingreso(cliente_con_sesion("alumno@inacap.cl"), paso1=datos_paso1(secuencia="18001"),
                      montos=MONTOS_HDU)
        cal = propias("Corredor A").get(evento__secuencia_evento=18001)
        cliente_b = cliente_con_sesion("op_b")
        for url in (f"/calificaciones/{cal.pk}/modificar/",):
            self.assertEqual(cliente_b.get(url).status_code, 403)
        self.assertEqual(cliente_b.post(f"/calificaciones/{cal.pk}/eliminar/").status_code, 403)
        fijar_corredor(corredor("Corredor B"))
        self.assertEqual(RegistroLog.objects.filter(accion="ACCESO_DENEGADO", usuario=usuario("op_b")).count(), 2)
        self.assertTrue(propias("Corredor A").filter(pk=cal.pk).exists())

    def test_PS_02_formulas_e_inyeccion_en_el_csv_quedan_como_texto(self):
        encabezado = (DATOS / "carga_valida_montos_nuam.csv").read_text(encoding="utf-8-sig").splitlines()[0]
        ceros = ";".join(["0"] * 29)
        filas = [
            f"MONTOS;2025;ACN;VINA-VALLE;15-05-2025;19001;1;0;=1+1;100;{ceros}",
            f"MONTOS;2025;ACN;PUERTO-AUSTRAL;15-05-2025;19002;1;0;@SUM(A1);100;{ceros}",
            f"MONTOS;2025;ACN;X' OR '1'='1' --;15-05-2025;19003;1;0;;100;{ceros}",
        ]
        contenido = "\n".join([encabezado] + filas).encode()
        operador = cliente_con_sesion("alumno@inacap.cl")
        operador.post("/carga/", {"tipo": "MONTOS", "archivo": SimpleUploadedFile("ataque.csv", contenido)})
        fijar_corredor(corredor("Corredor A"))
        carga = CargaMasiva.objects.order_by("-id").first()
        filas_carga = {f.numero_fila: f for f in carga.filas.all()}
        self.assertEqual(filas_carga[2].datos["original"]["descripcion"], "'=1+1")
        self.assertEqual(filas_carga[3].datos["original"]["descripcion"], "'@SUM(A1)")
        self.assertEqual(filas_carga[4].motivo_error,
                         "instrumento: use solo letras, números, punto, guion o guion bajo")
        self.assertNotIn("Traceback", filas_carga[4].motivo_error)
        with connection.cursor() as cursor:  # la tabla sigue existiendo
            cursor.execute("SELECT count(*) FROM calificacion")

    def test_PS_03_bloqueo_al_quinto_intento(self):
        cliente = Client()
        for _ in range(5):
            cliente.post("/login/", {"nombre_usuario": "supervisor_a", "contrasena": "mala"})
        respuesta = cliente.post("/login/", {"nombre_usuario": "supervisor_a",
                                             "contrasena": settings.SEED_PASSWORD})
        self.assertContains(respuesta, "bloqueada")
        self.assertEqual(usuario("supervisor_a").intentos_fallidos, 5)


class CabecerasTests(TestCase):
    def test_PS_04_cabeceras_de_seguridad_y_sin_scripts_incrustados(self):
        respuesta = cliente_con_sesion("alumno@inacap.cl").get("/calificaciones/")
        csp = respuesta["Content-Security-Policy"]
        self.assertIn("script-src 'self' https://cdn.jsdelivr.net", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertEqual(respuesta["X-Frame-Options"], "DENY")
        self.assertEqual(respuesta["X-Content-Type-Options"], "nosniff")
        self.assertEqual(respuesta["Referrer-Policy"], "same-origin")
        html = respuesta.content.decode()
        self.assertNotIn("<script>", html)
        self.assertNotIn('style="', html)
        self.assertIn('integrity="sha384-', html)  # Bootstrap con integridad SRI

    def test_PS_05_cookies_de_sesion_protegidas(self):
        respuesta = Client().post("/login/", {"nombre_usuario": "alumno@inacap.cl",
                                              "contrasena": settings.SEED_PASSWORD})
        cookie = respuesta.cookies["sessionid"]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(int(cookie["max-age"]), 900)


class FuncionalesTests(TestCase):
    def test_PF_04_modificar_una_de_la_bolsa_crea_copia(self):
        operador = cliente_con_sesion("alumno@inacap.cl")
        fijar_corredor(corredor("Corredor A"))
        bolsa = Calificacion.objects.get(corredor__isnull=True, evento__instrumento__codigo="RETAIL-SUR")
        grabar_modificacion(operador, bolsa.pk, factores={8: "0.65", 9: "0.35"})
        fijar_corredor(corredor("Corredor A"))
        self.assertEqual(Calificacion.objects.get(pk=bolsa.pk).factor_08, D("0.7"))
        copia = Calificacion.objects.get(corredor=corredor("Corredor A"), evento=bolsa.evento)
        self.assertEqual(copia.factor_08, D("0.65"))
        # Otro corredor sigue viendo la de la Bolsa.
        fijar_corredor(corredor("Corredor B"))
        self.assertEqual(CalificacionVigente.objects.get(evento=bolsa.evento).factor_08, D("0.7"))

    def test_PF_05_eliminar_la_propia_vuelve_a_mostrar_la_de_la_bolsa(self):
        operador = cliente_con_sesion("alumno@inacap.cl")
        fijar_corredor(corredor("Corredor A"))
        bolsa = Calificacion.objects.get(corredor__isnull=True, evento__instrumento__codigo="EMPRESA-HDU")
        grabar_modificacion(operador, bolsa.pk, factores={8: "0.5", 9: "0.5", 11: "0"})
        copia = propias("Corredor A").get(evento=bolsa.evento)
        operador.post(f"/calificaciones/{copia.pk}/eliminar/")
        fijar_corredor(corredor("Corredor A"))
        vigente = CalificacionVigente.objects.get(evento=bolsa.evento)
        self.assertEqual((vigente.origen, vigente.factor_08), ("BOLSA", D("0.52277431")))


@override_settings(ROOT_URLCONF="tests_integracion.urls_prueba", DEBUG=False)
class LogsTecnicosTests(TestCase):
    def test_LT_01_error_500_generico_con_codigo_y_traza_en_el_log(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        cliente.raise_request_exception = False
        with self.assertLogs("nuam", level="ERROR") as registro:
            respuesta = cliente.get("/prueba-error-500/")
        self.assertEqual(respuesta.status_code, 500)
        self.assertContains(respuesta, "Código de incidente", status_code=500)
        self.assertNotContains(respuesta, "detalle interno", status_code=500)
        codigo = respuesta.context["codigo_incidente"]
        self.assertTrue(any(codigo in linea and "detalle interno" in linea for linea in registro.output))
