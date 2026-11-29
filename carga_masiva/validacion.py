"""Validación del archivo de carga masiva (HU-06).

1. Estructura: tamaño, UTF-8, separador «;», encabezado exacto y número de filas. Si falla, el
   archivo completo se rechaza sin revisar filas.
2. Fila por fila: las mismas reglas del ingreso manual. El cálculo usa calificaciones/calculo.py.

Los mensajes nunca muestran errores internos del servidor.
"""
import csv
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from django.conf import settings

from calificaciones.calculo import COLUMNAS, OCHO_DECIMALES, calcular_factores, suma_8_19, validar_factores
from calificaciones.columnas import CODIGO_MERCADO
from calificaciones.models import Calificacion, EventoCapital
from calificaciones.servicios import buscar_instrumento
from calificaciones.validadores import (MENSAJE_CONTROL, MENSAJE_INSTRUMENTO, instrumento_valido,
                                        texto_libre_valido)

CAMPOS_BASE = ["tipo_carga", "ejercicio", "mercado", "instrumento", "fecha_pago", "secuencia",
               "numero_dividendo", "valor_historico", "descripcion"]
ENCABEZADO = CAMPOS_BASE + [f"c{n}" for n in COLUMNAS]
TIPOS = ("MONTOS", "FACTORES")
CARACTERES_FORMULA = ("=", "+", "-", "@")

RECHAZO_CODIFICACION = ("El archivo no es un CSV en UTF-8. Guárdelo desde Excel como «CSV UTF-8» "
                        "con separador «;».")
RECHAZO_ENCABEZADO = ("El encabezado no coincide con el formato. Descargue el archivo de ejemplo y use "
                      "sus 39 columnas en el mismo orden.")
RECHAZO_TAMANO = "El archivo supera el máximo de 10 MB."
RECHAZO_FILAS = "El archivo supera el máximo de 5.000 filas."
RECHAZO_VACIO = "El archivo no tiene filas de datos."

NUMERO = re.compile(r"^-?\d+([.,]\d+)?$")
CON_MILES = re.compile(r"^-?\d{1,3}([.,]\d{3})+([.,]\d+)?$")


class ArchivoRechazado(Exception):
    pass


@dataclass
class ResultadoFila:
    numero: int
    original: dict
    errores: list = field(default_factory=list)
    llave: tuple = None
    datos: dict = None  # valores ya convertidos, listos para grabar
    evento: object = None  # EventoCapital existente, si ya existe
    montos: dict = None
    factores: dict = None
    accion: str = None  # "nueva" o "actualiza"

    @property
    def valida(self):
        return not self.errores

    @property
    def motivo(self):
        texto = "; ".join(self.errores)
        return texto if len(texto) <= 300 else texto[:297] + "..."


def neutralizar(texto):
    """Evita que una celda se ejecute como fórmula al abrir el CSV en una planilla."""
    if texto and texto.startswith(CARACTERES_FORMULA):
        return "'" + texto
    return texto


def leer_archivo(contenido):
    """Valida la estructura y devuelve las filas de datos (listas de celdas) sin el encabezado."""
    if len(contenido) > settings.CARGA_MAX_BYTES:
        raise ArchivoRechazado(RECHAZO_TAMANO)
    if b"\x00" in contenido:
        raise ArchivoRechazado(RECHAZO_CODIFICACION)
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ArchivoRechazado(RECHAZO_CODIFICACION)
    try:
        filas = list(csv.reader(io.StringIO(texto, newline=""), delimiter=";"))
    except csv.Error:
        raise ArchivoRechazado(RECHAZO_ENCABEZADO)
    if not filas or [c.strip() for c in filas[0]] != ENCABEZADO:
        raise ArchivoRechazado(RECHAZO_ENCABEZADO)
    datos = filas[1:]
    while datos and not any(c.strip() for c in datos[-1]):
        datos.pop()
    if not datos:
        raise ArchivoRechazado(RECHAZO_VACIO)
    if len(datos) > settings.CARGA_MAX_FILAS:
        raise ArchivoRechazado(RECHAZO_FILAS)
    return datos


def _numero(texto, nombre, max_decimales, errores, tipo_valor="número"):
    """Convierte una celda numérica; agrega el error correspondiente y devuelve None si falla."""
    valor = texto.strip()
    if valor == "":
        errores.append(f"{nombre}: no puede estar vacía (use 0)")
        return None
    if CON_MILES.match(valor) and (valor.count(".") + valor.count(",")) >= 2:
        errores.append(f"{nombre}: no use separador de miles")
        return None
    if not NUMERO.match(valor):
        errores.append(f"{nombre}: no es un número")
        return None
    numero = Decimal(valor.replace(",", "."))
    if numero < 0:
        errores.append(f"{nombre}: no puede ser negativo")
        return None
    if numero != numero.quantize(Decimal(1).scaleb(-max_decimales)):
        errores.append(f"{nombre}: los {tipo_valor} admiten hasta {max_decimales} decimales")
        return None
    return numero


def _validar_campos(fila, tipo_elegido, instrumento_de):
    original = dict(zip(ENCABEZADO, fila))
    original["descripcion"] = neutralizar(original["descripcion"])
    errores = []
    datos = {}

    tipo = original["tipo_carga"].strip()
    if tipo not in TIPOS:
        errores.append("tipo_carga: debe ser MONTOS o FACTORES, en mayúsculas")
    elif tipo != tipo_elegido:
        errores.append(f"tipo_carga: {tipo} no coincide con el tipo de carga elegido ({tipo_elegido})")

    ejercicio = original["ejercicio"].strip()
    if re.fullmatch(r"\d{4}", ejercicio) and int(ejercicio) >= 1900:
        datos["ejercicio"] = int(ejercicio)
    else:
        errores.append("ejercicio: debe tener 4 dígitos")

    codigo_mercado = original["mercado"].strip()
    mercado = CODIGO_MERCADO.get(codigo_mercado)
    if mercado is None:
        errores.append("mercado: debe ser ACN, CFI o FM")
    datos["mercado"] = mercado

    codigo = original["instrumento"].strip().upper()
    if not codigo:
        errores.append("instrumento: es obligatorio")
    elif not instrumento_valido(codigo):
        errores.append(f"instrumento: {MENSAJE_INSTRUMENTO}")
    elif mercado:
        instrumento = instrumento_de(mercado, codigo)
        if instrumento is None:
            errores.append(f"instrumento: {codigo} no existe en el mercado {codigo_mercado}")
        datos["instrumento"] = instrumento
    datos["codigo"] = codigo

    try:
        if not re.fullmatch(r"\d{2}-\d{2}-\d{4}", original["fecha_pago"].strip()):
            raise ValueError
        datos["fecha_pago"] = datetime.strptime(original["fecha_pago"].strip(), "%d-%m-%Y").date()
    except ValueError:
        errores.append("fecha_pago: no es una fecha válida en formato DD-MM-AAAA")

    secuencia = original["secuencia"].strip()
    if re.fullmatch(r"\d{1,18}", secuencia) and int(secuencia) > 10000:
        datos["secuencia"] = int(secuencia)
    else:
        errores.append("secuencia: debe ser un entero mayor a 10.000")

    dividendo = original["numero_dividendo"].strip()
    if re.fullmatch(r"\d{1,18}", dividendo) and int(dividendo) > 0:
        datos["numero_dividendo"] = int(dividendo)
    else:
        errores.append("numero_dividendo: debe ser un entero mayor que 0")

    historico = original["valor_historico"].strip()
    if NUMERO.match(historico) and not historico.startswith("-"):
        valor = Decimal(historico.replace(",", "."))
        if valor == valor.quantize(OCHO_DECIMALES) and valor < Decimal("1e10"):
            datos["valor_historico"] = valor
        else:
            errores.append("valor_historico: debe ser un número mayor o igual a 0")
    else:
        errores.append("valor_historico: debe ser un número mayor o igual a 0")

    descripcion = fila[CAMPOS_BASE.index("descripcion")].strip()
    if len(descripcion) > 200:
        errores.append("descripcion: máximo 200 caracteres")
    if not texto_libre_valido(descripcion):
        errores.append(f"descripcion: {MENSAJE_CONTROL}")
    datos["descripcion"] = neutralizar(descripcion)[:200]

    es_montos = tipo_elegido == "MONTOS"
    valores = {}
    for n in COLUMNAS:
        numero = _numero(original[f"c{n}"], f"c{n}", 2 if es_montos else 8, errores,
                         "montos" if es_montos else "factores")
        if numero is not None and not es_montos and numero > 1:
            errores.append(f"c{n}: el factor debe estar entre 0 y 1")
            numero = None
        valores[n] = numero
    return original, errores, datos, valores


def validar_filas(filas, tipo_elegido, corredor):
    """Valida cada fila y devuelve la lista de ResultadoFila (la primera fila de datos es la 2).

    Para soportar archivos de 5.000 filas, los instrumentos, eventos y calificaciones existentes se
    buscan en lote (unas pocas consultas en total, no varias por fila).
    """
    instrumentos = {}

    def instrumento_de(mercado, codigo):
        if (mercado, codigo) not in instrumentos:
            instrumentos[(mercado, codigo)] = buscar_instrumento(corredor, mercado, codigo)
        return instrumentos[(mercado, codigo)]

    resultados = []
    llaves = {}
    for indice, fila in enumerate(filas):
        numero = indice + 2
        if len(fila) != len(ENCABEZADO):
            resultados.append(ResultadoFila(
                numero, {"celdas": [neutralizar(c) for c in fila]},
                [f"La fila tiene {len(fila)} columnas y deben ser {len(ENCABEZADO)}"]))
            continue

        original, errores, datos, valores = _validar_campos(fila, tipo_elegido, instrumento_de)
        resultado = ResultadoFila(numero, original, errores, datos=datos)

        if not errores:
            if tipo_elegido == "MONTOS":
                resultado.montos = valores
                try:
                    resultado.factores = calcular_factores(valores)
                except ValueError:
                    errores.append("Sin montos")
            else:
                resultado.factores = valores
            if resultado.factores is not None:
                errores.extend(validar_factores(resultado.factores))

        if datos.get("mercado") and datos.get("codigo") and "ejercicio" in datos and "secuencia" in datos:
            resultado.llave = (datos["mercado"], datos["codigo"], datos["ejercicio"], datos["secuencia"])
            if resultado.llave in llaves:
                errores.append(f"Misma llave que la fila {llaves[resultado.llave]}")
            else:
                llaves[resultado.llave] = numero
        resultados.append(resultado)

    _marcar_nuevas_y_actualizaciones([r for r in resultados if r.valida], corredor)
    return resultados


def _marcar_nuevas_y_actualizaciones(validos, corredor):
    """Una fila «actualiza» si el corredor ya tiene calificación para ese evento; si no, es «nueva»."""
    ids_instrumentos = {r.datos["instrumento"].pk for r in validos}
    eventos = {
        (e.instrumento_id, e.ejercicio, e.secuencia_evento): e
        for e in EventoCapital.objects.filter(instrumento_id__in=ids_instrumentos)
    }
    con_calificacion_propia = set(
        Calificacion.objects.filter(corredor=corredor, evento__instrumento_id__in=ids_instrumentos)
        .values_list("evento_id", flat=True)
    )
    for r in validos:
        r.evento = eventos.get((r.datos["instrumento"].pk, r.datos["ejercicio"], r.datos["secuencia"]))
        if r.evento is not None:
            r.evento.instrumento = r.datos["instrumento"]
        r.accion = "actualiza" if r.evento is not None and r.evento.pk in con_calificacion_propia else "nueva"


def resumen_calculo(resultado):
    """Lo que se guarda en carga_fila.datos además de la fila original (para la vista previa)."""
    calculo = {"accion": resultado.accion}
    if resultado.factores is not None:
        calculo["factor_08"] = str(resultado.factores[8])
        calculo["factor_09"] = str(resultado.factores[9])
        calculo["suma_8_19"] = str(suma_8_19(resultado.factores))
    return {"original": resultado.original, "calculo": calculo}
