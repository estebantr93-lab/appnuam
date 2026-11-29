"""Gestión de usuarios (solo ADMINISTRADOR): reactivar cuentas bloqueadas y activar o desactivar."""
from django.contrib import messages
from django.db import transaction
from django.db.models import F
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from auditoria.servicios import registrar

from .models import Usuario
from .permisos import ADMINISTRADOR, rol_requerido


def _estado(usuario):
    return {"activo": usuario.is_active, "intentos_fallidos": usuario.intentos_fallidos}


@rol_requerido(ADMINISTRADOR)
def lista(request):
    # Ordenados por corredor (los de nuam al final) para mostrarlos agrupados, sin repetir el corredor por fila.
    usuarios = Usuario.objects.select_related("corredor").order_by(
        F("corredor__nombre").asc(nulls_last=True), "rol", "nombre_usuario")
    return render(request, "core/usuarios.html", {"usuarios": usuarios})


@rol_requerido(ADMINISTRADOR)
@require_POST
def reactivar(request, pk):
    with transaction.atomic():
        usuario = Usuario.objects.select_for_update().filter(pk=pk).first()
        if usuario is None:
            messages.error(request, "El usuario no existe.")
            return redirect("core:usuarios")
        anterior = _estado(usuario)
        usuario.intentos_fallidos = 0
        usuario.bloqueado_hasta = None
        usuario.save(update_fields=["intentos_fallidos", "bloqueado_hasta"])
        registrar(request, "MODIFICACION", "SISTEMA", f"USUARIO|{usuario.nombre_usuario}",
                  valor_anterior=anterior, valor_nuevo=_estado(usuario))
    messages.success(request, f"Cuenta {usuario.nombre_usuario} reactivada.")
    return redirect("core:usuarios")


@rol_requerido(ADMINISTRADOR)
@require_POST
def cambiar_activo(request, pk):
    if pk == request.user.pk:
        messages.error(request, "No puede desactivar su propia cuenta.")
        return redirect("core:usuarios")
    with transaction.atomic():
        usuario = Usuario.objects.select_for_update().filter(pk=pk).first()
        if usuario is None:
            messages.error(request, "El usuario no existe.")
            return redirect("core:usuarios")
        anterior = _estado(usuario)
        usuario.is_active = not usuario.is_active
        usuario.save(update_fields=["is_active"])
        registrar(request, "MODIFICACION", "SISTEMA", f"USUARIO|{usuario.nombre_usuario}",
                  valor_anterior=anterior, valor_nuevo=_estado(usuario))
    estado = "activada" if usuario.is_active else "desactivada"
    messages.success(request, f"Cuenta {usuario.nombre_usuario} {estado}.")
    return redirect("core:usuarios")
