"""Validador propio de contraseñas: además de las reglas de Django, exige letras y números."""
import re

from django.core.exceptions import ValidationError


class LetrasYNumerosValidator:
    def validate(self, password, user=None):
        if not re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]", password) or not re.search(r"\d", password):
            raise ValidationError("La contraseña debe tener letras y números.", code="sin_letras_y_numeros")

    def get_help_text(self):
        return "La contraseña debe tener letras y números."
