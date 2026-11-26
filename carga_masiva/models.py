"""CargaMasiva y CargaFila sobre las tablas del esquema (managed=False)."""
from django.db import models

from core.models import Corredor, Usuario


class CargaMasiva(models.Model):
    MONTOS = "MONTOS"
    FACTORES = "FACTORES"
    TIPOS = [(MONTOS, "Montos DJ 1948"), (FACTORES, "Factores")]

    SUBIDA = "SUBIDA"
    RECHAZADA = "RECHAZADA"
    CON_ERRORES = "CON_ERRORES"
    LISTA = "LISTA"
    GRABADA = "GRABADA"
    REVERTIDA = "REVERTIDA"
    CANCELADA = "CANCELADA"
    ESTADOS = [
        (SUBIDA, "Subida"),
        (RECHAZADA, "Rechazada"),
        ("PREVISUALIZADA", "Previsualizada"),
        (CON_ERRORES, "Con errores"),
        (LISTA, "Lista para grabar"),
        (GRABADA, "Grabada"),
        (REVERTIDA, "Revertida"),
        (CANCELADA, "Cancelada"),
    ]

    id = models.BigAutoField(primary_key=True)
    usuario = models.ForeignKey(Usuario, on_delete=models.DO_NOTHING, db_column="usuario_id")
    corredor = models.ForeignKey(Corredor, on_delete=models.DO_NOTHING, db_column="corredor_id")
    tipo = models.CharField(max_length=8, choices=TIPOS)
    nombre_archivo = models.CharField(max_length=255)
    ruta_blob = models.CharField(max_length=400, unique=True)
    hash_sha256 = models.CharField(max_length=64)
    fecha_hora = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=14, choices=ESTADOS, default=SUBIDA)
    insertadas = models.IntegerField(default=0)
    actualizadas = models.IntegerField(default=0)

    class Meta:
        managed = False
        db_table = "carga_masiva"
        ordering = ["-fecha_hora"]


class CargaFila(models.Model):
    id = models.BigAutoField(primary_key=True)
    carga = models.ForeignKey(CargaMasiva, on_delete=models.CASCADE, db_column="carga_id",
                              related_name="filas")
    numero_fila = models.IntegerField()
    datos = models.JSONField()
    valida = models.BooleanField()
    motivo_error = models.CharField(max_length=300, null=True, blank=True)

    class Meta:
        managed = False
        db_table = "carga_fila"
        ordering = ["numero_fila"]
