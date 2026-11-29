"""Formularios del mantenedor y del ingreso en 3 pasos. Todo se valida en el servidor."""
import re
from decimal import Decimal, InvalidOperation

from django import forms
from django.core.exceptions import ValidationError

from .calculo import COLUMNAS, OCHO_DECIMALES
from .columnas import MERCADOS, NOMBRES_COLUMNAS, ORIGENES
from .validadores import MENSAJE_CONTROL, MENSAJE_INSTRUMENTO, instrumento_valido, texto_libre_valido

SECUENCIA_MINIMA = 10000
MILES_CL = re.compile(r"^\d{1,3}(\.\d{3})+$")
SOLO_NUMERO = re.compile(r"^-?\d+(\.\d+)?$")  # sin notación científica (1e3), ni NaN, ni Infinity


def texto_a_decimal(texto, permitir_miles=True):
    """Acepta '192.770.580', '1234,56' o '1234.56' y devuelve Decimal (nunca float)."""
    valor = (texto or "").strip().replace(" ", "")
    if valor == "":
        return None
    if "," in valor:
        if permitir_miles:
            valor = valor.replace(".", "")
        valor = valor.replace(",", ".")
    elif permitir_miles and MILES_CL.match(valor):
        valor = valor.replace(".", "")
    if not SOLO_NUMERO.match(valor):
        raise ValidationError("Ingrese un número válido.")
    try:
        return Decimal(valor)
    except InvalidOperation:
        raise ValidationError("Ingrese un número válido.")


class _CampoNumerico(forms.Field):
    """Campo de texto que se convierte a Decimal (el largo se revisa sobre el texto)."""

    max_length = 30

    def __init__(self, **kwargs):
        kwargs.setdefault("required", False)
        super().__init__(**kwargs)

    def texto(self, value):
        texto = "" if value is None else str(value).strip()
        if len(texto) > self.max_length:
            raise ValidationError("Valor demasiado largo.")
        return texto


class MontoField(_CampoNumerico):
    """Monto en pesos: vacío = 0, sin negativos, hasta 2 decimales."""

    def to_python(self, value):
        numero = texto_a_decimal(self.texto(value))
        if numero is None:
            return Decimal("0")
        if numero < 0:
            raise ValidationError("No puede ser negativo.")
        if numero != numero.quantize(Decimal("0.01")):
            raise ValidationError("Admite hasta 2 decimales.")
        if numero >= Decimal("1e16"):
            raise ValidationError("Monto demasiado grande.")
        return numero


class FactorField(_CampoNumerico):
    """Factor entre 0 y 1 con hasta 8 decimales."""

    max_length = 20

    def to_python(self, value):
        numero = texto_a_decimal(self.texto(value), permitir_miles=False)
        if numero is None:
            return Decimal("0")
        if numero < 0 or numero > 1:
            raise ValidationError("Debe estar entre 0 y 1.")
        if numero != numero.quantize(OCHO_DECIMALES):
            raise ValidationError("Admite hasta 8 decimales.")
        return numero.quantize(OCHO_DECIMALES)


class FiltrosForm(forms.Form):
    mercado = forms.ChoiceField(label="Mercado", required=False, choices=[("", "Todos")] + MERCADOS)
    origen = forms.ChoiceField(label="Origen", required=False, choices=[("", "Todos")] + ORIGENES)
    ejercicio = forms.IntegerField(label="Ejercicio", required=False, min_value=1900, max_value=9999)
    instrumento = forms.CharField(label="Instrumento", required=False, max_length=50)

    def clean_instrumento(self):
        codigo = self.cleaned_data["instrumento"].strip().upper()
        if codigo and not instrumento_valido(codigo):
            raise ValidationError(f"Instrumento: {MENSAJE_INSTRUMENTO}.")
        return codigo


class Paso1Form(forms.Form):
    mercado = forms.ChoiceField(label="Mercado", choices=MERCADOS)
    ejercicio = forms.IntegerField(label="Ejercicio", min_value=1900, max_value=9999)
    instrumento = forms.CharField(label="Instrumento", max_length=50)
    fecha_pago = forms.DateField(label="Fecha de pago", input_formats=["%d-%m-%Y", "%Y-%m-%d"],
                                 help_text="DD-MM-AAAA",
                                 widget=forms.DateInput(format="%d-%m-%Y"),
                                 error_messages={"invalid": "Ingrese una fecha válida en formato DD-MM-AAAA."})
    secuencia = forms.IntegerField(label="Secuencia del evento", help_text="Debe ser mayor a 10.000",
                                   max_value=9_223_372_036_854_775_807)
    numero_dividendo = forms.IntegerField(label="Número de dividendo", min_value=1,
                                          max_value=9_223_372_036_854_775_807)
    valor_historico = forms.CharField(label="Valor histórico", required=False, max_length=30)
    descripcion = forms.CharField(label="Descripción", required=False, max_length=200)
    tipo_sociedad = forms.ChoiceField(label="Tipo de sociedad", required=False,
                                      choices=[("", "No informa"), ("A", "Abierta"), ("C", "Cerrada")])
    isfut = forms.TypedChoiceField(label="ISFUT", choices=[("0", "No"), ("1", "Sí")],
                                   coerce=lambda v: v == "1", empty_value=False)

    CAMPOS_LLAVE = ("mercado", "ejercicio", "instrumento", "secuencia")

    def __init__(self, *args, llave_fija=False, **kwargs):
        super().__init__(*args, **kwargs)
        if llave_fija:
            # Al modificar, la llave es de solo lectura: Django ignora lo que llegue en el POST.
            for nombre in self.CAMPOS_LLAVE:
                self.fields[nombre].disabled = True

    def clean_instrumento(self):
        codigo = self.cleaned_data["instrumento"].strip().upper()
        if not instrumento_valido(codigo):
            raise ValidationError(f"{MENSAJE_INSTRUMENTO.capitalize()}.")
        return codigo

    def clean_secuencia(self):
        secuencia = self.cleaned_data["secuencia"]
        if secuencia is not None and secuencia <= SECUENCIA_MINIMA:
            raise ValidationError("La secuencia debe ser mayor a 10.000.")
        return secuencia

    def clean_valor_historico(self):
        numero = texto_a_decimal(self.cleaned_data["valor_historico"])
        if numero is None:
            return None
        if numero < 0:
            raise ValidationError("No puede ser negativo.")
        if numero != numero.quantize(OCHO_DECIMALES) or numero >= Decimal("1e10"):
            raise ValidationError("Use hasta 10 enteros y 8 decimales.")
        return numero

    def clean_descripcion(self):
        descripcion = self.cleaned_data["descripcion"].strip()
        if not texto_libre_valido(descripcion):
            raise ValidationError(f"La descripción {MENSAJE_CONTROL}.")
        return descripcion


def _con_columnas(clase_campo, prefijo):
    class Formulario(forms.Form):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            for n in COLUMNAS:
                self.fields[f"{prefijo}{n}"] = clase_campo(
                    label=f"Columna {n}",
                    widget=forms.TextInput(attrs={"class": "form-control form-control-sm input-num",
                                                  "inputmode": "decimal", "title": NOMBRES_COLUMNAS[n]}),
                )

        def valores(self):
            return {n: self.cleaned_data[f"{prefijo}{n}"] for n in COLUMNAS}

        def filas(self):
            return [(n, NOMBRES_COLUMNAS[n], self[f"{prefijo}{n}"]) for n in COLUMNAS]

    return Formulario


MontosForm = _con_columnas(MontoField, "m")
FactoresForm = _con_columnas(FactorField, "f")
