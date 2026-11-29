import json

from django.conf import settings
from django.test import Client, TestCase

from auditoria.models import RegistroLog
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor

URL = "/cuenta/contrasena/"
NUEVA = "Calific4ciones2026"


class CambiarContrasenaTests(TestCase):
    def cambiar(self, cliente, actual, nueva, repetida=None):
        return cliente.post(URL, {"old_password": actual, "new_password1": nueva,
                                  "new_password2": nueva if repetida is None else repetida})

    def test_cambio_correcto_mantiene_la_sesion_y_queda_en_el_log_sin_la_clave(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        respuesta = self.cambiar(cliente, settings.SEED_PASSWORD, NUEVA)
        self.assertRedirects(respuesta, "/", fetch_redirect_response=False)
        self.assertEqual(cliente.get("/calificaciones/").status_code, 200)  # sigue con sesión
        respuesta = Client().post("/login/", {"nombre_usuario": "alumno@inacap.cl", "contrasena": settings.SEED_PASSWORD})
        self.assertContains(respuesta, "Usuario o contraseña incorrectos.")
        respuesta = Client().post("/login/", {"nombre_usuario": "alumno@inacap.cl", "contrasena": NUEVA})
        self.assertEqual(respuesta.status_code, 302)
        fijar_corredor(corredor("Corredor A"))
        entrada = RegistroLog.objects.get(llave_registro="USUARIO|alumno@inacap.cl")
        self.assertEqual(entrada.forma, "SISTEMA")
        self.assertNotIn(NUEVA, json.dumps(entrada.valor_nuevo))
        self.assertNotIn(settings.SEED_PASSWORD, json.dumps(entrada.valor_nuevo))

    def test_reglas_de_la_contrasena_nueva(self):
        cliente = cliente_con_sesion("consultor_a")
        casos = {
            "Corta12": "por lo menos 10",
            "1234567890123": "numérica",
            "solamenteletras": "letras y números",
            "password123": "común",
            "consultor_a123": "similar",
            settings.SEED_PASSWORD: "distinta de la actual",
        }
        for nueva, fragmento in casos.items():
            with self.subTest(nueva=nueva):
                respuesta = self.cambiar(cliente, settings.SEED_PASSWORD, nueva)
                self.assertEqual(respuesta.status_code, 200)
                errores = " ".join(respuesta.context["form"].errors.get("new_password1", [])).lower()
                self.assertIn(fragmento.lower(), errores)

    def test_contrasena_actual_incorrecta_o_repeticion_distinta(self):
        cliente = cliente_con_sesion("consultor_a")
        self.assertContains(self.cambiar(cliente, "mala", NUEVA), "La contraseña actual no es correcta.")
        self.assertContains(self.cambiar(cliente, settings.SEED_PASSWORD, NUEVA, "Otra4567890"),
                            "Las dos contraseñas nuevas no coinciden.")

    def test_todos_los_roles_pueden_cambiarla_y_requiere_sesion(self):
        for nombre in ("alumno@inacap.cl", "consultor_a", "supervisor_a", "op_b", "admin_nuam"):
            self.assertEqual(cliente_con_sesion(nombre).get(URL).status_code, 200)
        self.assertEqual(Client().get(URL).status_code, 302)

    def test_el_menu_de_la_cuenta_ofrece_cambiar_contrasena(self):
        self.assertContains(cliente_con_sesion("op_b").get("/calificaciones/"), 'href="/cuenta/contrasena/"')


class AvisoSesionTests(TestCase):
    def test_aviso_y_renovacion(self):
        cliente = cliente_con_sesion("alumno@inacap.cl")
        html = cliente.get("/calificaciones/").content.decode()
        self.assertIn('id="avisoSesion"', html)
        self.assertIn('data-duracion="900"', html)
        self.assertIn('data-aviso="120"', html)
        self.assertNotIn("La sesión se cierra tras 15 minutos", html)  # ya no es un texto fijo
        self.assertEqual(cliente.post("/cuenta/renovar-sesion/").status_code, 204)
        self.assertEqual(cliente.get("/cuenta/renovar-sesion/").status_code, 405)
        self.assertEqual(Client().post("/cuenta/renovar-sesion/").status_code, 302)

    def test_el_login_no_tiene_aviso_de_sesion(self):
        self.assertNotContains(Client().get("/login/"), 'id="avisoSesion"')


class UsuariosAgrupadosTests(TestCase):
    def test_usuarios_agrupados_por_corredor_sin_columna_repetida(self):
        html = cliente_con_sesion("admin_nuam").get("/usuarios/").content.decode()
        for grupo in ("Corredor A", "Corredor B", "Administración nuam"):
            self.assertIn(grupo, html)
        self.assertNotIn('<th scope="col">Corredor</th>', html)
        for columna in ("Usuario", "Rol", "Estado", "Acciones"):
            self.assertIn(f">{columna}</th>", html)
        self.assertLess(html.index("Corredor A"), html.index("Corredor B"))
        self.assertLess(html.index("Corredor B"), html.index("Administración nuam"))
