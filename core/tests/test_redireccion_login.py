from django.conf import settings
from django.test import Client, TestCase


class RedireccionDespuesDelLoginTests(TestCase):
    def entrar(self, usuario, siguiente):
        return Client().post("/login/", {"nombre_usuario": usuario, "contrasena": settings.SEED_PASSWORD,
                                         "next": siguiente}, follow=True)

    def test_admin_con_next_a_una_pantalla_de_operador_va_a_su_menu(self):
        respuesta = self.entrar("admin_nuam", "/calificaciones/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.redirect_chain[-1][0], "/usuarios/")

    def test_consultor_con_next_a_carga_masiva_va_a_su_menu(self):
        respuesta = self.entrar("consultor_a", "/carga/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.redirect_chain[-1][0], "/calificaciones/")

    def test_next_permitido_se_respeta(self):
        respuesta = self.entrar("supervisor_a", "/auditoria/log/")
        self.assertEqual(respuesta.redirect_chain[0][0], "/auditoria/log/")

    def test_next_externo_se_ignora(self):
        respuesta = self.entrar("alumno@inacap.cl", "https://sitio-malicioso.example/")
        self.assertEqual(respuesta.redirect_chain[-1][0], "/calificaciones/")


class FormularioVencidoTests(TestCase):
    def test_login_con_token_vencido_muestra_mensaje_claro(self):
        cliente = Client(enforce_csrf_checks=True)
        respuesta = cliente.post("/login/", {"nombre_usuario": "admin_nuam", "contrasena": settings.SEED_PASSWORD})
        self.assertEqual(respuesta.status_code, 403)
        self.assertContains(respuesta, "La página venció", status_code=403)
        self.assertContains(respuesta, "Volver a iniciar sesión", status_code=403)
