"""Login con bloqueo al quinto intento, cierre de sesión e inicio."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import make_password
from django.db.models import F
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm
from .models import Usuario
from .permisos import ADMINISTRADOR

MENSAJE_GENERICO = "Usuario o contraseña incorrectos."
MENSAJE_BLOQUEADA = ("La cuenta está bloqueada por intentos fallidos. "
                     "Solicite al administrador de nuam que la reactive.")


def _destino(request):
    siguiente = request.POST.get("next") or request.GET.get("next")
    if siguiente and url_has_allowed_host_and_scheme(siguiente, {request.get_host()}, request.is_secure()):
        return siguiente
    return reverse("core:inicio")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:inicio")

    form = LoginForm(request.POST or None)
    error = None
    if request.method == "POST" and form.is_valid():
        nombre = form.cleaned_data["nombre_usuario"]
        clave = form.cleaned_data["contrasena"]
        usuario = authenticate(request, username=nombre, password=clave)
        if usuario is not None:
            Usuario.objects.filter(pk=usuario.pk).update(intentos_fallidos=0)
            login(request, usuario)
            return redirect(_destino(request))

        error = MENSAJE_GENERICO
        registrado = Usuario.objects.filter(nombre_usuario=nombre).first()
        if registrado is None:
            make_password(clave)  # mismo costo que un usuario real: no revela si existe
        elif registrado.is_active:
            if registrado.bloqueado:
                if registrado.check_password(clave):
                    error = MENSAJE_BLOQUEADA
            else:
                Usuario.objects.filter(
                    pk=registrado.pk, intentos_fallidos__lt=settings.MAX_INTENTOS_FALLIDOS
                ).update(intentos_fallidos=F("intentos_fallidos") + 1)
    elif request.method == "POST":
        error = MENSAJE_GENERICO

    return render(request, "core/login.html", {
        "form": form,
        "error": error,
        "next": request.POST.get("next") or request.GET.get("next", ""),
    })


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "Sesión cerrada.")
    return redirect("core:login")


def inicio(request):
    if request.user.rol == ADMINISTRADOR:
        return redirect("core:usuarios")
    return redirect("calificaciones:mantenedor")


def usuarios(request):
    from django.http import HttpResponse
    return HttpResponse("Usuarios")
