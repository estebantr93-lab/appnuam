"""Instrumento, EventoCapital, Calificacion y la vista calificacion_vigente (managed=False)."""
from django.db import models

from core.models import Corredor

from .columnas import COLUMNAS, MERCADOS, ORIGENES, campo_factor, campo_monto


class Instrumento(models.Model):
    id = models.AutoField(primary_key=True)
    corredor = models.ForeignKey(
        Corredor, null=True, blank=True, on_delete=models.DO_NOTHING, db_column="corredor_id"
    )
    codigo = models.CharField(max_length=50)
    mercado = models.CharField(max_length=13, choices=MERCADOS)
    inscrito_bolsa = models.BooleanField()

    class Meta:
        managed = False
        db_table = "instrumento"
        ordering = ["codigo"]

    def __str__(self):
        return self.codigo


class EventoCapital(models.Model):
    id = models.BigAutoField(primary_key=True)
    instrumento = models.ForeignKey(Instrumento, on_delete=models.DO_NOTHING, db_column="instrumento_id")
    ejercicio = models.SmallIntegerField()
    secuencia_evento = models.BigIntegerField()

    class Meta:
        managed = False
        db_table = "evento_capital"


def _campos_columnas():
    campos = {}
    for n in COLUMNAS:
        campos[campo_monto(n)] = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
        campos[campo_factor(n)] = models.DecimalField(max_digits=9, decimal_places=8, default=0)
    return campos


class _CamposCalificacion(models.Model):
    fecha_pago = models.DateField()
    descripcion = models.CharField(max_length=200, null=True, blank=True)
    numero_dividendo = models.BigIntegerField(default=0)
    tipo_sociedad = models.CharField(max_length=1, null=True, blank=True,
                                     choices=[("A", "Abierta"), ("C", "Cerrada")])
    valor_historico = models.DecimalField(max_digits=18, decimal_places=8, null=True, blank=True)
    factor_actualizacion = models.DecimalField(max_digits=12, decimal_places=8, default=0)
    isfut = models.BooleanField(default=False)
    origen = models.CharField(max_length=7, choices=ORIGENES)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_ultima_modificacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def montos(self):
        return {n: getattr(self, campo_monto(n)) for n in COLUMNAS}

    def factores(self):
        return {n: getattr(self, campo_factor(n)) for n in COLUMNAS}

    @property
    def lista_factores(self):
        return [getattr(self, campo_factor(n)) for n in COLUMNAS]

    @property
    def llave(self):
        from auditoria.servicios import llave_registro
        return llave_registro(self)


for _nombre, _campo in _campos_columnas().items():
    _campo.contribute_to_class(_CamposCalificacion, _nombre)


class Calificacion(_CamposCalificacion):
    id = models.BigAutoField(primary_key=True)
    evento = models.ForeignKey(EventoCapital, on_delete=models.DO_NOTHING, db_column="evento_id")
    corredor = models.ForeignKey(Corredor, null=True, blank=True, on_delete=models.DO_NOTHING,
                                 db_column="corredor_id")
    carga = models.ForeignKey("carga_masiva.CargaMasiva", null=True, blank=True,
                              on_delete=models.DO_NOTHING, db_column="carga_id")

    class Meta:
        managed = False
        db_table = "calificacion"


class CalificacionVigente(_CamposCalificacion):
    """Vista: la calificación del corredor si existe; si no, la de la Bolsa (RN-01)."""

    id = models.BigIntegerField(primary_key=True)
    evento = models.ForeignKey(EventoCapital, on_delete=models.DO_NOTHING, db_column="evento_id",
                               related_name="+")
    corredor = models.ForeignKey(Corredor, null=True, blank=True, on_delete=models.DO_NOTHING,
                                 db_column="corredor_id", related_name="+")
    carga = models.ForeignKey("carga_masiva.CargaMasiva", null=True, blank=True,
                              on_delete=models.DO_NOTHING, db_column="carga_id", related_name="+")

    class Meta:
        managed = False
        db_table = "calificacion_vigente"
