"""Filtros de formato chileno: coma decimal y punto de miles."""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template

register = template.Library()


def _a_decimal(valor):
    if valor is None or valor == "":
        return None
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, ValueError):
        return None
    return numero if numero.is_finite() else None  # "NaN" o "Infinity" escritos por el usuario


def _con_miles(entero):
    return f"{entero:,}".replace(",", ".")


@register.filter
def decimal_cl(valor, decimales=8):
    """0.17400052 -> 0,17400052 (8 decimales por defecto)."""
    numero = _a_decimal(valor)
    if numero is None:
        return ""
    decimales = int(decimales)
    numero = numero.quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    signo = "-" if numero < 0 else ""
    entero, _, fraccion = f"{abs(numero):.{decimales}f}".partition(".")
    texto = _con_miles(int(entero))
    return f"{signo}{texto},{fraccion}" if decimales else f"{signo}{texto}"


@register.filter
def miles_cl(valor):
    """192770580 -> 192.770.580; conserva hasta 2 decimales si los hay (1234,5 -> 1.234,50)."""
    numero = _a_decimal(valor)
    if numero is None:
        return ""
    if numero == numero.to_integral_value():
        signo = "-" if numero < 0 else ""
        return f"{signo}{_con_miles(int(abs(numero)))}"
    return decimal_cl(numero, 2)


@register.filter
def obtener(diccionario, clave):
    """{{ dic|obtener:clave }} para diccionarios con claves numéricas."""
    if diccionario is None:
        return None
    return diccionario.get(clave, diccionario.get(str(clave)))
