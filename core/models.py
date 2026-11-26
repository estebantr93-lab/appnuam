"""Corredor y Usuario sobre las tablas del esquema (db/nuam_esquema_bd.sql)."""
from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class Corredor(models.Model):
    id = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        managed = False
        db_table = "corredor"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class UsuarioManager(BaseUserManager):
    def create_user(self, nombre_usuario, password, rol, corredor=None):
        usuario = self.model(nombre_usuario=nombre_usuario, rol=rol, corredor=corredor)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario


class Usuario(AbstractBaseUser):
    CONSULTOR = "CONSULTOR"
    OPERADOR = "OPERADOR"
    SUPERVISOR = "SUPERVISOR"
    ADMINISTRADOR = "ADMINISTRADOR"
    ROLES = [
        (CONSULTOR, "Consultor"),
        (OPERADOR, "Operador"),
        (SUPERVISOR, "Supervisor"),
        (ADMINISTRADOR, "Administrador nuam"),
    ]

    id = models.AutoField(primary_key=True)
    corredor = models.ForeignKey(
        Corredor, null=True, blank=True, on_delete=models.DO_NOTHING,
        db_column="corredor_id", related_name="usuarios",
    )
    nombre_usuario = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=255, db_column="contrasena_hash")
    rol = models.CharField(max_length=13, choices=ROLES)
    is_active = models.BooleanField(default=True, db_column="activo")
    intentos_fallidos = models.SmallIntegerField(default=0)
    bloqueado_hasta = models.DateTimeField(null=True, blank=True)
    last_login = None  # el esquema no tiene esta columna

    USERNAME_FIELD = "nombre_usuario"
    REQUIRED_FIELDS = ["rol"]

    objects = UsuarioManager()

    class Meta:
        managed = False
        db_table = "usuario"
        ordering = ["nombre_usuario"]

    def __str__(self):
        return self.nombre_usuario

    @property
    def activo(self):
        return self.is_active

    @property
    def bloqueado(self):
        return self.intentos_fallidos >= settings.MAX_INTENTOS_FALLIDOS
