from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class CalificacionLocal(models.Model):
    nemotecnico = models.CharField(max_length=30)
    periodo = models.CharField(max_length=10)
    factor = models.DecimalField(
        max_digits=20,
        decimal_places=8,
        validators=[MinValueValidator(0)],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "calificación local"
        verbose_name_plural = "calificaciones locales"

    @property
    def codigo(self):
        return f"CAL-{self.pk:03d}"

    def __str__(self):
        return f"{self.codigo} - {self.nemotecnico} ({self.periodo})"


class ImportacionCSV(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="importaciones_csv",
    )
    nombre_archivo = models.CharField(max_length=255)
    separador = models.CharField(max_length=1)
    encabezados = models.JSONField()
    filas = models.JSONField()
    cantidad_filas = models.PositiveIntegerField()
    tamano_bytes = models.PositiveIntegerField()
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en", "-id"]
        verbose_name = "importación CSV"
        verbose_name_plural = "importaciones CSV"

    def __str__(self):
        return f"{self.nombre_archivo} ({self.cantidad_filas} filas)"


class LogAuditoria(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos_auditoria",
    )
    accion = models.CharField(max_length=20)
    modulo = models.CharField(max_length=40)
    objeto_id = models.CharField(max_length=64, blank=True)
    descripcion = models.TextField()
    valores_anteriores = models.JSONField(null=True, blank=True)
    valores_nuevos = models.JSONField(null=True, blank=True)
    fecha_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_hora", "-id"]
        verbose_name = "registro de auditoría"
        verbose_name_plural = "registros de auditoría"

    def __str__(self):
        return f"{self.fecha_hora:%Y-%m-%d %H:%M:%S} {self.accion} {self.modulo}"
