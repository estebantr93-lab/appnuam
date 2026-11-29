"""Control de acceso por rol (sección 2.5 del informe) y corredor de la sesión."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render

CONSULTOR = "CONSULTOR"
OPERADOR = "OPERADOR"
SUPERVISOR = "SUPERVISOR"
ADMINISTRADOR = "ADMINISTRADOR"
ROLES_BUSQUEDA = (CONSULTOR, OPERADOR, SUPERVISOR)


def corredor_de(request):
    """El corredor sale siempre de la sesión, nunca del formulario ni de la URL."""
    if not request.user.is_authenticated:
        return None
    return request.user.corredor


def denegar(request, llave="", forma="SISTEMA"):
    """403 genérico y entrada ACCESO_DENEGADO en el log."""
    from auditoria.servicios import registrar

    registrar(request, "ACCESO_DENEGADO", forma, llave or f"URL|{request.path}")
    return render(request, "403.html", status=403)


def rol_requerido(*roles):
    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.rol not in roles:
                return denegar(request)
            return vista(request, *args, **kwargs)

        envoltura.roles_permitidos = roles  # lo usa el login para no redirigir a una página prohibida
        return envoltura

    return decorador
