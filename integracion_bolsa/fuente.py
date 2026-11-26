"""Fuente de las calificaciones publicadas por la Bolsa.

IFuenteBolsa es la interfaz; SimuladorBolsa la implementa leyendo un CSV local mientras no
exista la integración real con la Bolsa.
"""
import csv
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from calificaciones.calculo import COLUMNAS, a_decimal, calcular_factores
from calificaciones.columnas import CODIGO_MERCADO

ARCHIVO_SIMULADOR = Path(__file__).resolve().parent / "datos" / "bolsa.csv"


@dataclass
class PublicacionBolsa:
    mercado: str
    instrumento: str
    ejercicio: int
    secuencia: int
    fecha_pago: object
    numero_dividendo: int
    valor_historico: Decimal
    descripcion: str
    montos: dict = field(default_factory=dict)  # vacío si la Bolsa publica factores
    factores: dict = field(default_factory=dict)


class IFuenteBolsa(ABC):
    @abstractmethod
    def publicaciones(self):
        """Devuelve las calificaciones publicadas por la Bolsa (PublicacionBolsa)."""


class SimuladorBolsa(IFuenteBolsa):
    def __init__(self, archivo=ARCHIVO_SIMULADOR):
        self.archivo = Path(archivo)

    def publicaciones(self):
        with self.archivo.open(encoding="utf-8-sig", newline="") as f:
            for fila in csv.DictReader(f, delimiter=";"):
                valores = {n: a_decimal(fila[f"c{n}"].replace(",", ".")) for n in COLUMNAS}
                if fila["tipo_carga"] == "MONTOS":
                    montos, factores = valores, calcular_factores(valores)
                else:
                    montos, factores = {}, valores
                yield PublicacionBolsa(
                    mercado=CODIGO_MERCADO[fila["mercado"]],
                    instrumento=fila["instrumento"],
                    ejercicio=int(fila["ejercicio"]),
                    secuencia=int(fila["secuencia"]),
                    fecha_pago=datetime.strptime(fila["fecha_pago"], "%d-%m-%Y").date(),
                    numero_dividendo=int(fila["numero_dividendo"]),
                    valor_historico=a_decimal(fila["valor_historico"].replace(",", ".")),
                    descripcion=fila["descripcion"],
                    montos=montos,
                    factores=factores,
                )
