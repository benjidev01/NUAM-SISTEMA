from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from rest_framework.exceptions import ValidationError
from functools import lru_cache

COLUMNS = range(8, 38)
QUANTUM = Decimal('0.00000001')


def decimal_value(value, maximum):
    # Strings prevent an intermediate binary float from entering the calculation.
    if not isinstance(value, str) or len(value) > 40:
        raise ValidationError('Los valores decimales deben enviarse como texto.')
    return _decimal_text(value, maximum)


@lru_cache(maxsize=4096)
def _decimal_text(value, maximum):
    # Decimal is immutable; the bound is part of the cache key. Invalid values
    # still raise ValidationError and are never cached.
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise ValidationError('Número decimal inválido.')
    if not number.is_finite() or number < 0 or number > maximum or number.as_tuple().exponent < -8:
        raise ValidationError('Valor fuera de rango o con más de ocho decimales.')
    return number


def validate_details(mode, values):
    if mode not in ('amounts', 'factors'):
        raise ValidationError('Elige montos o factores.')
    if not isinstance(values, list) or len(values) != 30:
        raise ValidationError('Se requieren exactamente 30 columnas, de la 8 a la 37.')
    if any(not isinstance(value, str) or len(value) > 40 for value in values):
        raise ValidationError('Los valores decimales deben enviarse como texto.')
    # The result contains no user or broker data. Cache only immutable validated
    # numeric vectors; return fresh dictionaries so an override cannot leak into
    # another request. The bounded cache is also safe for repeated zero columns.
    return [dict(column=column, amount=amount, factor=factor) for column, amount, factor in _validated_vector(mode, tuple(values))]


@lru_cache(maxsize=128)
def _validated_vector(mode, values):
    maximum = Decimal('9999999999999999.99999999') if mode == 'amounts' else Decimal('1')
    numbers = [decimal_value(value, maximum) for value in values]
    if mode == 'amounts':
        denominator = sum(numbers[:12])
        if denominator == 0:
            raise ValidationError('La suma de montos 8 a 19 debe ser mayor a cero.')
        # Half-up matches the HDU example. The strict sum is checked after rounding.
        zero = Decimal('0.00000000')
        factors = [(value / denominator).quantize(QUANTUM, rounding=ROUND_HALF_UP) if value else zero for value in numbers]
    else:
        factors = [value.quantize(QUANTUM) for value in numbers]
    if any(value > Decimal('1') for value in factors):
        raise ValidationError('Ningún factor puede superar 1.')
    if sum(factors[:12]) > Decimal('1'):
        raise ValidationError('La suma de factores de las columnas 8 a 19 no puede superar 1.')
    return tuple((col, format(numbers[i], '.8f') if mode == 'amounts' else None, format(factors[i], '.8f')) for i, col in enumerate(COLUMNS))


def details_from_payload(data):
    details = validate_details(data.get('mode'), data.get('values'))
    override = data.get('factor_overrides')
    if override is not None:
        if data.get('mode') != 'amounts':
            raise ValidationError('Los ajustes de factores requieren conservar el ingreso por montos.')
        adjusted = validate_details('factors', override)
        for original, adjustment in zip(details, adjusted):
            original['factor'] = adjustment['factor']
    return details
