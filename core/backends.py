from django.contrib.auth.backends import ModelBackend


class BackendNuam(ModelBackend):
    """Autenticación de Django que además rechaza las cuentas bloqueadas."""

    def user_can_authenticate(self, user):
        return super().user_can_authenticate(user) and not user.bloqueado
