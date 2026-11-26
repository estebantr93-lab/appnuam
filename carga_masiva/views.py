from django.http import HttpResponse

from core.permisos import OPERADOR, rol_requerido


@rol_requerido(OPERADOR)
def subir(request):
    return HttpResponse("Carga masiva")
