"""Carga masiva (HU-06): subir, vista previa, grabar y cancelar. Solo OPERADOR."""
import csv

from django import forms
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.permisos import OPERADOR, corredor_de, denegar, rol_requerido

from . import servicios
from .models import CargaMasiva

FILAS_POR_PAGINA = 100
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
    filas = carga.filas.order_by("valida", "numero_fila")  # errores primero
    leidas = filas.count()
    con_error = filas.filter(valida=False).count()
    solo_errores = request.GET.get("ver") == "errores"
    pagina = Paginator(filas.filter(valida=False) if solo_errores else filas, FILAS_POR_PAGINA).get_page(
        request.GET.get("pagina"))
    return render(request, "carga_masiva/vista_previa.html", {
        "carga": carga,
        "pagina": pagina,
        "filas": pagina.object_list,
        "solo_errores": solo_errores,
        "leidas": leidas,
        "validas": leidas - con_error,
        "nuevas": filas.filter(valida=True, datos__calculo__accion="nueva").count(),
        "actualizan": filas.filter(valida=True, datos__calculo__accion="actualiza").count(),
        "con_error": con_error,
        "puede_grabar": carga.estado == CargaMasiva.LISTA,
        "mensaje_todo_o_nada": MENSAJE_TODO_O_NADA,
    })


def _celda(valor):
    texto = "" if valor is None else str(valor)
    return "'" + texto if texto.startswith(("=", "+", "-", "@")) else texto


@rol_requerido(OPERADOR)
def errores_csv(request, pk):
    """Las filas con error y su motivo, para corregir el archivo en Excel (UTF-8 con BOM y «;»)."""
    carga = _carga_del_corredor(request, pk)
    if carga is None:
        return denegar(request, llave=f"carga id={pk}", forma="ARCHIVO")
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8")
    respuesta["Content-Disposition"] = f'attachment; filename="errores_carga_{carga.pk}.csv"'
    respuesta.write("\ufeff")
    escritor = csv.writer(respuesta, delimiter=";")
    escritor.writerow(["fila", "instrumento", "secuencia", "motivo"])
    for fila in carga.filas.filter(valida=False).order_by("numero_fila"):
        original = fila.datos.get("original", {})
        escritor.writerow([fila.numero_fila, _celda(original.get("instrumento")),
                           _celda(original.get("secuencia")), _celda(fila.motivo_error)])
    return respuesta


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
