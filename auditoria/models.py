"""RegistroLog: log de auditoría de solo inserción (managed=False)."""
from django.db import models

from carga_masiva.models import CargaMasiva
from core.models import Corredor, Usuario


class RegistroLog(models.Model):
    ACCIONES = [
        ("INGRESO", "Ingreso"),
        ("MODIFICACION", "Modificación"),
        ("ACTUALIZACION", "Actualización"),
        ("ELIMINACION", "Eliminación"),
        ("ACCESO_DENEGADO", "Acceso denegado"),
    ]
    FORMAS = [("MANUAL", "Manual"), ("ARCHIVO", "Archivo"), ("SISTEMA", "Sistema")]

    id = models.BigAutoField(primary_key=True)
    usuario = models.ForeignKey(Usuario, on_delete=models.DO_NOTHING, db_column="usuario_id")
    corredor = models.ForeignKey(Corredor, null=True, on_delete=models.DO_NOTHING, db_column="corredor_id")
    carga = models.ForeignKey(CargaMasiva, null=True, on_delete=models.DO_NOTHING, db_column="carga_id")
    fecha_hora = models.DateTimeField()
    accion = models.CharField(max_length=15, choices=ACCIONES)
    forma = models.CharField(max_length=7, choices=FORMAS)
    calificacion_id = models.BigIntegerField(null=True)
    llave_registro = models.CharField(max_length=120)
    valor_anterior = models.JSONField(null=True)
    valor_nuevo = models.JSONField(null=True)

    class Meta:
        managed = False
        db_table = "registro_log"
        ordering = ["-fecha_hora", "-id"]
