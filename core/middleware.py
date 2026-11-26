"""Middleware de seguridad: corredor para RLS y sesión obligatoria."""
from django.conf import settings
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.db import connection
from django.urls import reverse

RUTAS_PUBLICAS = ("/login/", "/static/")


def fijar_corredor_rls(valor):
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.corredor_id', %s, false)", [valor])


class CorredorRLSMiddleware:
    """Fija app.corredor_id antes de la vista y lo limpia al final.

    Las políticas RLS de PostgreSQL usan esa variable para mostrar a cada corredor solo lo suyo
    (más lo de la Bolsa). Para el Administrador de nuam queda vacía.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            return self.get_response(request)
        corredor_id = request.user.corredor_id
        fijar_corredor_rls("" if corredor_id is None else str(corredor_id))
        try:
            return self.get_response(request)
        finally:
            fijar_corredor_rls("")


class LoginObligatorioMiddleware:
    """Toda URL interna exige sesión."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        publicas = RUTAS_PUBLICAS + ("/" + settings.STATIC_URL.lstrip("/"),)
        if not request.user.is_authenticated and not request.path.startswith(publicas):
            if request.path == "/":
                return redirect(reverse(settings.LOGIN_URL))
            return redirect_to_login(request.get_full_path())
        return self.get_response(request)
