"""Cálculo de factores (HDU). Única implementación: la usan el ingreso, la modificación,
la carga masiva y la Bolsa simulada.

    factor(n) = monto(n) ÷ suma de los montos de las columnas 8 a 19,  n = 8..37

Se trabaja con Decimal creado desde texto y se redondea a 8 decimales con ROUND_HALF_UP.
La suma de los factores 8 a 19 no puede superar 1: no hay tolerancia (1,00000001 es error)
y el redondeo no se ajusta automáticamente.
"""
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

COLUMNAS = range(8, 38)
COLUMNAS_8_19 = range(8, 20)
OCHO_DECIMALES = Decimal("0.00000001")
UNO = Decimal("1")
CERO = Decimal("0")


def a_decimal(valor):
    """Convierte a Decimal pasando siempre por texto (nunca por float)."""
    if valor is None or valor == "":
        return CERO
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, float):
        raise TypeError("No se aceptan float: entregue el valor como texto o Decimal")
    try:
        return Decimal(str(valor).strip())
    except InvalidOperation as exc:
        raise ValueError(f"Valor no numérico: {valor!r}") from exc


def redondear(valor):
    return a_decimal(valor).quantize(OCHO_DECIMALES, rounding=ROUND_HALF_UP)


def formato_cl(valor, decimales=8):
    """0.17400052 -> '0,17400052' (para mensajes)."""
    cuantizado = a_decimal(valor).quantize(Decimal(1).scaleb(-decimales), rounding=ROUND_HALF_UP)
    return f"{cuantizado:.{decimales}f}".replace(".", ",")


def calcular_factores(montos):
    """montos: {columna: monto}. Devuelve {columna: factor} para las columnas 8 a 37.

    Lanza ValueError("Sin montos") si los montos de las columnas 8 a 19 suman 0.
    """
    valores = {n: a_decimal(montos.get(n)) for n in COLUMNAS}
    total = sum((valores[n] for n in COLUMNAS_8_19), CERO)
    if total == 0:
        raise ValueError("Sin montos")
    return {n: (valores[n] / total).quantize(OCHO_DECIMALES, rounding=ROUND_HALF_UP) for n in COLUMNAS}


def suma_8_19(factores):
    return sum((a_decimal(factores.get(n)) for n in COLUMNAS_8_19), CERO)


def validar_factores(factores):
    """Devuelve la lista de errores; [] si los factores se pueden grabar."""
    errores = []
    faltantes = [n for n in COLUMNAS if factores.get(n) is None]
    if faltantes:
        errores.append("Faltan los factores de las columnas " + ", ".join(str(n) for n in faltantes))
    for n in COLUMNAS:
        if factores.get(n) is None:
            continue
        valor = a_decimal(factores[n])
        if valor < CERO or valor > UNO:
            errores.append(f"El factor de la columna {n} debe estar entre 0 y 1 (es {formato_cl(valor)})")
        elif valor != valor.quantize(OCHO_DECIMALES):
            errores.append(f"El factor de la columna {n} admite hasta 8 decimales")
    suma = suma_8_19(factores)
    if suma > UNO:
        errores.append(f"La suma de los factores 8 a 19 es {formato_cl(suma)} y no puede superar 1")
    return errores
