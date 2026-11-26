from django.conf import settings
from django.test import Client, TestCase

from auditoria.models import RegistroLog
from calificaciones.tests.test_ingreso import MONTOS_HDU, datos_paso1, flujo_ingreso
from core.pruebas import cliente_con_sesion, corredor, fijar_corredor, usuario


class ConsultaLogTests(TestCase):
    def test_operador_recibe_403_en_el_log(self):
        self.assertEqual(cliente_con_sesion("alumno@inacap.cl").get("/auditoria/log/").status_code, 403)
        self.assertEqual(cliente_con_sesion("admin_nuam").get("/auditoria/log/").status_code, 403)

    def test_supervisor_ve_el_log_de_su_corredor_y_no_el_de_b(self):
        flujo_ingreso(cliente_con_sesion("alumno@inacap.cl"), paso1=datos_paso1(secuencia="16001"),
                      montos=MONTOS_HDU)
        flujo_ingreso(cliente_con_sesion("op_b"), paso1=datos_paso1(secuencia="16002"), montos=MONTOS_HDU)
        respuesta = cliente_con_sesion("supervisor_a").get("/auditoria/log/")
        self.assertContains(respuesta, "ACCIONES|EMPRESA-HDU|2025|16001")
        self.assertNotContains(respuesta, "ACCIONES|EMPRESA-HDU|2025|16002")
        self.assertContains(respuesta, "Ver antes y después")

    def test_filtros(self):
        flujo_ingreso(cliente_con_sesion("alumno@inacap.cl"), paso1=datos_paso1(secuencia="16003"),
                      montos=MONTOS_HDU)
        cliente = cliente_con_sesion("supervisor_a")
        respuesta = cliente.get("/auditoria/log/", {"accion": "ELIMINACION"})
        self.assertNotContains(respuesta, "16003")
        respuesta = cliente.get("/auditoria/log/", {"accion": "INGRESO",
                                                    "usuario": usuario("alumno@inacap.cl").pk})
        self.assertContains(respuesta, "16003")
        respuesta = cliente.get("/auditoria/log/", {"desde": "2099-01-01"})
        self.assertContains(respuesta, "No se encontraron registros")


class GestionUsuariosTests(TestCase):
    def bloquear(self, nombre):
        for _ in range(5):
            Client().post("/login/", {"nombre_usuario": nombre, "contrasena": "mala"})
        self.assertTrue(usuario(nombre).bloqueado)

    def test_administrador_reactiva_una_cuenta_bloqueada_y_luego_entra(self):
        self.bloquear("consultor_a")
        admin = cliente_con_sesion("admin_nuam")
        self.assertContains(admin.get("/usuarios/"), "Bloqueado")
        respuesta = admin.post(f"/usuarios/{usuario('consultor_a').pk}/reactivar/")
        self.assertRedirects(respuesta, "/usuarios/")
        self.assertEqual(usuario("consultor_a").intentos_fallidos, 0)
        cliente = Client()
        respuesta = cliente.post("/login/", {"nombre_usuario": "consultor_a", "contrasena": settings.SEED_PASSWORD})
        self.assertEqual(respuesta.status_code, 302)
        # La acción quedó en el log, sin corredor y con forma SISTEMA (solo la ve el dueño de la base).
        fijar_corredor(corredor("Corredor A"))
        self.assertFalse(RegistroLog.objects.filter(llave_registro="USUARIO|consultor_a").exists())

    def test_desactivar_y_activar(self):
        admin = cliente_con_sesion("admin_nuam")
        op_b = usuario("op_b")
        admin.post(f"/usuarios/{op_b.pk}/activo/")
        self.assertFalse(usuario("op_b").is_active)
        respuesta = Client().post("/login/", {"nombre_usuario": "op_b", "contrasena": settings.SEED_PASSWORD})
        self.assertContains(respuesta, "Usuario o contraseña incorrectos.")
        admin.post(f"/usuarios/{op_b.pk}/activo/")
        self.assertTrue(usuario("op_b").is_active)

    def test_solo_el_administrador_gestiona(self):
        for nombre in ("alumno@inacap.cl", "consultor_a", "supervisor_a"):
            self.assertEqual(cliente_con_sesion(nombre).get("/usuarios/").status_code, 403)
        respuesta = cliente_con_sesion("supervisor_a").post(f"/usuarios/{usuario('op_b').pk}/activo/")
        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(usuario("op_b").is_active)
