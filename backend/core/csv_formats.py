"""Adaptadores explícitos: formato del grupo y ejemplo docente del AAI."""
import re
from datetime import datetime
from rest_framework.exceptions import ValidationError

TEACHER_METADATA = ['tipo_carga', 'ejercicio', 'mercado', 'instrumento', 'fecha_pago', 'secuencia', 'numero_dividendo', 'valor_historico', 'descripcion']
TEACHER_HEADERS = TEACHER_METADATA + [f'c{i}' for i in range(8, 38)]


def teacher_row(cells):
    source = dict(zip(TEACHER_HEADERS, cells))
    if source['tipo_carga'] not in ('MONTOS', 'FACTORES'):
        raise ValidationError('tipo_carga debe ser MONTOS o FACTORES, en mayúsculas.')
    market = {'ACN': 'Acciones', 'CFI': 'CFI', 'FM': 'Fondos mutuos'}.get(source['mercado'])
    if market is None:
        raise ValidationError('mercado debe ser ACN, CFI o FM.')
    if not re.fullmatch(r'\d{2}-\d{2}-\d{4}', source['fecha_pago']):
        raise ValidationError('fecha_pago debe usar DD-MM-AAAA.')
    try:
        payment = datetime.strptime(source['fecha_pago'], '%d-%m-%Y').date().isoformat()
    except ValueError:
        raise ValidationError('fecha_pago no existe en el calendario.')
    if not re.fullmatch(r'\d{1,10}', source['numero_dividendo']):
        raise ValidationError('numero_dividendo debe ser un entero no negativo de hasta 10 dígitos.')

    def number(text):
        if not re.fullmatch(r'\d+(?:,\d{1,8})?', text):
            raise ValidationError('Los decimales del formato docente usan coma, sin separador de miles, hasta ocho posiciones y sin negativos.')
        return text.replace(',', '.')

    return {'instrument': source['instrumento'], 'market': market, 'year': source['ejercicio'], 'sequence': source['secuencia'], 'payment_date': payment, 'dividend': source['numero_dividendo'], 'historical_value': number(source['valor_historico']), 'description': source['descripcion'], 'isfut': False, 'update_factor': '0', 'mode': 'amounts' if source['tipo_carga'] == 'MONTOS' else 'factors', 'values': [number(source[f'c{i}']) for i in range(8, 38)]}
