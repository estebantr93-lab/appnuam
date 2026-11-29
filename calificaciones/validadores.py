"""Reglas de formato compartidas por el ingreso manual, los filtros y la carga masiva."""
import re

# Código de instrumento: letras mayúsculas, números, punto, guion o guion bajo (ej.: EMPRESA-HDU, SQM-B).
PATRON_INSTRUMENTO = re.compile(r"[A-Z0-9][A-Z0-9._\-]{0,49}")
MENSAJE_INSTRUMENTO = "use solo letras, números, punto, guion o guion bajo"

# Caracteres de control (invisibles): no se aceptan en textos libres.
CONTROL = re.compile(r"[\x00-\x1f\x7f]")
MENSAJE_CONTROL = "contiene caracteres no permitidos"


def instrumento_valido(codigo):
    return bool(PATRON_INSTRUMENTO.fullmatch(codigo))


def texto_libre_valido(texto):
    return not CONTROL.search(texto)
