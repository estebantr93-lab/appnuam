import csv
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from calificaciones.calculo import COLUMNAS, calcular_factores, suma_8_19, validar_factores

D = Decimal
EJEMPLO_HDU = {8: "192770580", 9: "64161878", 10: "0", 11: "111812860", 25: "71298705", 30: "15837333"}


def factores_con(**valores):
    factores = {n: D("0") for n in COLUMNAS}
    for clave, valor in valores.items():
        factores[int(clave.lstrip("c"))] = D(valor)
    return factores


class CalculoTests(SimpleTestCase):
    def test_ejemplo_del_hdu(self):
        factores = calcular_factores({n: D(v) for n, v in EJEMPLO_HDU.items()})
        self.assertEqual(factores[8], D("0.52277431"))
        self.assertEqual(factores[9], D("0.17400052"))
        self.assertEqual(factores[10], D("0.00000000"))
        self.assertEqual(factores[11], D("0.30322517"))
        self.assertEqual(factores[25], D("0.19335488"))
        self.assertEqual(factores[30], D("0.04294924"))
        self.assertEqual(suma_8_19(factores), D("1.00000000"))
        self.assertEqual(validar_factores(factores), [])

    def test_montos_8_a_19_en_cero(self):
        with self.assertRaisesMessage(ValueError, "Sin montos"):
            calcular_factores({25: D("1000")})

    def test_suma_mayor_que_1_muestra_la_suma(self):
        errores = validar_factores(factores_con(c8="0.6", c9="0.5"))
        self.assertTrue(any("1,10000000" in e for e in errores), errores)

    def test_redondeo_da_1_00000001_y_es_error(self):
        factores = calcular_factores({8: D("4"), 9: D("1"), 10: D("1")})
        self.assertEqual(factores[8], D("0.66666667"))
        self.assertEqual(suma_8_19(factores), D("1.00000001"))
        errores = validar_factores(factores)
        self.assertTrue(any("1,00000001" in e for e in errores), errores)

    def test_fila_7_del_csv_de_prueba(self):
        archivo = Path(settings.BASE_DIR) / "docs" / "datos" / "carga_masiva_prueba_nuam.csv"
        with archivo.open(encoding="utf-8-sig", newline="") as f:
            filas = list(csv.reader(f, delimiter=";"))
        fila_7 = filas[6]  # la fila 1 es el encabezado
        encabezado = filas[0]
        montos = {n: D(fila_7[encabezado.index(f"c{n}")].replace(",", ".")) for n in COLUMNAS}
        factores = calcular_factores(montos)
        self.assertEqual(suma_8_19(factores), D("1.00000001"))
        self.assertNotEqual(validar_factores(factores), [])

    def test_factor_negativo_o_mayor_que_1(self):
        self.assertTrue(validar_factores(factores_con(c8="-0.1")))
        self.assertTrue(validar_factores(factores_con(c25="1.5")))

    def test_faltan_columnas(self):
        factores = factores_con(c8="0.5")
        del factores[37]
        self.assertTrue(any("37" in e for e in validar_factores(factores)))

    def test_no_acepta_float(self):
        with self.assertRaises(TypeError):
            calcular_factores({8: 0.5})
