"""Consulta del log de auditoría (solo SUPERVISOR, solo su corredor)."""
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from django import forms
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils import timezone

from core.models import Usuario
from core.templatetags.formato_cl import decimal_cl, miles_cl
from core.permisos import SUPERVISOR, corredor_de, rol_requerido

from .models import RegistroLog

POR_PAGINA = 50


class FiltrosLogForm(forms.Form):
    desde = forms.DateField(label="Desde", required=False, input_formats=["%d-%m-%Y", "%Y-%m-%d"],
                            error_messages={"invalid": "Use el formato DD-MM-AAAA."})
    hasta = forms.DateField(label="Hasta", required=False, input_formats=["%d-%m-%Y", "%Y-%m-%d"],
                            error_messages={"invalid": "Use el formato DD-MM-AAAA."})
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
        entrada.cambios = comparar(entrada.valor_anterior, entrada.valor_nuevo)
        entrada.modificados = [c for c in entrada.cambios if c["cambio"]]
    parametros = request.GET.copy()
    parametros.pop("pagina", None)
    return render(request, "auditoria/log.html", {
        "filtros": filtros, "pagina": pagina, "parametros": parametros.urlencode(),
    })


# Orden y nombres legibles de los campos guardados en valor_anterior / valor_nuevo
ORDEN_CAMPOS = ["mercado", "instrumento", "ejercicio", "secuencia", "origen", "fecha_pago", "numero_dividendo",
                "valor_historico", "descripcion", "tipo_sociedad", "isfut", "activo", "intentos_fallidos", "cambio"]
NOMBRES_CAMPOS = {
    "mercado": "Mercado", "instrumento": "Instrumento", "ejercicio": "Ejercicio", "secuencia": "Secuencia",
    "origen": "Origen", "fecha_pago": "Fecha de pago", "numero_dividendo": "N.º de dividendo",
    "valor_historico": "Valor histórico", "descripcion": "Descripción", "tipo_sociedad": "Tipo de sociedad",
    "isfut": "ISFUT", "activo": "Cuenta activa", "intentos_fallidos": "Intentos fallidos", "cambio": "Cambio",
}


def _clave_orden(campo):
    if campo in ORDEN_CAMPOS:
        return (0, ORDEN_CAMPOS.index(campo), "")
    tipo, _, numero = campo.partition("_")
    return (1 if tipo == "monto" else 2, int(numero) if numero.isdigit() else 0, campo)


def _nombre(campo):
    tipo, _, numero = campo.partition("_")
    if tipo in ("monto", "factor") and numero.isdigit():
        return f"{tipo.capitalize()} {int(numero)}"
    return NOMBRES_CAMPOS.get(campo, campo.replace("_", " ").capitalize())


def _mostrar(campo, valor):
    if valor is None or valor == "":
        return "—"
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    if campo.startswith("factor_"):
        return decimal_cl(valor)
    if campo.startswith("monto_") or campo == "valor_historico":
        return miles_cl(valor)
    if campo == "fecha_pago":
        try:
            return date.fromisoformat(str(valor)).strftime("%d-%m-%Y")
        except ValueError:
            return str(valor)
    return str(valor)


def _con_valor(campo, valor):
    """En un ingreso o eliminación se omiten los factores en cero y los montos vacíos."""
    if valor is None or valor == "":
        return False
    if campo.startswith(("factor_", "monto_")):
        try:
            return Decimal(str(valor)) != 0
        except InvalidOperation:
            return True
    return True


def comparar(anterior, nuevo):
    """Filas «campo · antes · después» para mostrar el cambio de forma legible.

    En una modificación marca los campos que cambiaron; en un ingreso o una eliminación lista los
    campos con valor de la única foto disponible.
    """
    anterior = anterior or {}
    nuevo = nuevo or {}
    ambos = bool(anterior) and bool(nuevo)
    filas = []
    for campo in sorted(set(anterior) | set(nuevo), key=_clave_orden):
        antes, despues = anterior.get(campo), nuevo.get(campo)
        if not ambos and not _con_valor(campo, antes if anterior else despues):
            continue
        cambio = ambos and antes != despues
        filas.append({"campo": _nombre(campo), "antes": _mostrar(campo, antes) if anterior else "",
                      "despues": _mostrar(campo, despues) if nuevo else "", "cambio": cambio})
    return filas
