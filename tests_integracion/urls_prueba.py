"""URLs de la aplicación más una vista que falla a propósito, para probar el error 500."""
from django.urls import path

from config.urls import urlpatterns as urls_aplicacion


def vista_que_falla(request):
    raise RuntimeError("detalle interno que el usuario no debe ver")


urlpatterns = urls_aplicacion + [path("prueba-error-500/", vista_que_falla)]

handler403 = "core.errores.error_403"
handler404 = "core.errores.error_404"
handler500 = "core.errores.error_500"
