import re

from django import forms
from django.core.exceptions import ValidationError

# Usuarios: correo o nombre corto, sin espacios ni símbolos fuera de @ . _ -
PATRON_USUARIO = re.compile(r"[a-z0-9][a-z0-9@._\-]{0,49}")


class LoginForm(forms.Form):
    nombre_usuario = forms.CharField(label="Usuario (correo institucional)", max_length=50)
    # La contraseña admite cualquier carácter (se compara contra su hash, nunca se usa en una consulta).
    contrasena = forms.CharField(label="Contraseña", max_length=128, strip=False,
                                 widget=forms.PasswordInput)

    def clean_nombre_usuario(self):
        # Los usuarios se guardan en minúsculas; el teclado del celular suele poner la primera en mayúscula.
        nombre = self.cleaned_data["nombre_usuario"].strip().lower()
        if not PATRON_USUARIO.fullmatch(nombre):
            raise ValidationError("Usuario no válido.")  # la vista muestra el mensaje genérico
        return nombre
