"""Registro en el log de auditoría (registro_log).

registrar() escribe con la conexión de la solicitud y no hace commit propio: si quien la llama
está dentro de transaction.atomic() y la operación falla, la entrada del log también se revierte.

La inserción se hace con SQL parametrizado y sin RETURNING: la política RLS de registro_log no
deja leer las entradas sin corredor (Administrador de nuam), y un INSERT ... RETURNING lo exigiría.
"""
import json
from datetime import date, datetime
from decimal import Decimal

from django.db import connection

from calificaciones.calculo import OCHO_DECIMALES
from calificaciones.columnas import MERCADO_CODIGO

ACCIONES = {"INGRESO", "MODIFICACION", "ACTUALIZACION", "ELIMINACION", "ACCESO_DENEGADO"}
FORMAS = {"MANUAL", "ARCHIVO", "SISTEMA"}
CLAVES_PROHIBIDAS = ("contrasena", "password", "clave", "csrf", "cookie", "sesion", "session",
                     "archivo_contenido", "contenido")


def _a_json(valor):
    if valor is None:
        return None
    if isinstance(valor, dict):
        return {
            str(k): _a_json(v)
            for k, v in valor.items()
            if not any(p in str(k).lower() for p in CLAVES_PROHIBIDAS)
        }
    if isinstance(valor, (list, tuple)):
        return [_a_json(v) for v in valor]
    if isinstance(valor, Decimal):
        return format(valor.quantize(OCHO_DECIMALES), "f")  # "0.00000000", nunca "0E-8"
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, (str, int, float, bool)):
        return valor
    return str(valor)


def llave_registro(calificacion):
    """'MERCADO|CODIGO|EJERCICIO|SECUENCIA' de una calificación (o de la vigente)."""
    evento = calificacion.evento
    instrumento = evento.instrumento
    return f"{instrumento.mercado}|{instrumento.codigo}|{evento.ejercicio}|{evento.secuencia_evento}"


def llave_desde_datos(mercado, codigo, ejercicio, secuencia):
    return f"{mercado}|{codigo}|{ejercicio}|{secuencia}"


def registrar(request, accion, forma, llave_registro, *, calificacion_id=None,
              valor_anterior=None, valor_nuevo=None, carga=None):
    if accion not in ACCIONES:
        raise ValueError(f"Acción no válida: {accion}")
    if forma not in FORMAS:
        raise ValueError(f"Forma no válida: {forma}")
    usuario = request.user
    # Usuario y corredor salen siempre de la sesión. El Administrador de nuam no tiene corredor.
    corredor_id = usuario.corredor_id
    carga_id = getattr(carga, "pk", carga)
    anterior = _a_json(valor_anterior)
    nuevo = _a_json(valor_nuevo)
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO registro_log
                (usuario_id, corredor_id, carga_id, accion, forma, calificacion_id,
                 llave_registro, valor_anterior, valor_nuevo)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb)
            """,
            [
                usuario.pk, corredor_id, carga_id, accion, forma, calificacion_id,
                str(llave_registro)[:120],
                None if anterior is None else json.dumps(anterior, ensure_ascii=False),
                None if nuevo is None else json.dumps(nuevo, ensure_ascii=False),
            ],
        )


def foto_calificacion(calificacion):
    """Valores de una calificación para valor_anterior / valor_nuevo del log."""
    from calificaciones.columnas import COLUMNAS, campo_factor, campo_monto

    evento = calificacion.evento
    datos = {
        "mercado": MERCADO_CODIGO.get(evento.instrumento.mercado, evento.instrumento.mercado),
        "instrumento": evento.instrumento.codigo,
        "ejercicio": evento.ejercicio,
        "secuencia": evento.secuencia_evento,
        "origen": calificacion.origen,
        "fecha_pago": calificacion.fecha_pago,
        "numero_dividendo": calificacion.numero_dividendo,
        "valor_historico": calificacion.valor_historico,
        "descripcion": calificacion.descripcion,
        "tipo_sociedad": calificacion.tipo_sociedad,
        "isfut": calificacion.isfut,
    }
    for n in COLUMNAS:
        monto = getattr(calificacion, campo_monto(n))
        if monto is not None:
            datos[campo_monto(n)] = monto
        datos[campo_factor(n)] = getattr(calificacion, campo_factor(n))
    return datos
