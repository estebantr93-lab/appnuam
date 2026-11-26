"""Páginas de error genéricas: sin trazas para el usuario; el detalle va a logs/app.log."""
import logging
import secrets

from django.shortcuts import render

logger = logging.getLogger("nuam")


def codigo_incidente():
    return secrets.token_hex(4).upper()


def error_403(request, exception=None):
    return render(request, "403.html", status=403)


def error_404(request, exception=None):
    return render(request, "404.html", status=404)


def error_500(request):
    codigo = codigo_incidente()
    logger.error("Incidente %s en %s %s", codigo, request.method, request.path)
    return render(request, "500.html", {"codigo_incidente": codigo}, status=500)
