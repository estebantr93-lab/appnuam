"""Pruebas de borde (límites exactos de cada regla) y de estrés (volumen máximo permitido).

Los tiempos medidos se imprimen y se comparan con las métricas de docs/plan_pruebas.md.
"""
import shutil
import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from calificaciones.models import Calificacion
from calificaciones.tests.test_ingreso import datos_paso1, flujo_ingreso
from carga_masiva.models import CargaMasiva
from carga_masiva.validacion import ENCABEZADO, RECHAZO_FILAS, RECHAZO_TAMANO
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="nuam_estres_")
INSTRUMENTOS = ["EMPRESA-HDU", "MINERA-NORTE", "RETAIL-SUR", "ENERGIA-CENTRO",
                "BANCO-ANDINO", "VINA-VALLE", "PUERTO-AUSTRAL"]
LIMITE_CARGA_5000_SEGUNDOS = 30
LIMITE_GRILLA_SEGUNDOS = 2


def fila_csv(instrumento, secuencia, c8="600", c9="400", descripcion="Fila"):
    columnas = [c8, c9] + ["0"] * 28
    return ";".join(["MONTOS", "2025", "ACN", instrumento, "15-05-2025", str(secuencia), "1", "0",
                     descripcion] + columnas)


def archivo(filas, nombre="estres.csv"):
    texto = ";".join(ENCABEZADO) + "\n" + "\n".join(filas) + "\n"
    return SimpleUploadedFile(nombre, texto.encode("utf-8"), content_type="text/csv")


def filas_validas(cantidad, desde=30001):
    return [fila_csv(INSTRUMENTOS[i % len(INSTRUMENTOS)], desde + i) for i in range(cantidad)]


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class BordeTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.a = corredor("Corredor A")
        self.operador = cliente_con_sesion("alumno@inacap.cl")

    def subir(self, archivo_subido):
        respuesta = self.operador.post("/carga/", {"tipo": "MONTOS", "archivo": archivo_subido})
        fijar_corredor(self.a)
        return respuesta, CargaMasiva.objects.order_by("-id").first()

    def resultado(self, fila):
        _, carga = self.subir(archivo([fila]))
        f = carga.filas.get()
        return "válida" if f.valida else f.motivo_error

    def test_BO_01_secuencia_10000_no_y_10001_si(self):
        self.assertEqual(self.resultado(fila_csv("RETAIL-SUR", 10000)),
                         "secuencia: debe ser un entero mayor a 10.000")
        self.assertEqual(self.resultado(fila_csv("RETAIL-SUR", 10001)), "válida")
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="10000"), factores={8: "1"})
        self.assertContains(respuesta, "La secuencia debe ser mayor a 10.000.")
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="10001"), factores={8: "1"})
        self.assertRedirects(respuesta, "/calificaciones/")

    def test_BO_02_suma_exacta_1_si_y_1_00000001_no(self):
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="31001"),
                                  factores={8: "0.33333333", 9: "0.33333333", 10: "0.33333334"})
        self.assertRedirects(respuesta, "/calificaciones/")
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="31002"),
                                  factores={8: "0.33333333", 9: "0.33333334", 10: "0.33333334"})
        self.assertContains(respuesta, "1,00000001")

    def test_BO_03_factor_1_si_y_mayor_que_1_no(self):
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="31003"), factores={8: "1"})
        self.assertRedirects(respuesta, "/calificaciones/")
        respuesta = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="31004"), factores={8: "1.00000001"})
        self.assertContains(respuesta, "Debe estar entre 0 y 1.")

    def test_BO_04_montos_con_2_decimales_si_y_3_no(self):
        self.assertEqual(self.resultado(fila_csv("RETAIL-SUR", 31005, c8="600,25")), "válida")
        self.assertEqual(self.resultado(fila_csv("RETAIL-SUR", 31006, c8="600,255")),
                         "c8: los montos admiten hasta 2 decimales")

    def test_BO_05_descripcion_de_200_si_y_201_no(self):
        self.assertEqual(self.resultado(fila_csv("RETAIL-SUR", 31007, descripcion="D" * 200)), "válida")
        self.assertEqual(self.resultado(fila_csv("RETAIL-SUR", 31008, descripcion="D" * 201)),
                         "descripcion: máximo 200 caracteres")

    def test_BO_06_5000_filas_si_y_5001_no(self):
        _, carga = self.subir(archivo(filas_validas(5001)))
        self.assertEqual(carga.estado, "RECHAZADA")
        respuesta, _ = self.subir(archivo(filas_validas(5001)))
        self.assertContains(respuesta, RECHAZO_FILAS)
        _, carga = self.subir(archivo(filas_validas(5000)))
        self.assertEqual(carga.estado, "LISTA")

    def test_BO_07_archivo_de_mas_de_10_mb(self):
        relleno = "D" * 190
        filas = []
        tamano = 0
        while tamano <= settings.CARGA_MAX_BYTES:
            fila = fila_csv("RETAIL-SUR", 40001 + len(filas), descripcion=relleno)
            filas.append(fila)
            tamano += len(fila) + 1
        respuesta, carga = self.subir(archivo(filas))
        self.assertContains(respuesta, RECHAZO_TAMANO)
        self.assertEqual(carga.estado, "RECHAZADA")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class EstresTests(TestCase):
    def setUp(self):
        self.a = corredor("Corredor A")
        self.operador = cliente_con_sesion("alumno@inacap.cl")

    def test_ES_01_carga_de_5000_filas_y_grilla_con_5000_calificaciones(self):
        inicio = time.perf_counter()
        self.operador.post("/carga/", {"tipo": "MONTOS", "archivo": archivo(filas_validas(5000))})
        fijar_corredor(self.a)
        carga = CargaMasiva.objects.order_by("-id").first()
        validar = time.perf_counter() - inicio
        self.assertEqual(carga.estado, "LISTA")

        inicio = time.perf_counter()
        self.operador.post(f"/carga/{carga.pk}/grabar/")
        grabar = time.perf_counter() - inicio
        fijar_corredor(self.a)
        carga.refresh_from_db()
        self.assertEqual((carga.estado, carga.insertadas), ("GRABADA", 5000))
        self.assertEqual(Calificacion.objects.filter(corredor=self.a).count(), 5000)

        inicio = time.perf_counter()
        respuesta = self.operador.get("/calificaciones/", {"pagina": "60"})
        grilla = time.perf_counter() - inicio
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Página 60 de 101")

        print(f"\n[ES-01] validar 5.000 filas: {validar:.1f} s · grabar 5.000: {grabar:.1f} s · "
              f"grilla página 60 de 5.007 calificaciones: {grilla:.2f} s")
        self.assertLess(validar + grabar, LIMITE_CARGA_5000_SEGUNDOS)
        self.assertLess(grilla, LIMITE_GRILLA_SEGUNDOS)
