# Resultados esperados de los CSV de prueba

Cada archivo se sube como operador del **Corredor A** (`alumno@inacap.cl`) sobre la base recién
cargada con `cargar_datos_prueba`. La primera fila de datos es la **fila 2** (la 1 es el encabezado),
como en Excel. Las pruebas automáticas (`carga_masiva/tests/` y `tests_integracion/`) comparan cada
fila con estas tablas.

Regla sin tolerancia: si la suma de los factores 8 a 19 da 1,00000001, la fila es error; no se ajusta
el redondeo.

## 1. `carga_valida_montos_nuam.csv` · tipo MONTOS

Archivo en UTF-8 con BOM; usa coma y punto decimal.

| Fila | Instrumento | Secuencia | Factor 8 | Factor 9 | Suma 8 a 19 | Resultado (1.ª carga) | Resultado (2.ª carga) |
|---|---|---|---|---|---|---|---|
| 2 | VINA-VALLE (ACN) | 11001 | 0,50000000 | 0,30000000 | 1,00000000 | Válida · nueva | Válida · actualiza |
| 3 | PUERTO-AUSTRAL (ACN) | 11002 | 0,60000000 | 0,40000000 | 1,00000000 | Válida · nueva | Válida · actualiza |
| 4 | CFI-INMOB-SUR (CFI) | 11003 | 0,50025000 | 0,00000000 | 1,00000000 | Válida · nueva | Válida · actualiza |

- 1.ª carga: 3 leídas, 3 válidas (3 nuevas, 0 actualizan), 0 con error → estado LISTA → Grabar: **3 insertadas**,
  origen ARCHIVO.
- 2.ª carga del mismo archivo: 3 válidas (0 nuevas, 3 actualizan) → Grabar: **3 actualizadas**, sin duplicar.
- En PUERTO-AUSTRAL el factor 25 queda 0,20000000; en CFI-INMOB-SUR el factor 12 queda 0,49975000.

## 2. `carga_valida_factores_nuam.csv` · tipo FACTORES

| Fila | Instrumento | Secuencia | Factor 8 | Suma 8 a 19 | Resultado |
|---|---|---|---|---|---|
| 2 | MINERA-NORTE (ACN) | 10463 | 0,60000000 | 1,00000000 | Válida · nueva (copia del corredor; la de la Bolsa no cambia) |
| 3 | FM-BALANCEADO (FM) | 11004 | 0,75000000 | 1,00000000 | Válida · nueva |

2 leídas, 2 válidas, 0 con error → Grabar: **2 insertadas**.

## 3. `carga_masiva_prueba_nuam.csv` · tipo MONTOS

| Fila | Instrumento | Secuencia | Resultado |
|---|---|---|---|
| 2 | EMPRESA-HDU (ACN) | 12001 | Válida · nueva (ejemplo del HDU: 0,52277431 · 0,17400052 · 0 · 0,30322517) |
| 3 | MINERA-NORTE (ACN) | 12002 | Válida · nueva |
| 4 | MINERA-SUR (ACN) | 12003 | instrumento: MINERA-SUR no existe en el mercado ACN |
| 5 | RETAIL-SUR (ACN) | 9999 | secuencia: debe ser un entero mayor a 10.000 |
| 6 | BANCO-ANDINO (ACN) | 12004 | Sin montos |
| 7 | ENERGIA-CENTRO (ACN) | 12005 | La suma de los factores 8 a 19 es 1,00000001 y no puede superar 1 |
| 8 | CFI-RENTA-LOCAL (CFI) | 12006 | Válida · nueva (la descripción `=HYPERLINK(...)` queda como texto: `'=HYPERLINK(...)`) |
| 9 | MINERA-NORTE (ACN) | 12002 | Misma llave que la fila 3 |

8 leídas, 3 válidas, 5 con error → estado CON_ERRORES. **No se graba ninguna fila** y Grabar queda
deshabilitado: «Mientras haya errores no se graba ninguna fila».

La fila 7 tiene montos 4, 1 y 1 en las columnas 8, 9 y 10: los factores 0,66666667 + 0,16666667 +
0,16666667 suman 1,00000001. Se corrige en el archivo (por ejemplo, subiéndola como FACTORES con
0,66666666 · 0,16666667 · 0,16666667) y se hace una carga nueva.

## 4. `carga_masiva_errores_nuam.csv` · tipo MONTOS

Una fila por cada regla del formato.

| Fila | Resultado |
|---|---|
| 2 | tipo_carga: FACTORES no coincide con el tipo de carga elegido (MONTOS) |
| 3 | ejercicio: debe tener 4 dígitos |
| 4 | mercado: debe ser ACN, CFI o FM |
| 5 | instrumento: es obligatorio |
| 6 | fecha_pago: no es una fecha válida en formato DD-MM-AAAA |
| 7 | numero_dividendo: debe ser un entero mayor que 0 |
| 8 | valor_historico: debe ser un número mayor o igual a 0 |
| 9 | c10: no puede estar vacía (use 0) |
| 10 | c8: no use separador de miles |
| 11 | c9: no puede ser negativo |
| 12 | c8: no es un número |
| 13 | c8: los montos admiten hasta 2 decimales |
| 14 | La fila tiene 38 columnas y deben ser 39 |
| 15 | descripcion: máximo 200 caracteres |
| 16 | secuencia: debe ser un entero mayor a 10.000 |
| 17 | tipo_carga: debe ser MONTOS o FACTORES, en mayúsculas |

16 leídas, 0 válidas, 16 con error → estado CON_ERRORES. No se graba nada.

## 5. Archivos rechazados completos (estado RECHAZADA)

| Archivo | Mensaje |
|---|---|
| Un `.xlsx` renombrado a `.csv` | El archivo no es un CSV en UTF-8. Guárdelo desde Excel como «CSV UTF-8» con separador «;». |
| Un CSV con otro encabezado o separador `,` | El encabezado no coincide con el formato. Descargue el archivo de ejemplo y use sus 39 columnas en el mismo orden. |
| Más de 10 MB | El archivo supera el máximo de 10 MB. |
| Más de 5.000 filas | El archivo supera el máximo de 5.000 filas. |
| Sin filas de datos | El archivo no tiene filas de datos. |
