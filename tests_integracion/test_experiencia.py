"""Mejoras de experiencia de usuario (UX-01 a UX-09 de docs/matriz_pruebas.md)."""
import csv
import io
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from auditoria.views import comparar
from calificaciones.models import Calificacion
from calificaciones.tests.test_ingreso import MONTOS_HDU, PASO1, datos_paso1, flujo_ingreso
from calificaciones.tests.test_modificar_eliminar import grabar_modificacion
from carga_masiva.models import CargaMasiva
from carga_masiva.validacion import ENCABEZADO
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="nuam_ux_")


def leer_csv(respuesta):
    texto = respuesta.content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(texto), delimiter=";"))


class GrillaTests(TestCase):
    def setUp(self):
        self.consultor = cliente_con_sesion("consultor_a")

    def test_UX_01_selector_de_columnas(self):
        r = self.consultor.get("/calificaciones/")  # por defecto: solo columnas con valor
        columnas = r.context["columnas"]
        self.assertIn(8, columnas)
        self.assertNotIn(37, columnas)
        self.assertEqual(self.consultor.get("/calificaciones/", {"columnas": "8-19"}).context["columnas"], list(range(8, 20)))
        self.assertEqual(self.consultor.get("/calificaciones/", {"columnas": "todas"}).context["columnas"], list(range(8, 38)))
        self.assertEqual(self.consultor.get("/calificaciones/", {"columnas": "<script>"}).context["modo_columnas"], "valor")

    def test_UX_01b_ver_detalle(self):
        fijar_corredor(corredor("Corredor A"))
        bolsa = Calificacion.objects.get(corredor__isnull=True, evento__instrumento__codigo="EMPRESA-HDU")
        r = self.consultor.get(f"/calificaciones/{bolsa.pk}/")
        self.assertContains(r, "Columna 37")
        self.assertContains(r, "192.770.580")
        self.assertContains(r, "0,52277431")
        self.assertContains(self.consultor.get("/calificaciones/"), f'href="/calificaciones/{bolsa.pk}/"')

    def test_UX_01c_detalle_de_otro_corredor_da_403(self):
        flujo_ingreso(cliente_con_sesion("alumno@inacap.cl"), paso1=datos_paso1(secuencia="80001"), montos=MONTOS_HDU)
        fijar_corredor(corredor("Corredor A"))
        propia = Calificacion.objects.get(corredor=corredor("Corredor A"))
        self.assertEqual(cliente_con_sesion("op_b").get(f"/calificaciones/{propia.pk}/").status_code, 403)

    def test_UX_08_orden_por_columna(self):
        r = self.consultor.get("/calificaciones/", {"orden": "instrumento"})
        codigos = [cal.evento.instrumento.codigo for cal, _ in r.context["filas"]]
        self.assertEqual(codigos, sorted(codigos))
        r = self.consultor.get("/calificaciones/", {"orden": "-secuencia"})
        secuencias = [cal.evento.secuencia_evento for cal, _ in r.context["filas"]]
        self.assertEqual(secuencias, sorted(secuencias, reverse=True))
        self.assertContains(r, 'aria-sort="descending"')
        r = self.consultor.get("/calificaciones/", {"orden": "id; DROP TABLE calificacion"})
        self.assertEqual(r.status_code, 200)  # orden no permitido: se usa el de siempre

    def test_UX_08b_sugerencias_y_exportar(self):
        r = self.consultor.get("/calificaciones/")
        self.assertContains(r, '<datalist id="listaInstrumentos">')
        self.assertContains(r, '<option value="MINERA-NORTE">')
        filas = leer_csv(self.consultor.get("/calificaciones/exportar.csv", {"mercado": "ACCIONES"}))
        self.assertEqual(filas[0][:3], ["ejercicio", "mercado", "instrumento"])
        self.assertEqual(len(filas[0]), 38)
        self.assertTrue(all(f[1] == "ACN" for f in filas[1:]))
        hdu = next(f for f in filas if f[2] == "EMPRESA-HDU")
        self.assertEqual(hdu[8], "0,52277431")

    def test_UX_08c_exportar_respeta_el_corredor_y_neutraliza_formulas(self):
        operador = cliente_con_sesion("alumno@inacap.cl")
        flujo_ingreso(operador, paso1=datos_paso1(secuencia="80002", descripcion="=SUMA(A1)"), factores={8: "1"})
        filas_a = leer_csv(cliente_con_sesion("consultor_a").get("/calificaciones/exportar.csv"))
        self.assertTrue(any(f[3] == "80002" and f[7] == "'=SUMA(A1)" for f in filas_a))
        filas_b = leer_csv(cliente_con_sesion("op_b").get("/calificaciones/exportar.csv"))
        self.assertFalse(any(f[3] == "80002" for f in filas_b))
        self.assertEqual(cliente_con_sesion("admin_nuam").get("/calificaciones/exportar.csv").status_code, 403)

    def test_UX_09_ayuda_de_la_grilla(self):
        r = self.consultor.get("/calificaciones/")
        self.assertContains(r, 'id="ayudaGrilla"')
        self.assertContains(r, "Cómo leer la grilla")


class IngresoTests(TestCase):
    def setUp(self):
        self.operador = cliente_con_sesion("alumno@inacap.cl")

    def test_UX_05_fecha_en_formato_chileno(self):
        r = flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="81001", fecha_pago="15-05-2025"), factores={8: "1"})
        self.assertRedirects(r, "/calificaciones/")
        fijar_corredor(corredor("Corredor A"))
        self.assertEqual(str(Calificacion.objects.get(evento__secuencia_evento=81001).fecha_pago), "2025-05-15")
        self.operador.get("/calificaciones/ingresar/")
        r = self.operador.post(PASO1, datos_paso1(fecha_pago="31-02-2025"))
        self.assertContains(r, "Ingrese una fecha válida en formato DD-MM-AAAA.")
        self.operador.post(PASO1, datos_paso1(secuencia="81002", fecha_pago="15-05-2025"))
        self.assertContains(self.operador.get(PASO1), 'value="15-05-2025"')  # al volver se ve igual

    def test_UX_06_paso_2_trae_el_calculo_en_pantalla(self):
        self.operador.get("/calificaciones/ingresar/")
        self.operador.post(PASO1, datos_paso1(secuencia="81003"))
        r = self.operador.get("/calificaciones/ingreso/paso-2/")
        self.assertContains(r, 'data-columna="8"')
        self.assertContains(r, 'data-factor="8"')
        self.assertContains(r, "js/paso2.js")
        self.assertContains(r, "pegar una fila copiada desde Excel en cualquier columna")

    def test_UX_07_duplicado_ofrece_modificar_la_existente(self):
        flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="81004"), montos=MONTOS_HDU)
        fijar_corredor(corredor("Corredor A"))
        existente = Calificacion.objects.get(evento__secuencia_evento=81004, corredor=corredor("Corredor A"))
        self.operador.get("/calificaciones/ingresar/")
        r = self.operador.post(PASO1, datos_paso1(secuencia="81004"))
        self.assertContains(r, f'href="/calificaciones/{existente.pk}/modificar/"')
        self.assertContains(r, "Modificar la existente")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class CargaTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def subir(self, filas):
        contenido = ";".join(ENCABEZADO) + "\n" + "\n".join(filas) + "\n"
        self.operador = cliente_con_sesion("alumno@inacap.cl")
        self.operador.post("/carga/", {"tipo": "MONTOS", "archivo": SimpleUploadedFile("c.csv", contenido.encode())})
        fijar_corredor(corredor("Corredor A"))
        return CargaMasiva.objects.order_by("-id").first()

    def test_UX_02_solo_errores_paginacion_y_descarga(self):
        ceros = ";".join(["0"] * 29)
        validas = [f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;{82001 + i};1;0;Fila;100;{ceros}" for i in range(150)]
        errores = [f"MONTOS;2025;ACN;MINERA-SUR;15-05-2025;{83001 + i};1;0;=CMD();100;{ceros}" for i in range(3)]
        carga = self.subir(validas + errores)
        r = self.operador.get(f"/carga/{carga.pk}/")
        self.assertEqual(len(r.context["filas"]), 100)  # 100 por página
        self.assertContains(r, "Filas 1 a 100 de 153")
        self.assertFalse(r.context["filas"][0].valida)  # errores primero
        r = self.operador.get(f"/carga/{carga.pk}/", {"ver": "errores"})
        self.assertEqual(len(r.context["filas"]), 3)
        self.assertTrue(all(not f.valida for f in r.context["filas"]))
        filas = leer_csv(self.operador.get(f"/carga/{carga.pk}/errores.csv"))
        self.assertEqual(filas[0], ["fila", "instrumento", "secuencia", "motivo"])
        self.assertEqual(len(filas), 4)
        self.assertEqual(filas[1][3], "instrumento: MINERA-SUR no existe en el mercado ACN")
        self.assertEqual(cliente_con_sesion("op_b").get(f"/carga/{carga.pk}/errores.csv").status_code, 403)

    def test_UX_03_indicador_de_procesando(self):
        carga = self.subir([f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;84001;1;0;;100;{';'.join(['0'] * 29)}"])
        r = self.operador.get(f"/carga/{carga.pk}/")
        self.assertContains(r, "data-procesando=")
        self.assertContains(r, "js/procesando.js")
        self.assertContains(self.operador.get("/carga/"), "data-procesando=")


class LogTests(TestCase):
    def test_UX_04_comparacion_legible(self):
        filas = comparar({"factor_08": "0.50000000", "factor_09": "0.50000000", "descripcion": "A"},
                         {"factor_08": "0.60000000", "factor_09": "0.50000000", "descripcion": "B"})
        cambios = [f for f in filas if f["cambio"]]
        self.assertEqual([c["campo"] for c in cambios], ["Descripción", "Factor 8"])
        self.assertEqual((cambios[1]["antes"], cambios[1]["despues"]), ("0,50000000", "0,60000000"))
        solo_ingreso = comparar(None, {"factor_08": "1.00000000", "factor_09": "0.00000000"})
        self.assertEqual([f["campo"] for f in solo_ingreso], ["Factor 8"])  # sin los factores en cero

    def test_UX_04b_log_muestra_solo_lo_que_cambio(self):
        operador = cliente_con_sesion("alumno@inacap.cl")
        flujo_ingreso(operador, paso1=datos_paso1(secuencia="85001"), montos=MONTOS_HDU)
        fijar_corredor(corredor("Corredor A"))
        cal = Calificacion.objects.get(evento__secuencia_evento=85001)
        grabar_modificacion(operador, cal.pk, paso1={"descripcion": "Cambiada"})
        r = cliente_con_sesion("supervisor_a").get("/auditoria/log/", {"accion": "MODIFICACION"})
        self.assertContains(r, "Ver cambios (1)")
        self.assertContains(r, '<th scope="row" class="fw-medium">Descripción</th>')
        self.assertNotContains(r, "&quot;factor_08&quot;")  # ya no se muestra JSON crudo

    def test_UX_05b_filtros_del_log_en_formato_chileno(self):
        supervisor = cliente_con_sesion("supervisor_a")
        r = supervisor.get("/auditoria/log/", {"desde": "01-01-2020", "hasta": "31-12-2099"})
        self.assertTrue(r.context["filtros"].is_valid())
        r = supervisor.get("/auditoria/log/", {"desde": "2020/01/01"})
        self.assertContains(r, "Use el formato DD-MM-AAAA.")
