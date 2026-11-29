from django.conf import settings


def sesion(request):
    """Duración de la sesión y anticipación del aviso de cierre, para el aviso en pantalla."""
    return {"duracion_sesion": settings.SESSION_COOKIE_AGE, "aviso_sesion": settings.AVISO_SESION_SEGUNDOS}
