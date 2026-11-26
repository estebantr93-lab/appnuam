"""Consulta del log de auditoría (solo SUPERVISOR, solo su corredor)."""
import json
from datetime import datetime, time, timedelta

from django import forms
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils import timezone

from core.models import Usuario
from core.permisos import SUPERVISOR, corredor_de, rol_requerido

from .models import RegistroLog

POR_PAGINA = 50


class FiltrosLogForm(forms.Form):
    desde = forms.DateField(label="Desde", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(label="Hasta", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    usuario = forms.ModelChoiceField(label="Usuario", required=False, queryset=Usuario.objects.none(),
                                     empty_label="Todos")
    accion = forms.ChoiceField(label="Acción", required=False, choices=[("", "Todas")] + RegistroLog.ACCIONES)

    def __init__(self, *args, corredor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["usuario"].queryset = Usuario.objects.filter(corredor=corredor)

    def clean(self):
        datos = super().clean()
        if datos.get("desde") and datos.get("hasta") and datos["desde"] > datos["hasta"]:
            self.add_error("hasta", "Debe ser igual o posterior a «Desde».")
        return datos


def _inicio_del_dia(fecha):
    return timezone.make_aware(datetime.combine(fecha, time.min))


@rol_requerido(SUPERVISOR)
def log(request):
    corredor = corredor_de(request)
    filtros = FiltrosLogForm(request.GET or None, corredor=corredor)
    consulta = RegistroLog.objects.filter(corredor=corredor).select_related("usuario")
    if filtros.is_bound:
        if filtros.is_valid():
            datos = filtros.cleaned_data
            if datos["desde"]:
                consulta = consulta.filter(fecha_hora__gte=_inicio_del_dia(datos["desde"]))
            if datos["hasta"]:
                consulta = consulta.filter(fecha_hora__lt=_inicio_del_dia(datos["hasta"] + timedelta(days=1)))
            if datos["usuario"]:
                consulta = consulta.filter(usuario=datos["usuario"])
            if datos["accion"]:
                consulta = consulta.filter(accion=datos["accion"])
        else:
            consulta = consulta.none()
    pagina = Paginator(consulta.order_by("-fecha_hora", "-id"), POR_PAGINA).get_page(request.GET.get("pagina"))
    for entrada in pagina.object_list:
        entrada.anterior_texto = _json_legible(entrada.valor_anterior)
        entrada.nuevo_texto = _json_legible(entrada.valor_nuevo)
    parametros = request.GET.copy()
    parametros.pop("pagina", None)
    return render(request, "auditoria/log.html", {
        "filtros": filtros, "pagina": pagina, "parametros": parametros.urlencode(),
    })


def _json_legible(valor):
    if valor is None:
        return ""
    return json.dumps(valor, ensure_ascii=False, indent=2, sort_keys=True)
