"""Carga masiva (HU-06): subir, vista previa, grabar y cancelar. Solo OPERADOR."""
from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.permisos import OPERADOR, corredor_de, denegar, rol_requerido

from . import servicios
from .models import CargaMasiva

MENSAJE_TODO_O_NADA = "Mientras haya errores no se graba ninguna fila"


class SubirForm(forms.Form):
    tipo = forms.ChoiceField(label="Tipo de carga", choices=CargaMasiva.TIPOS, initial=CargaMasiva.MONTOS,
                             widget=forms.RadioSelect)
    archivo = forms.FileField(label="Archivo CSV (máximo 10 MB)")


def _carga_del_corredor(request, pk):
    return CargaMasiva.objects.filter(pk=pk, corredor=corredor_de(request)).first()


@rol_requerido(OPERADOR)
def subir(request):
    corredor = corredor_de(request)
    form = SubirForm(request.POST or None, request.FILES or None)
    rechazo = None
    if request.method == "POST" and form.is_valid():
        carga, rechazo = servicios.subir_y_validar(
            request, corredor, form.cleaned_data["tipo"], form.cleaned_data["archivo"])
        if rechazo is None:
            return redirect("carga_masiva:vista_previa", pk=carga.pk)
    recientes = CargaMasiva.objects.filter(corredor=corredor).select_related("usuario")[:10]
    return render(request, "carga_masiva/subir.html", {
        "form": form, "rechazo": rechazo, "recientes": recientes,
    })


@rol_requerido(OPERADOR)
def vista_previa(request, pk):
    carga = _carga_del_corredor(request, pk)
    if carga is None:
        return denegar(request, llave=f"carga id={pk}", forma="ARCHIVO")
    filas = list(carga.filas.all())
    filas.sort(key=lambda f: (f.valida, f.numero_fila))  # errores primero
    validas = [f for f in filas if f.valida]
    return render(request, "carga_masiva/vista_previa.html", {
        "carga": carga,
        "filas": filas,
        "leidas": len(filas),
        "validas": len(validas),
        "nuevas": sum(1 for f in validas if f.datos.get("calculo", {}).get("accion") == "nueva"),
        "actualizan": sum(1 for f in validas if f.datos.get("calculo", {}).get("accion") == "actualiza"),
        "con_error": len(filas) - len(validas),
        "puede_grabar": carga.estado == CargaMasiva.LISTA,
        "mensaje_todo_o_nada": MENSAJE_TODO_O_NADA,
    })


@rol_requerido(OPERADOR)
@require_POST
def grabar(request, pk):
    carga = _carga_del_corredor(request, pk)
    if carga is None:
        return denegar(request, llave=f"carga id={pk}", forma="ARCHIVO")
    if carga.estado != CargaMasiva.LISTA:
        messages.error(request, "Esta carga no se puede grabar en su estado actual.")
        return redirect("carga_masiva:vista_previa", pk=pk)
    if servicios.grabar(request, corredor_de(request), carga):
        messages.success(request, f"Carga grabada: {carga.insertadas} nuevas y {carga.actualizadas} actualizadas.")
        return redirect("calificaciones:mantenedor")
    if carga.estado == CargaMasiva.REVERTIDA:
        messages.error(request, "No se pudo grabar la carga y se revirtió: no se grabó ninguna fila.")
    else:
        messages.error(request, "Los datos cambiaron desde la validación. Revise el archivo y súbalo de nuevo.")
    return redirect("carga_masiva:vista_previa", pk=pk)


@rol_requerido(OPERADOR)
@require_POST
def cancelar(request, pk):
    carga = _carga_del_corredor(request, pk)
    if carga is None:
        return denegar(request, llave=f"carga id={pk}", forma="ARCHIVO")
    if carga.estado in (CargaMasiva.LISTA, CargaMasiva.CON_ERRORES):
        carga.estado = CargaMasiva.CANCELADA
        carga.save(update_fields=["estado"])
        messages.info(request, "Carga cancelada. No se grabó ninguna fila.")
    return redirect("carga_masiva:subir")
