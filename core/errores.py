"""Errores: el usuario ve una página genérica con un código de incidente; la traza completa queda
solo en logs/app.log (con ese mismo código), nunca en pantalla."""
import logging
import secrets

from django.shortcuts import render

logger = logging.getLogger("nuam")


def codigo_incidente():
    return secrets.token_hex(4).upper()


class IncidenteMiddleware:
    """Registra la traza de cualquier excepción no controlada con un código de incidente."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        request.codigo_incidente = codigo_incidente()
        usuario = getattr(request, "user", None)
        logger.error(
            "Incidente %s en %s %s (usuario id=%s)",
            request.codigo_incidente, request.method, request.path,
            getattr(usuario, "pk", None), exc_info=exception,
        )
        return None  # Django sigue con handler500


def error_403(request, exception=None):
    return render(request, "403.html", status=403)


def error_404(request, exception=None):
    return render(request, "404.html", status=404)


def error_500(request):
    codigo = getattr(request, "codigo_incidente", None) or codigo_incidente()
    return render(request, "500.html", {"codigo_incidente": codigo}, status=500)


def error_csrf(request, reason=""):
    """El formulario venció (pestaña abierta mucho rato o sesión iniciada en otra pestaña)."""
    return render(request, "403_csrf.html", status=403)
