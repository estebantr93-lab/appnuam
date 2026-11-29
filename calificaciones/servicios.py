"""Grabar calificaciones (ingreso y modificación) en una sola transacción con su entrada de log."""
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from auditoria.servicios import foto_calificacion, llave_registro, registrar

from .calculo import validar_factores
from .columnas import COLUMNAS, campo_factor, campo_monto
from .models import Calificacion, EventoCapital, Instrumento

MENSAJE_DUPLICADO = "Ya existe una calificación para este evento"
MENSAJES_RESTRICCION = {
    "ux_calificacion_corredor": MENSAJE_DUPLICADO,
    "ck_suma_factores_8_19": "La base de datos rechazó la calificación: la suma de los factores 8 a 19 supera 1",
}


class ErrorGrabacion(Exception):
    pass


def buscar_instrumento(corredor, mercado, codigo):
    """Primero el inscrito en la Bolsa; si no, el instrumento local del corredor."""
    return (
        Instrumento.objects.filter(codigo=codigo, mercado=mercado)
        .filter(Q(corredor__isnull=True) | Q(corredor=corredor))
        .order_by("-inscrito_bolsa")
        .first()
    )


def buscar_evento(corredor, mercado, codigo, ejercicio, secuencia):
    instrumento = buscar_instrumento(corredor, mercado, codigo)
    if instrumento is None:
        return None
    return EventoCapital.objects.filter(
        instrumento=instrumento, ejercicio=ejercicio, secuencia_evento=secuencia).first()


def calificacion_propia_existente(corredor, mercado, codigo, ejercicio, secuencia):
    """La calificación del corredor para ese evento, si ya existe (para ofrecer «Modificar la existente»)."""
    evento = buscar_evento(corredor, mercado, codigo, ejercicio, secuencia)
    if evento is None:
        return None
    return Calificacion.objects.filter(evento=evento, corredor=corredor).first()


def existe_calificacion_propia(corredor, mercado, codigo, ejercicio, secuencia):
    return calificacion_propia_existente(corredor, mercado, codigo, ejercicio, secuencia) is not None


def calificacion_visible(corredor, pk):
    """La calificación si es del corredor de la sesión o de la Bolsa; si no, None."""
    return (
        Calificacion.objects.select_related("evento__instrumento")
        .filter(pk=pk)
        .filter(Q(corredor=corredor) | Q(corredor__isnull=True))
        .first()
    )


def _mensaje_integridad(error):
    diag = getattr(error.__cause__, "diag", None)
    restriccion = getattr(diag, "constraint_name", None)
    return MENSAJES_RESTRICCION.get(
        restriccion, "La base de datos rechazó la calificación. Revise los datos e intente de nuevo")


def _asignar_datos(calificacion, datos, montos, factores):
    calificacion.fecha_pago = datos["fecha_pago"]
    calificacion.numero_dividendo = datos["numero_dividendo"]
    calificacion.valor_historico = datos.get("valor_historico")
    calificacion.descripcion = datos.get("descripcion") or None
    calificacion.tipo_sociedad = datos.get("tipo_sociedad") or None
    calificacion.isfut = bool(datos.get("isfut"))
    for n in COLUMNAS:
        setattr(calificacion, campo_monto(n), None if montos is None else montos[n])
        setattr(calificacion, campo_factor(n), factores[n])


def grabar_ingreso(request, corredor, datos, montos, factores):
    """Ingreso manual (HU-03): evento, calificación MANUAL y log INGRESO en una transacción."""
    errores = validar_factores(factores)
    if errores:
        raise ErrorGrabacion("; ".join(errores))
    try:
        with transaction.atomic():
            instrumento = buscar_instrumento(corredor, datos["mercado"], datos["instrumento"])
            if instrumento is None:
                instrumento = Instrumento.objects.create(
                    codigo=datos["instrumento"], mercado=datos["mercado"],
                    corredor=corredor, inscrito_bolsa=False)
            evento, _ = EventoCapital.objects.get_or_create(
                instrumento=instrumento, ejercicio=datos["ejercicio"], secuencia_evento=datos["secuencia"])
            if Calificacion.objects.filter(evento=evento, corredor=corredor).exists():
                raise ErrorGrabacion(MENSAJE_DUPLICADO)
            calificacion = Calificacion(evento=evento, corredor=corredor, origen="MANUAL")
            _asignar_datos(calificacion, datos, montos, factores)
            calificacion.save()
            registrar(request, "INGRESO", "MANUAL", llave_registro(calificacion),
                      calificacion_id=calificacion.pk, valor_nuevo=foto_calificacion(calificacion))
    except IntegrityError as error:
        raise ErrorGrabacion(_mensaje_integridad(error)) from error
    return calificacion


def grabar_modificacion(request, corredor, calificacion_id, datos, montos, factores):
    """Modificación (HU-05). Si la original es de la Bolsa, se crea una copia del corredor y la
    original no cambia. La llave (mercado, instrumento, ejercicio y secuencia) nunca cambia.

    Devuelve la calificación grabada, o None si no es del corredor ni de la Bolsa.
    """
    errores = validar_factores(factores)
    if errores:
        raise ErrorGrabacion("; ".join(errores))
    try:
        with transaction.atomic():
            original = calificacion_visible(corredor, calificacion_id)
            if original is None:
                return None
            anterior = foto_calificacion(original)
            if original.corredor_id is None:
                if Calificacion.objects.filter(evento=original.evento, corredor=corredor).exists():
                    raise ErrorGrabacion(MENSAJE_DUPLICADO)
                calificacion = Calificacion(evento=original.evento, corredor=corredor, origen="MANUAL")
            else:
                calificacion = Calificacion.objects.select_for_update().get(pk=original.pk, corredor=corredor)
                calificacion.origen = "MANUAL"
                calificacion.carga = None
            _asignar_datos(calificacion, datos, montos, factores)
            calificacion.fecha_ultima_modificacion = timezone.now()
            calificacion.save()
            registrar(request, "MODIFICACION", "MANUAL", llave_registro(calificacion),
                      calificacion_id=calificacion.pk, valor_anterior=anterior,
                      valor_nuevo=foto_calificacion(calificacion))
    except IntegrityError as error:
        raise ErrorGrabacion(_mensaje_integridad(error)) from error
    return calificacion


def eliminar(request, corredor, calificacion_id):
    """Eliminación física (D-04) de una calificación propia, con log ELIMINACION.

    Devuelve la llave eliminada, o None si no es del corredor (incluidas las de la Bolsa).
    """
    with transaction.atomic():
        calificacion = (
            Calificacion.objects.select_related("evento__instrumento")
            .select_for_update(of=("self",))
            .filter(pk=calificacion_id, corredor=corredor)
            .first()
        )
        if calificacion is None:
            return None
        llave = llave_registro(calificacion)
        anterior = foto_calificacion(calificacion)
        Calificacion.objects.filter(pk=calificacion.pk, corredor=corredor).delete()
        registrar(request, "ELIMINACION", "MANUAL", llave,
                  calificacion_id=calificacion_id, valor_anterior=anterior)
    return llave
