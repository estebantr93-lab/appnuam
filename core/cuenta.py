"""Cuenta del usuario: cambiar la contraseña y mantener viva la sesión desde el aviso de inactividad."""
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from auditoria.servicios import registrar


class CambioContrasenaForm(PasswordChangeForm):
    """Formulario de Django con textos en español; valida la contraseña actual y las reglas de settings."""

    error_messages = {
        **PasswordChangeForm.error_messages,
        "password_incorrect": "La contraseña actual no es correcta.",
        "password_mismatch": "Las dos contraseñas nuevas no coinciden.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Contraseña actual"
        self.fields["new_password1"].label = "Contraseña nueva"
        self.fields["new_password2"].label = "Repita la contraseña nueva"
        for campo in self.fields.values():
            campo.widget.attrs["class"] = "form-control"

    def validate_password_for_user(self, user, password_field_name="new_password2"):
        # Los errores de las reglas se muestran bajo «Contraseña nueva», no bajo la repetición.
        return super().validate_password_for_user(user, "new_password1")

    def clean(self):
        # Se compara con el texto enviado: si otra regla ya falló, el campo deja de estar en cleaned_data.
        actual = self.cleaned_data.get("old_password")
        nueva = self.data.get("new_password1")
        datos = super().clean()
        if actual and nueva and actual == nueva:
            self.add_error("new_password1", "La contraseña nueva debe ser distinta de la actual.")
        return datos


def cambiar_contrasena(request):
    form = CambioContrasenaForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            usuario = form.save()
            # Queda en el log sin la contraseña (registrar() además descarta cualquier clave «contrasena»).
            registrar(request, "MODIFICACION", "SISTEMA", f"USUARIO|{usuario.nombre_usuario}",
                      valor_nuevo={"cambio": "contraseña actualizada por el propio usuario"})
        update_session_auth_hash(request, usuario)  # no cierra la sesión actual
        messages.success(request, "Contraseña actualizada.")
        return redirect("core:inicio")
    return render(request, "core/cambiar_contrasena.html", {"form": form})


@require_POST
def renovar_sesion(request):
    """Lo llama el aviso «Seguir conectado»: cualquier solicitud renueva los 15 minutos de la sesión."""
    return HttpResponse(status=204)
