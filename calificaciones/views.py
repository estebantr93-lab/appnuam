from django.shortcuts import render

from core.permisos import CONSULTOR, OPERADOR, SUPERVISOR, rol_requerido


@rol_requerido(CONSULTOR, OPERADOR, SUPERVISOR)
def mantenedor(request):
    return render(request, "calificaciones/mantenedor.html", {})


@rol_requerido(OPERADOR)
def ingresar(request):
    return render(request, "calificaciones/mantenedor.html", {})
