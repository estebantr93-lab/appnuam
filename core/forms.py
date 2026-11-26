from django import forms


class LoginForm(forms.Form):
    nombre_usuario = forms.CharField(label="Usuario (correo institucional)", max_length=50)
    contrasena = forms.CharField(label="Contraseña", max_length=128, strip=False,
                                 widget=forms.PasswordInput)

    def clean_nombre_usuario(self):
        return self.cleaned_data["nombre_usuario"].strip()
