import io
import re
import shutil
import tempfile
import zipfile
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from auditoria.models import RegistroLog
from calificaciones.models import Calificacion
from carga_masiva.models import CargaMasiva
from carga_masiva.validacion import (ENCABEZADO, RECHAZO_CODIFICACION, RECHAZO_ENCABEZADO,
                                     RECHAZO_VACIO)
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

DATOS = Path(settings.BASE_DIR) / "docs" / "datos"
ESPERADOS = DATOS / "resultados_esperados.md"
MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="nuam_media_")


def resultados_esperados(archivo):
    """Lee de resultados_esperados.md la tabla del archivo: {fila: resultado}."""
    texto = ESPERADOS.read_text(encoding="utf-8")
    bloque = texto.split(f"`{archivo}`", 1)[1].split("\n## ", 1)[0]
    esperados = {}
    for linea in bloque.splitlines():
        coincide = re.match(r"^\|\s*(\d+)\s*\|(.*)\|\s*$", linea)
        if not coincide:
            continue
        resultado = coincide.group(2).split("|")[-1].strip()
        if resultado.startswith("Válida"):
            resultado = re.sub(r"\s*\(.*\)$", "", resultado)
        esperados[int(coincide.group(1))] = resultado
    return esperados


def archivo_csv(nombre):
    return SimpleUploadedFile(nombre, (DATOS / nombre).read_bytes(), content_type="text/csv")


def resultados_obtenidos(carga):
    return {
        f.numero_fila: (f"Válida · {f.datos['calculo']['accion']}" if f.valida else f.motivo_error)
        for f in carga.filas.all()
    }


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class CargaMasivaTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.a = corredor("Corredor A")
        self.cliente = cliente_con_sesion("alumno@inacap.cl")

    def subir(self, archivo, tipo="MONTOS", cliente=None):
        respuesta = (cliente or self.cliente).post("/carga/", {"tipo": tipo, "archivo": archivo})
        fijar_corredor(self.a)
        return respuesta, CargaMasiva.objects.filter(corredor=self.a).order_by("-id").first()

    def test_montos_validos_graban_3_y_la_recarga_actualiza_sin_duplicar(self):
        respuesta, carga = self.subir(archivo_csv("carga_valida_montos_nuam.csv"))
        self.assertRedirects(respuesta, f"/carga/{carga.pk}/")
        self.assertEqual(carga.estado, "LISTA")
        esperados = resultados_esperados("carga_valida_montos_nuam.csv")
        self.assertEqual(resultados_obtenidos(carga), {2: "Válida · nueva", 3: "Válida · nueva", 4: "Válida · nueva"})
        self.assertEqual(set(esperados), {2, 3, 4})
        self.assertEqual(len(carga.hash_sha256), 64)
        self.assertTrue(carga.ruta_blob.startswith(f"cargas/{self.a.pk}/{carga.pk}"))

        respuesta = self.cliente.post(f"/carga/{carga.pk}/grabar/")
        self.assertRedirects(respuesta, "/calificaciones/")
        fijar_corredor(self.a)
        carga.refresh_from_db()
        self.assertEqual((carga.estado, carga.insertadas, carga.actualizadas), ("GRABADA", 3, 0))
        propias = Calificacion.objects.filter(corredor=self.a, origen="ARCHIVO")
        self.assertEqual(propias.count(), 3)
        vina = propias.get(evento__instrumento__codigo="VINA-VALLE")
        self.assertEqual((vina.factor_08, vina.factor_09, vina.factor_11),
                         (Decimal("0.5"), Decimal("0.3"), Decimal("0.2")))
        self.assertEqual(vina.descripcion, "Dividendo provisorio Viña")
        cfi = propias.get(evento__instrumento__codigo="CFI-INMOB-SUR")
        self.assertEqual((cfi.factor_08, cfi.factor_12), (Decimal("0.50025"), Decimal("0.49975")))
        self.assertEqual(RegistroLog.objects.filter(carga=carga, accion="INGRESO", forma="ARCHIVO").count(), 3)

        _, segunda = self.subir(archivo_csv("carga_valida_montos_nuam.csv"))
        self.assertEqual(resultados_obtenidos(segunda),
                         {2: "Válida · actualiza", 3: "Válida · actualiza", 4: "Válida · actualiza"})
        self.cliente.post(f"/carga/{segunda.pk}/grabar/")
        fijar_corredor(self.a)
        segunda.refresh_from_db()
        self.assertEqual((segunda.estado, segunda.insertadas, segunda.actualizadas), ("GRABADA", 0, 3))
        self.assertEqual(Calificacion.objects.filter(corredor=self.a).count(), 3)
        self.assertEqual(RegistroLog.objects.filter(carga=segunda, accion="ACTUALIZACION").count(), 3)

    def test_factores_validos_graban_2(self):
        _, carga = self.subir(archivo_csv("carga_valida_factores_nuam.csv"), tipo="FACTORES")
        self.assertEqual(resultados_obtenidos(carga), resultados_esperados("carga_valida_factores_nuam.csv"))
        self.cliente.post(f"/carga/{carga.pk}/grabar/")
        fijar_corredor(self.a)
        carga.refresh_from_db()
        self.assertEqual((carga.estado, carga.insertadas), ("GRABADA", 2))
        bolsa = Calificacion.objects.get(corredor__isnull=True, evento__instrumento__codigo="MINERA-NORTE")
        self.assertEqual(bolsa.factor_08, Decimal("0.61"))
        copia = Calificacion.objects.get(corredor=self.a, evento=bolsa.evento)
        self.assertEqual((copia.origen, copia.factor_08), ("ARCHIVO", Decimal("0.6")))

    def test_archivo_de_prueba_coincide_fila_por_fila_y_no_graba(self):
        _, carga = self.subir(archivo_csv("carga_masiva_prueba_nuam.csv"))
        self.assertEqual(carga.estado, "CON_ERRORES")
        esperados = resultados_esperados("carga_masiva_prueba_nuam.csv")
        self.assertEqual(len(esperados), 8)
        self.assertEqual(resultados_obtenidos(carga), esperados)
        respuesta = self.cliente.get(f"/carga/{carga.pk}/")
        self.assertContains(respuesta, "Mientras haya errores no se graba ninguna fila")
        self.assertContains(respuesta, "disabled")
        self.cliente.post(f"/carga/{carga.pk}/grabar/")
        fijar_corredor(self.a)
        self.assertFalse(Calificacion.objects.filter(corredor=self.a).exists())
        carga.refresh_from_db()
        self.assertEqual(carga.estado, "CON_ERRORES")

    def test_archivo_de_errores_coincide_fila_por_fila_y_no_graba(self):
        _, carga = self.subir(archivo_csv("carga_masiva_errores_nuam.csv"))
        self.assertEqual(carga.estado, "CON_ERRORES")
        esperados = resultados_esperados("carga_masiva_errores_nuam.csv")
        self.assertEqual(len(esperados), 16)
        self.assertEqual(resultados_obtenidos(carga), esperados)
        fijar_corredor(self.a)
        self.assertFalse(Calificacion.objects.filter(corredor=self.a).exists())

    def test_xlsx_renombrado_se_rechaza(self):
        memoria = io.BytesIO()
        with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as libro:
            libro.writestr("xl/workbook.xml", "<workbook>" + "x" * 500 + "</workbook>")
        respuesta, carga = self.subir(SimpleUploadedFile("planilla.csv", memoria.getvalue()))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, RECHAZO_CODIFICACION)
        self.assertEqual(carga.estado, "RECHAZADA")
        self.assertFalse(carga.filas.exists())

    def test_encabezado_distinto_o_sin_filas_se_rechaza(self):
        _, carga = self.subir(SimpleUploadedFile("coma.csv", (",".join(ENCABEZADO) + "\n").encode()))
        self.assertEqual(carga.estado, "RECHAZADA")
        respuesta, carga = self.subir(SimpleUploadedFile("vacio.csv", (";".join(ENCABEZADO) + "\n").encode()))
        self.assertContains(respuesta, RECHAZO_VACIO)
        respuesta, _ = self.subir(SimpleUploadedFile("otro.csv", b"a;b;c\n1;2;3\n"))
        self.assertContains(respuesta, RECHAZO_ENCABEZADO)

    def test_formula_en_la_descripcion_queda_neutralizada(self):
        lineas = (DATOS / "carga_masiva_prueba_nuam.csv").read_text(encoding="utf-8-sig").splitlines()
        contenido = "\n".join([lineas[0], lineas[7]]).encode()  # encabezado + fila 8 (=HYPERLINK)
        _, carga = self.subir(SimpleUploadedFile("formula.csv", contenido))
        self.assertEqual(carga.estado, "LISTA")
        self.cliente.post(f"/carga/{carga.pk}/grabar/")
        fijar_corredor(self.a)
        calificacion = Calificacion.objects.get(corredor=self.a, carga=carga)
        self.assertTrue(calificacion.descripcion.startswith("'=HYPERLINK("))

    def test_otro_corredor_no_ve_la_carga(self):
        _, carga = self.subir(archivo_csv("carga_valida_montos_nuam.csv"))
        cliente_b = cliente_con_sesion("op_b")
        self.assertEqual(cliente_b.get(f"/carga/{carga.pk}/").status_code, 403)
        self.assertEqual(cliente_b.post(f"/carga/{carga.pk}/grabar/").status_code, 403)
        fijar_corredor(self.a)
        carga.refresh_from_db()
        self.assertEqual(carga.estado, "LISTA")

    def test_solo_el_operador_carga(self):
        self.assertEqual(cliente_con_sesion("consultor_a").get("/carga/").status_code, 403)
        self.assertEqual(cliente_con_sesion("supervisor_a").get("/carga/").status_code, 403)

    def test_cancelar(self):
        _, carga = self.subir(archivo_csv("carga_valida_montos_nuam.csv"))
        self.cliente.post(f"/carga/{carga.pk}/cancelar/")
        fijar_corredor(self.a)
        carga.refresh_from_db()
        self.assertEqual(carga.estado, "CANCELADA")
        self.cliente.post(f"/carga/{carga.pk}/grabar/")
        fijar_corredor(self.a)
        self.assertFalse(Calificacion.objects.filter(corredor=self.a).exists())

    def test_plantilla_descargable(self):
        from django.contrib.staticfiles import finders
        self.assertIsNotNone(finders.find("datos/carga_valida_montos_nuam.csv"))
