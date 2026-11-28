"""Subir, validar y grabar una carga masiva (HU-06). Todo o nada."""
import hashlib
import logging
import uuid

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone

from auditoria.servicios import foto_calificacion, llave_registro, registrar
from calificaciones.columnas import COLUMNAS, campo_factor, campo_monto
from calificaciones.models import Calificacion, EventoCapital

from .models import CargaFila, CargaMasiva
from .validacion import ArchivoRechazado, leer_archivo, resumen_calculo, validar_filas

logger = logging.getLogger("nuam")


def subir_y_validar(request, corredor, tipo, archivo):
    """Pasos 1 a 3: guarda el original, valida la estructura y luego cada fila.

    Devuelve (carga, mensaje_rechazo). La carga queda RECHAZADA, CON_ERRORES o LISTA.
    """
    contenido = archivo.read()
    with transaction.atomic():
        carga = CargaMasiva.objects.create(
            usuario=request.user, corredor=corredor, tipo=tipo,
            nombre_archivo=archivo.name[:255],
            ruta_blob=f"pendiente/{uuid.uuid4().hex}",
            hash_sha256=hashlib.sha256(contenido).hexdigest(),
            estado=CargaMasiva.SUBIDA,
        )
        ruta = default_storage.save(f"cargas/{corredor.pk}/{carga.pk}.csv", ContentFile(contenido))
        carga.ruta_blob = ruta
        carga.save(update_fields=["ruta_blob"])

    try:
        filas = leer_archivo(contenido)
    except ArchivoRechazado as rechazo:
        carga.estado = CargaMasiva.RECHAZADA
        carga.save(update_fields=["estado"])
        return carga, str(rechazo)

    resultados = validar_filas(filas, tipo, corredor)
    with transaction.atomic():
        CargaFila.objects.bulk_create([
            CargaFila(carga=carga, numero_fila=r.numero, datos=resumen_calculo(r),
                      valida=r.valida, motivo_error=None if r.valida else r.motivo)
            for r in resultados
        ])
        carga.estado = CargaMasiva.LISTA if all(r.valida for r in resultados) else CargaMasiva.CON_ERRORES
        carga.save(update_fields=["estado"])
    return carga, None


def _contenido_original(carga):
    with default_storage.open(carga.ruta_blob, "rb") as f:
        return f.read()


def grabar(request, corredor, carga):
    """Pasos 5 y 6: graba todas las filas en una transacción, con el corredor de la sesión.

    Crea o actualiza por la llave (nunca duplica); origen ARCHIVO; log por fila con forma ARCHIVO.
    Si algo falla, nada queda grabado y la carga pasa a REVERTIDA.
    """
    # Se vuelve a validar desde el archivo original guardado: lo que se graba es lo que se revisó.
    resultados = validar_filas(leer_archivo(_contenido_original(carga)), carga.tipo, corredor)
    if not all(r.valida for r in resultados):
        carga.estado = CargaMasiva.CON_ERRORES
        carga.save(update_fields=["estado"])
        return False

    insertadas = actualizadas = 0
    try:
        with transaction.atomic():
            # Eventos que faltan: se crean todos juntos.
            nuevos = {}
            for r in resultados:
                if r.evento is None:
                    clave = (r.datos["instrumento"].pk, r.datos["ejercicio"], r.datos["secuencia"])
                    nuevos.setdefault(clave, EventoCapital(
                        instrumento=r.datos["instrumento"], ejercicio=r.datos["ejercicio"],
                        secuencia_evento=r.datos["secuencia"]))
            EventoCapital.objects.bulk_create(nuevos.values())
            for r in resultados:
                if r.evento is None:
                    r.evento = nuevos[(r.datos["instrumento"].pk, r.datos["ejercicio"], r.datos["secuencia"])]

            # Calificaciones que ya tiene el corredor para esos eventos, bloqueadas en una sola consulta.
            existentes = {
                c.evento_id: c
                for c in Calificacion.objects.select_for_update()
                .filter(corredor=corredor, evento_id__in=[r.evento.pk for r in resultados])
            }
            for r in resultados:
                calificacion = existentes.get(r.evento.pk)
                anterior = None
                if calificacion is None:
                    calificacion = Calificacion(evento=r.evento, corredor=corredor)
                else:
                    calificacion.evento = r.evento
                    anterior = foto_calificacion(calificacion)
                    calificacion.fecha_ultima_modificacion = timezone.now()
                calificacion.origen = "ARCHIVO"
                calificacion.carga = carga
                calificacion.fecha_pago = r.datos["fecha_pago"]
                calificacion.numero_dividendo = r.datos["numero_dividendo"]
                calificacion.valor_historico = r.datos["valor_historico"]
                calificacion.descripcion = r.datos["descripcion"] or None
                for n in COLUMNAS:
                    setattr(calificacion, campo_monto(n), None if r.montos is None else r.montos[n])
                    setattr(calificacion, campo_factor(n), r.factores[n])
                calificacion.save()
                if anterior is None:
                    insertadas += 1
                    accion = "INGRESO"
                else:
                    actualizadas += 1
                    accion = "ACTUALIZACION"
                registrar(request, accion, "ARCHIVO", llave_registro(calificacion),
                          calificacion_id=calificacion.pk, valor_anterior=anterior,
                          valor_nuevo=foto_calificacion(calificacion), carga=carga)
            carga.estado = CargaMasiva.GRABADA
            carga.insertadas = insertadas
            carga.actualizadas = actualizadas
            carga.save(update_fields=["estado", "insertadas", "actualizadas"])
    except Exception:
        logger.exception("Carga %s revertida", carga.pk)
        CargaMasiva.objects.filter(pk=carga.pk, corredor=corredor).update(estado=CargaMasiva.REVERTIDA)
        carga.estado = CargaMasiva.REVERTIDA
        return False
    return True
