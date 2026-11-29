"""Validación de entradas: caracteres especiales, inyección, scripts y formatos que no deben pasar.

IDs PS-06 a PS-10 de docs/matriz_pruebas.md.
"""
import shutil
import tempfile

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings

from calificaciones.models import Calificacion, Instrumento
from calificaciones.tests.test_ingreso import PASO1, datos_paso1, flujo_ingreso
from carga_masiva.models import CargaMasiva
from carga_masiva.validacion import ENCABEZADO
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor, usuario

MEDIA_TEMPORAL = tempfile.mkdtemp(prefix="nuam_entradas_")
CERO = ";".join(["0"] * 29)

USUARIOS_INVALIDOS = [
    "' OR '1'='1",
    "admin_nuam'--",
    "alumno@inacap.cl; DROP TABLE usuario",
    "<script>alert(1)</script>",
    "alumno inacap",
    "",
    "   ",
    "a" * 51,
    "ñandú@inacap.cl",
    "alumno@inacap.cl\x00",
]


class LoginEntradasTests(TestCase):
    def test_PS_06_usuarios_con_caracteres_no_permitidos_no_entran(self):
        for nombre in USUARIOS_INVALIDOS:
            with self.subTest(nombre=nombre):
                respuesta = Client().post("/login/", {"nombre_usuario": nombre,
                                                      "contrasena": settings.SEED_PASSWORD})
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "Usuario o contraseña incorrectos.")
                self.assertNotContains(respuesta, "<script>alert(1)</script>")  # se muestra escapado
        # Los intentos con usuarios inválidos no bloquean cuentas reales.
        self.assertEqual(usuario("admin_nuam").intentos_fallidos, 0)
        self.assertEqual(usuario("alumno@inacap.cl").intentos_fallidos, 0)

    def test_PS_06b_contrasena_con_inyeccion_no_entra_y_cuenta_como_intento(self):
        for clave in ("' OR '1'='1", "x' OR 1=1 --", "<script>", "\x00"):
            respuesta = Client().post("/login/", {"nombre_usuario": "consultor_a", "contrasena": clave})
            self.assertContains(respuesta, "Usuario o contraseña incorrectos.")
        # La contraseña con carácter nulo la rechaza el formulario antes de compararla: no suma intento.
        self.assertEqual(usuario("consultor_a").intentos_fallidos, 3)


class IngresoEntradasTests(TestCase):
    def setUp(self):
        self.operador = cliente_con_sesion("alumno@inacap.cl")
        self.operador.get("/calificaciones/ingresar/")

    def test_PS_07_ingreso_manual_rechaza_entradas_no_validas(self):
        casos = {
            "instrumento": ["<script>", "EMPRESA HDU", "X' OR '1'='1", "../ETC", "ÑANDÚ", "A" * 51],
            "secuencia": ["abc", "1e5", "-10001", "10001.5", "10000"],
            "ejercicio": ["20a5", "1899", "10000", "' OR 1=1"],
            "numero_dividendo": ["0", "-1", "uno"],
            "valor_historico": ["-1", "abc", "1,123456789"],
            "fecha_pago": ["31-02-2025", "2025-13-01", "hoy"],
            "descripcion": ["linea1\nlinea2", "tab\tdentro", "nulo\x00", "D" * 201],
            "mercado": ["BONOS", "ACCIONES' OR '1'='1"],
        }
        for campo, valores in casos.items():
            for valor in valores:
                with self.subTest(campo=campo, valor=valor):
                    respuesta = self.operador.post(PASO1, datos_paso1(**{campo: valor}))
                    self.assertEqual(respuesta.status_code, 200, "no debió pasar al paso 2")
                    self.assertIn(campo, respuesta.context["form"].errors)

    def test_PS_07b_montos_y_factores_no_validos(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        for monto in ("abc", "-5", "1,234", "1e3", "NaN", "Infinity", "<b>1</b>"):
            with self.subTest(monto=monto):
                respuesta = flujo_ingreso(cliente, paso1=datos_paso1(secuencia="60001"), montos={8: monto})
                self.assertEqual(respuesta.status_code, 200)
                self.assertTrue(respuesta.context["form"].errors)
        for factor in ("1.5", "-0.1", "0.123456789", "abc", "1e-1"):
            with self.subTest(factor=factor):
                respuesta = flujo_ingreso(cliente, paso1=datos_paso1(secuencia="60002"), factores={8: factor})
                self.assertEqual(respuesta.status_code, 200)
        fijar_corredor(corredor("Corredor A"))
        self.assertFalse(Calificacion.objects.filter(corredor=corredor("Corredor A")).exists())

    def test_PS_08_html_en_la_descripcion_se_muestra_como_texto(self):
        flujo_ingreso(self.operador, paso1=datos_paso1(secuencia="60003", descripcion="<b>negrita</b><img src=x>"),
                      factores={8: "1"})
        respuesta = self.operador.get("/calificaciones/", {"instrumento": "EMPRESA-HDU"})
        self.assertContains(respuesta, "&lt;b&gt;negrita&lt;/b&gt;&lt;img src=x&gt;")
        self.assertNotContains(respuesta, "<img src=x>")

    def test_PS_08b_filtro_de_instrumento_con_caracteres_no_validos(self):
        respuesta = self.operador.get("/calificaciones/", {"instrumento": "' OR '1'='1"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "No se encontraron registros")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class CargaEntradasTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def subir(self, filas):
        contenido = ";".join(ENCABEZADO) + "\n" + "\n".join(filas) + "\n"
        cliente = cliente_con_sesion("alumno@inacap.cl")
        cliente.post("/carga/", {"tipo": "MONTOS", "archivo": SimpleUploadedFile("e.csv", contenido.encode())})
        fijar_corredor(corredor("Corredor A"))
        return {f.numero_fila: f for f in CargaMasiva.objects.order_by("-id").first().filas.all()}

    def test_PS_09_carga_masiva_rechaza_caracteres_no_permitidos(self):
        filas = self.subir([
            f"MONTOS;2025;ACN;<script>;15-05-2025;61001;1;0;;100;{CERO}",
            f"MONTOS;2025;ACN;X' OR '1'='1' --;15-05-2025;61002;1;0;;100;{CERO}",
            f"MONTOS;2025;ACN;EMPRESA HDU;15-05-2025;61003;1;0;;100;{CERO}",
            f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;61004;1;0;con\ttabulador;100;{CERO}",
            f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;61005;1;0;;1e3;{CERO}",
            f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;61006;1;0;;<b>9</b>;{CERO}",
            f"MONTOS;20 25;ACN;RETAIL-SUR;15-05-2025;61007;1;0;;100;{CERO}",
            f"MONTOS;2025;acn;RETAIL-SUR;15-05-2025;61008;1;0;;100;{CERO}",
            f"MONTOS;2025;ACN;RETAIL-SUR;15/05/2025;61009;1;0;;100;{CERO}",
            f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;6100A;1;0;;100;{CERO}",
            f"MONTOS;2025;ACN;RETAIL-SUR;15-05-2025;61010;1;0;<b>ok</b> Ñandú €;100;{CERO}",
        ])
        esperados = {
            2: "instrumento: use solo letras, números, punto, guion o guion bajo",
            3: "instrumento: use solo letras, números, punto, guion o guion bajo",
            4: "instrumento: use solo letras, números, punto, guion o guion bajo",
            5: "descripcion: contiene caracteres no permitidos",
            6: "c8: no es un número",
            7: "c8: no es un número",
            8: "ejercicio: debe tener 4 dígitos",
            9: "mercado: debe ser ACN, CFI o FM",
            10: "fecha_pago: no es una fecha válida en formato DD-MM-AAAA",
            11: "secuencia: debe ser un entero mayor a 10.000",
        }
        for numero, motivo in esperados.items():
            with self.subTest(fila=numero):
                self.assertFalse(filas[numero].valida)
                self.assertEqual(filas[numero].motivo_error, motivo)
        # Texto con acentos, símbolos y HTML en la descripción es válido: se guarda como texto.
        self.assertTrue(filas[12].valida)
        self.assertFalse(Instrumento.objects.filter(codigo__contains="<").exists())

    def test_PS_10_el_corredor_del_archivo_se_ignora(self):
        # No hay columna de corredor: el corredor sale siempre de la sesión.
        self.assertNotIn("corredor", ENCABEZADO)
        self.assertNotIn("corredor_id", ENCABEZADO)


class UsuariosEntradasTests(TestCase):
    def test_PS_10b_gestion_de_usuarios_solo_acepta_ids_numericos_por_post(self):
        admin = cliente_con_sesion("admin_nuam")
        for url in ("/usuarios/abc/reactivar/", "/usuarios/1%20OR%201=1/activo/", "/usuarios/-1/activo/"):
            with self.subTest(url=url):
                self.assertEqual(admin.post(url).status_code, 404)
        op_b = usuario("op_b")
        self.assertEqual(admin.get(f"/usuarios/{op_b.pk}/activo/").status_code, 405)
        respuesta = admin.post("/usuarios/999999/activo/")
        self.assertRedirects(respuesta, "/usuarios/")
        self.assertTrue(usuario("op_b").is_active)
