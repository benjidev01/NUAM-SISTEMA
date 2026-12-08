import uuid
from datetime import date
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from .catalog import MARKETS


class Broker(models.Model):
    name = models.CharField(max_length=100, unique=True)


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    broker = models.ForeignKey(Broker, on_delete=models.PROTECT)
    role = models.CharField(max_length=12, choices=[('editor', 'Operador'), ('admin', 'Administrador'), ('auditor', 'Auditor')])


class Instrument(models.Model):
    symbol = models.CharField(max_length=50, unique=True)
    market = models.CharField(max_length=30, choices=[(value, value) for value in MARKETS])

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(market__in=MARKETS), name='valid_instrument_market')]


class Qualification(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # NULL identifies official source data, visible but read-only for every broker.
    broker = models.ForeignKey(Broker, null=True, blank=True, on_delete=models.PROTECT)
    instrument = models.ForeignKey(Instrument, on_delete=models.PROTECT)
    year = models.PositiveSmallIntegerField()
    sequence = models.PositiveIntegerField()
    mode = models.CharField(max_length=8, choices=[('amounts', 'Montos'), ('factors', 'Factores')])
    payment_date = models.DateField(default=date.today)
    dividend = models.DecimalField(max_digits=24, decimal_places=8, default=0)
    historical_value = models.DecimalField(max_digits=24, decimal_places=8, default=0)
    description = models.CharField(max_length=500, default='Evento de dividendo')
    isfut = models.BooleanField(default=False)
    update_factor = models.DecimalField(max_digits=24, decimal_places=8, default=0)
    source = models.CharField(max_length=8, default='manual', choices=[('manual', 'Manual'), ('archivo', 'Archivo')])
    deleted = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['broker', 'instrument', 'year', 'sequence'], name='unique_broker_event'),
            models.UniqueConstraint(fields=['instrument', 'year', 'sequence'], condition=Q(broker__isnull=True), name='unique_official_event'),
            models.CheckConstraint(condition=Q(year__gte=1900, year__lte=2200), name='valid_year'),
            models.CheckConstraint(condition=Q(broker__isnull=True) | Q(sequence__gt=10000), name='local_sequence_gt_10000'),
            models.CheckConstraint(condition=Q(dividend__gte=0, historical_value__gte=0), name='nonnegative_event_amounts'),
            models.CheckConstraint(condition=Q(update_factor__gte=0), name='nonnegative_update_factor'),
        ]
        indexes = [models.Index(fields=['broker', 'year', 'deleted']), models.Index(fields=['instrument', 'year', 'sequence'])]


class FactorDetail(models.Model):
    # The UNIQUE(qualification, column) index already covers lookups by the
    # qualification prefix. Keep the FK constraint without a duplicate index.
    qualification = models.ForeignKey(Qualification, on_delete=models.CASCADE, related_name='details', db_index=False)
    column = models.PositiveSmallIntegerField()
    amount = models.DecimalField(max_digits=24, decimal_places=8, null=True)
    factor = models.DecimalField(max_digits=12, decimal_places=8)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['qualification', 'column'], name='unique_detail_column'),
            models.CheckConstraint(condition=Q(column__gte=8, column__lte=37), name='column_8_to_37'),
            models.CheckConstraint(condition=Q(factor__gte=0), name='nonnegative_factor'),
            models.CheckConstraint(condition=Q(factor__lte=1), name='factor_at_most_one'),
            models.CheckConstraint(condition=Q(amount__isnull=True) | Q(amount__gte=0), name='nonnegative_amount'),
        ]


class ImportBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    broker = models.ForeignKey(Broker, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    filename = models.CharField(max_length=120)
    sha256 = models.CharField(max_length=64)
    original = models.BinaryField()
    rows = models.JSONField(default=list)
    errors = models.JSONField(default=list)
    confirmed = models.BooleanField(default=False)


class AppendOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError('La auditoría no admite cambios.')

    def delete(self):
        raise ValidationError('La auditoría no admite eliminación.')


class AuditEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    broker = models.ForeignKey(Broker, on_delete=models.PROTECT)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    at = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=20)
    record_id = models.UUIDField()
    before = models.JSONField(null=True)
    after = models.JSONField(null=True)
    batch = models.ForeignKey(ImportBatch, null=True, on_delete=models.PROTECT)
    objects = AppendOnlyQuerySet.as_manager()

    class Meta:
        indexes = [models.Index(fields=['broker', '-at'])]

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError('La auditoría no admite cambios.')
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError('La auditoría no admite eliminación.')
