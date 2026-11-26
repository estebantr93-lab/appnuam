"""Columnas 8 a 37 del Certificado 70 / DJ 1948 (HDU, hoja «3.2 Homologacion columnas»)."""

COLUMNAS = range(8, 38)
COLUMNAS_8_19 = range(8, 20)

MERCADOS = [
    ("ACCIONES", "Acciones"),
    ("CFI", "CFI"),
    ("FONDOS_MUTUOS", "Fondos mutuos"),
]
# Códigos del HDU usados en el archivo de carga
CODIGO_MERCADO = {"ACN": "ACCIONES", "CFI": "CFI", "FM": "FONDOS_MUTUOS"}
MERCADO_CODIGO = {v: k for k, v in CODIGO_MERCADO.items()}

ORIGENES = [
    ("BOLSA", "Bolsa"),
    ("MANUAL", "Manual"),
    ("ARCHIVO", "Archivo"),
]

_AFECTO = "Afectos a IGC y/o IA"
_CUMPLIDA = "Rentas con tributación cumplida"
_EXENTAS = "Rentas exentas"
_DESDE_2017 = "Crédito acumulado desde 01.01.2017"
_HASTA_2016 = "Crédito acumulado hasta 31.12.2016"

NOMBRES_COLUMNAS = {
    8: f"{_AFECTO} · Con crédito por IDPC generados a contar del 01.01.2017",
    9: f"{_AFECTO} · Con crédito por IDPC acumulados hasta el 31.12.2016",
    10: f"{_AFECTO} · Con derecho a crédito por pago de IDPC voluntario",
    11: f"{_AFECTO} · Sin derecho a crédito",
    12: f"{_CUMPLIDA} · Registro RAP y diferencia inicial (ex Art. 14 TER A LIR)",
    13: f"{_CUMPLIDA} · Otras rentas percibidas sin prioridad en su orden de imputación",
    14: f"{_CUMPLIDA} · Exceso distribuciones desproporcionadas (N°9 Art. 14 A)",
    15: f"{_CUMPLIDA} · Utilidades afectadas con ISFUT Ley N°20.780",
    16: f"{_CUMPLIDA} · Rentas hasta el 31.12.1983 y/o ISFUT Ley N°21.210",
    17: f"{_EXENTAS} · Exentas de IGC (Art. 11 Ley 18.401), afectas a IA",
    18: f"{_EXENTAS} · Exentas de IGC y/o IA",
    19: "Ingresos no constitutivos de renta",
    20: f"{_DESDE_2017} · Rentas afectas · No sujetos a restitución hasta 31.12.2019 · Sin derecho a devolución",
    21: f"{_DESDE_2017} · Rentas afectas · No sujetos a restitución hasta 31.12.2019 · Con derecho a devolución",
    22: f"{_DESDE_2017} · Rentas afectas · No sujetos a restitución desde 01.01.2020 · Sin derecho a devolución",
    23: f"{_DESDE_2017} · Rentas afectas · No sujetos a restitución desde 01.01.2020 · Con derecho a devolución",
    24: f"{_DESDE_2017} · Rentas afectas · Sujetos a restitución · Sin derecho a devolución",
    25: f"{_DESDE_2017} · Rentas afectas · Sujetos a restitución · Con derecho a devolución",
    26: f"{_DESDE_2017} · Rentas exentas · Sujetos a restitución · Sin derecho a devolución",
    27: f"{_DESDE_2017} · Rentas exentas · Sujetos a restitución · Con derecho a devolución",
    28: f"{_DESDE_2017} · Crédito por IPE",
    29: f"{_HASTA_2016} · Rentas afectas · Sin derecho a devolución",
    30: f"{_HASTA_2016} · Rentas afectas · Con derecho a devolución",
    31: f"{_HASTA_2016} · Rentas exentas (Art. 11 Ley 18.401) · Sin derecho a devolución",
    32: f"{_HASTA_2016} · Rentas exentas (Art. 11 Ley 18.401) · Con derecho a devolución",
    33: f"{_HASTA_2016} · Crédito por IPE",
    34: "Crédito por impuesto tasa adicional, ex Art. 21 LIR",
    35: "Tasa efectiva del crédito del FUT (TEF)",
    36: "Tasa efectiva del crédito del FUNT (TEX)",
    37: "Devolución de capital Art. 17 N°7 LIR",
}


def campo_monto(n):
    return f"monto_{n:02d}"


def campo_factor(n):
    return f"factor_{n:02d}"
