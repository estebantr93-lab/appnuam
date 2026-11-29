from django.conf import settings
from django.test import Client, TestCase

from auditoria.models import RegistroLog
from calificaciones.models import CalificacionVigente
from core.pruebas import cliente_con_sesion, corredor, crear_calificacion_manual, fijar_corredor, usuario


class LoginTests(TestCase):
    def test_login_correcto(self):
        cliente = Client()
        respuesta = cliente.post("/login/", {"nombre_usuario": "alumno@inacap.cl",
                                             "contrasena": settings.SEED_PASSWORD})
        self.assertRedirects(respuesta, "/", fetch_redirect_response=False)
        respuesta = cliente.get("/calificaciones/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(usuario("alumno@inacap.cl").intentos_fallidos, 0)

    def test_usuario_con_mayusculas_o_espacios_entra(self):
        respuesta = Client().post("/login/", {"nombre_usuario": "  Alumno@Inacap.cl ",
                                              "contrasena": settings.SEED_PASSWORD})
        self.assertEqual(respuesta.status_code, 302)

    def test_error_generico(self):
        respuesta = Client().post("/login/", {"nombre_usuario": "no_existe", "contrasena": "x"})
        self.assertContains(respuesta, "Usuario o contraseña incorrectos.")
        respuesta = Client().post("/login/", {"nombre_usuario": "consultor_a", "contrasena": "mala"})
        self.assertContains(respuesta, "Usuario o contraseña incorrectos.")

    def test_bloqueo_al_quinto_intento(self):
        cliente = Client()
        for _ in range(5):
            cliente.post("/login/", {"nombre_usuario": "consultor_a", "contrasena": "mala"})
        self.assertEqual(usuario("consultor_a").intentos_fallidos, 5)
        # Sexto intento, con la clave correcta: no entra.
        respuesta = cliente.post("/login/", {"nombre_usuario": "consultor_a",
                                             "contrasena": settings.SEED_PASSWORD})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "bloqueada")
        self.assertNotIn("_auth_user_id", cliente.session)

    def test_login_correcto_antes_del_quinto_reinicia_contador(self):
        cliente = Client()
        for _ in range(4):
            cliente.post("/login/", {"nombre_usuario": "consultor_a", "contrasena": "mala"})
        self.assertEqual(usuario("consultor_a").intentos_fallidos, 4)
        cliente.post("/login/", {"nombre_usuario": "consultor_a", "contrasena": settings.SEED_PASSWORD})
        self.assertEqual(usuario("consultor_a").intentos_fallidos, 0)

    def test_sin_sesion_redirige_al_login(self):
        for url in ("/", "/calificaciones/", "/carga/", "/auditoria/log/", "/usuarios/"):
            respuesta = Client().get(url)
            self.assertEqual(respuesta.status_code, 302, url)
            self.assertTrue(respuesta["Location"].startswith("/login/"), url)

    def test_logout_por_post(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        self.assertEqual(cliente.get("/logout/").status_code, 405)
        cliente.post("/logout/")
        self.assertEqual(cliente.get("/calificaciones/").status_code, 302)

    def test_sesion_de_15_minutos(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 900)
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)


class RolesTests(TestCase):
    def test_consultor_recibe_403_en_url_de_operador(self):
        cliente = cliente_con_sesion("consultor_a")
        respuesta = cliente.get("/calificaciones/ingresar/")
        self.assertEqual(respuesta.status_code, 403)
        fijar_corredor(corredor("Corredor A"))
        self.assertTrue(RegistroLog.objects.filter(
            accion="ACCESO_DENEGADO", usuario=usuario("consultor_a")).exists())

    def test_administrador_no_busca_calificaciones(self):
        cliente = cliente_con_sesion("admin_nuam")
        self.assertEqual(cliente.get("/calificaciones/").status_code, 403)


class RLSTests(TestCase):
    def test_corredor_b_no_ve_calificacion_manual_de_a(self):
        propia_a = crear_calificacion_manual(corredor("Corredor A"))
        fijar_corredor(corredor("Corredor A"))
        self.assertTrue(CalificacionVigente.objects.filter(pk=propia_a.pk).exists())
        fijar_corredor(corredor("Corredor B"))
        self.assertFalse(CalificacionVigente.objects.filter(pk=propia_a.pk).exists())
        # Las de la Bolsa sí las ve.
        self.assertTrue(CalificacionVigente.objects.filter(origen="BOLSA").exists())

    def test_sin_corredor_no_ve_calificaciones_de_corredores(self):
        crear_calificacion_manual(corredor("Corredor A"))
        fijar_corredor(None)
        self.assertFalse(CalificacionVigente.objects.filter(corredor__isnull=False).exists())
