from django.db import connection, transaction
from django.utils import timezone
from datetime import date
from decimal import Decimal
import csv
import io
import json
from rest_framework.exceptions import ValidationError
from .domain import decimal_value, details_from_payload
from .catalog import MARKETS
from .models import AuditEvent, FactorDetail, Instrument, Qualification


def record_json(record):
    details = getattr(record, '_serialized_details', None)
    if details is None:
        details = [{'column': d.column, 'amount': format(d.amount, '.8f') if d.amount is not None else None, 'factor': format(d.factor, '.8f')} for d in sorted(record.details.all(), key=lambda d: d.column)]
    return {'id': str(record.pk), 'instrument': record.instrument.symbol, 'market': record.instrument.market, 'year': record.year, 'sequence': record.sequence, 'payment_date': record.payment_date.isoformat(), 'dividend': format(record.dividend, '.8f'), 'historical_value': format(record.historical_value, '.8f'), 'description': record.description, 'isfut': record.isfut, 'update_factor': format(record.update_factor, '.8f'), 'mode': record.mode, 'source': 'bolsa' if record.broker_id is None else record.source, 'origin': 'Oficial' if record.broker_id is None else 'Local', 'deleted': record.deleted, 'updated_at': record.updated_at.isoformat(), 'details': details}


def validate_payload(data):
    if not isinstance(data, dict) or set(data) - {'instrument', 'market', 'year', 'sequence', 'mode', 'values', 'payment_date', 'dividend', 'historical_value', 'description', 'isfut', 'update_factor', 'factor_overrides'}:
        raise ValidationError('Campos desconocidos. La corredora se obtiene desde la sesión.')
    symbol = data.get('instrument', '')
    market = data.get('market')
    if not isinstance(symbol, str) or not symbol or len(symbol) > 50 or not symbol.isascii() or not all(c.isalnum() or c in '.-_' for c in symbol):
        raise ValidationError('Nemotécnico inválido: utiliza letras, números, punto, guion o guion bajo.')
    if market not in MARKETS:
        raise ValidationError('Mercado inválido.')
    try:
        year, sequence = int(str(data['year'])), int(str(data['sequence']))
    except (KeyError, ValueError, TypeError):
        raise ValidationError('Ejercicio y secuencia deben ser enteros.')
    if not 1900 <= year <= 2200 or not 10000 < sequence <= 2147483647:
        raise ValidationError('Ejercicio fuera de rango o secuencia no mayor a 10000.')
    try:
        payment_date = date.fromisoformat(data.get('payment_date', ''))
        if not 1900 <= payment_date.year <= 2200:
            raise ValueError()
    except (ValueError, TypeError):
        raise ValidationError('Fecha de pago inválida: usa AAAA-MM-DD.')
    for key in ['dividend', 'historical_value', 'update_factor']:
        decimal_value(data.get(key, '0') if key == 'update_factor' else data.get(key), Decimal('9999999999999999.99999999'))
    description = data.get('description')
    if not isinstance(description, str) or not description.strip() or len(description) > 500 or description.lstrip().startswith(('=', '+', '-', '@')):
        raise ValidationError('Descripción requerida, hasta 500 caracteres y sin fórmulas de planilla.')
    if not isinstance(data.get('isfut', False), bool):
        raise ValidationError('ISFUT debe ser verdadero o falso.')
    details = details_from_payload(data)
    return symbol.upper(), market, year, sequence, details


@transaction.atomic
def save_record(user, data, record=None, batch=None, upsert=False):
    symbol, market, year, sequence, details = validate_payload(data)
    instrument, _ = Instrument.objects.get_or_create(symbol=symbol, defaults={'market': market})
    if instrument.market != market:
        raise ValidationError('El mercado no coincide con el instrumento existente.')
    broker = user.profile.broker
    if record and not upsert and (record.instrument.symbol, record.instrument.market, record.year, record.sequence) != (symbol, market, year, sequence):
        raise ValidationError('La llave del evento no se cambia al modificar. Crea un nuevo evento.')
    if upsert:
        record = Qualification.objects.select_for_update().filter(broker=broker, instrument=instrument, year=year, sequence=sequence).first()
    before = record_json(record) if record else None
    if record and (record.broker_id != broker.pk):
        raise ValidationError('No se puede modificar este registro.')
    if record is None:
        record = Qualification(broker=broker)
    record.instrument = instrument
    record.year, record.sequence, record.mode, record.deleted = year, sequence, data['mode'], False
    record.payment_date = date.fromisoformat(data['payment_date'])
    record.dividend, record.historical_value = Decimal(data['dividend']), Decimal(data['historical_value'])
    record.description = data['description'].strip()
    record.isfut = data.get('isfut', False)
    record.update_factor = Decimal(data.get('update_factor', '0'))
    record.source = 'archivo' if batch else 'manual'
    record.save()
    record.details.all().delete()
    FactorDetail.objects.bulk_create([FactorDetail(qualification=record, **d) for d in details])
    after = record_json(record)
    AuditEvent.objects.create(broker=broker, user=user, action='actualizar' if before else 'crear', record_id=record.pk, before=before, after=after, batch=batch)
    return after


@transaction.atomic
def delete_record(user, record):
    before = record_json(record)
    record.deleted = True
    record.save(update_fields=['deleted', 'updated_at'])
    AuditEvent.objects.create(broker=user.profile.broker, user=user, action='eliminar', record_id=record.pk, before=before, after=record_json(record))


def _copy_factor_details(rows):
    # Only generated UUIDs, column numbers and canonical validated decimals enter
    # COPY data. The SQL identifiers are fixed; CSV text never becomes SQL.
    with connection.cursor() as cursor:
        with cursor.cursor.copy('COPY core_factordetail (qualification_id, "column", amount, factor) FROM STDIN') as writer:
            for offset in range(0, len(rows), 10000):
                writer.write(''.join(
                    f'{record_id}\t{column}\t{amount if amount is not None else chr(92) + "N"}\t{factor}\n'
                    for record_id, column, amount, factor in rows[offset:offset + 10000]
                ))


def _copy_audit_events(events):
    # CSV quoting protects tabs, newlines, quotes and backslashes in descriptions
    # and JSON. Only values are streamed; SQL and column names are fixed.
    with connection.cursor() as cursor:
        with cursor.cursor.copy('COPY core_auditevent (id, broker_id, user_id, at, action, record_id, "before", "after", batch_id) FROM STDIN WITH (FORMAT CSV, NULL \'\\N\')') as writer:
            for offset in range(0, len(events), 1000):
                stream = io.StringIO(newline='')
                output = csv.writer(stream, lineterminator='\n')
                for event in events[offset:offset + 1000]:
                    output.writerow([
                        str(event.pk), event.broker_id, event.user_id,
                        timezone.now().isoformat(), event.action, str(event.record_id),
                        json.dumps(event.before, ensure_ascii=False) if event.before is not None else '\\N',
                        json.dumps(event.after, ensure_ascii=False), str(event.batch_id),
                    ])
                writer.write(stream.getvalue())


def _copy_new_qualifications(records):
    with connection.cursor() as cursor:
        with cursor.cursor.copy('COPY core_qualification (id, broker_id, instrument_id, year, sequence, mode, payment_date, dividend, historical_value, description, isfut, update_factor, source, deleted, updated_at) FROM STDIN WITH (FORMAT CSV)') as writer:
            for offset in range(0, len(records), 2000):
                stream = io.StringIO(newline='')
                output = csv.writer(stream, lineterminator='\n')
                for record in records[offset:offset + 2000]:
                    output.writerow([
                        str(record.pk), record.broker_id, record.instrument_id,
                        record.year, record.sequence, record.mode, record.payment_date.isoformat(),
                        record.dividend, record.historical_value, record.description,
                        record.isfut, record.update_factor, record.source, record.deleted,
                        record.updated_at.isoformat(),
                    ])
                writer.write(stream.getvalue())


@transaction.atomic
def save_batch(user, rows, batch):
    """Validate the whole batch, then write related objects in bounded groups."""
    validated = [(row['data'], validate_payload(row['data'])) for row in rows]
    markets = {}
    keys = set()
    for _, (symbol, market, year, sequence, _) in validated:
        if (symbol in markets and markets[symbol] != market) or (symbol, year, sequence) in keys:
            raise ValidationError('Mercado incompatible o llave repetida en el archivo.')
        markets[symbol] = market
        keys.add((symbol, year, sequence))
    Instrument.objects.bulk_create(
        [Instrument(symbol=symbol, market=market) for symbol, market in markets.items()],
        ignore_conflicts=True, batch_size=500,
    )
    instruments = {i.symbol: i for i in Instrument.objects.filter(symbol__in=markets)}
    if any(instruments[symbol].market != market for symbol, market in markets.items()):
        raise ValidationError('El mercado no coincide con el instrumento existente.')
    broker = user.profile.broker
    stored = Qualification.objects.select_for_update().filter(
        broker=broker, instrument_id__in=[i.pk for i in instruments.values()],
    ).select_related('instrument').prefetch_related('details')
    existing = {(r.instrument.symbol, r.year, r.sequence): r for r in stored}
    now = timezone.now()
    creates, updates, details, audits, records = [], [], [], [], []
    for data, (symbol, market, year, sequence, values) in validated:
        record = existing.get((symbol, year, sequence))
        before = record_json(record) if record else None
        if record is None:
            record = Qualification(broker=broker)
            creates.append(record)
        else:
            updates.append(record)
        record.instrument = instruments[symbol]
        record.year, record.sequence = year, sequence
        record.mode, record.deleted, record.source = data['mode'], False, 'archivo'
        record.payment_date = date.fromisoformat(data['payment_date'])
        record.dividend = Decimal(data['dividend'])
        record.historical_value = Decimal(data['historical_value'])
        record.description = data['description'].strip()
        record.isfut = data.get('isfut', False)
        record.update_factor = Decimal(data.get('update_factor', '0'))
        record.updated_at = now
        record_id = str(record.pk)
        details.extend((record_id, value['column'], value['amount'], value['factor']) for value in values)
        record._serialized_details = values
        records.append((record, before))
    _copy_new_qualifications(creates)
    Qualification.objects.bulk_update(updates, [
        'mode', 'deleted', 'source', 'payment_date', 'dividend', 'historical_value',
        'description', 'isfut', 'update_factor', 'updated_at',
    ], batch_size=250)
    if updates:
        FactorDetail.objects.filter(qualification_id__in=[r.pk for r in updates]).delete()
    _copy_factor_details(details)
    for record, before in records:
        audits.append(AuditEvent(
            broker=broker, user=user, action='actualizar' if before else 'crear',
            record_id=record.pk, before=before, after=record_json(record), batch=batch,
        ))
    _copy_audit_events(audits)
