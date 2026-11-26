from django.http import HttpResponse

from core.permisos import SUPERVISOR, rol_requerido


@rol_requerido(SUPERVISOR)
def log(request):
    return HttpResponse("Log")
