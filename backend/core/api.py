import csv
import hashlib
import io
import math
import logging
from pathlib import Path
from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.db.models import Exists, OuterRef, Q
from django.db.models import CharField
from django.db.models.functions import Cast, JSONObject
from django.contrib.postgres.expressions import ArraySubquery
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.views import exception_handler as drf_exception_handler
from .domain import details_from_payload
from .catalog import MARKETS
from .csv_formats import TEACHER_HEADERS, teacher_row
from .models import AuditEvent, FactorDetail, ImportBatch, Instrument, Profile, Qualification
from .services import delete_record, record_json, save_record, save_batch, validate_payload

CSV_METADATA = ['instrument', 'market', 'year', 'sequence', 'payment_date', 'dividend', 'historical_value', 'description', 'isfut', 'update_factor', 'mode']
CSV_HEADERS = CSV_METADATA + [f'c{i}' for i in range(8, 38)]
MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 10000


def exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is not None:
        return response
    if isinstance(exc, IntegrityError):
        from rest_framework.response import Response
        return Response({'detail': 'La llave ya existe o los datos incumplen una restricción.'}, status=409)
    logging.getLogger('nuam').exception('Error interno en API; no se registran credenciales ni cuerpo de solicitud.')
    from rest_framework.response import Response
    return Response({'detail': 'No se pudo completar la operación. Contacta al responsable del sistema.'}, status=500)


def identity(user):
    return {'username': user.username, 'broker': user.profile.broker.name, 'role': user.profile.role}


@ensure_csrf_cookie
@require_http_methods(['GET'])
def session_view(request):
    token = get_token(request)
    return JsonResponse({'user': identity(request.user) if request.user.is_authenticated and Profile.objects.filter(user=request.user).exists() else None, 'csrfToken': token})


@csrf_protect
@require_http_methods(['POST'])
def login_view(request):
    import json
    key = 'login:' + hashlib.sha256(request.META.get('REMOTE_ADDR', '').encode()).hexdigest()
    if cache.get(key, 0) >= 10:
        return JsonResponse({'detail': 'Demasiados intentos. Espera cinco minutos.'}, status=429)
    try:
        data = json.loads(request.body)
        username, password = data['username'], data['password']
        if not isinstance(username, str) or not isinstance(password, str) or len(username) > 150 or len(password) > 256:
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        return JsonResponse({'detail': 'Solicitud inválida.'}, status=400)
    user = authenticate(request, username=username, password=password)
    if user is None or not Profile.objects.filter(user=user).exists():
        cache.set(key, cache.get(key, 0) + 1, 300)
        return JsonResponse({'detail': 'Usuario o contraseña incorrectos.'}, status=401)
    cache.delete(key)
    login(request, user)
    return JsonResponse({'user': identity(user), 'csrfToken': get_token(request)})


@api_view(['POST'])
def logout_view(request):
    logout(request)
    return JsonResponse({'detail': 'Sesión cerrada.'})


def broker_for(request, write=False):
    try:
        profile = request.user.profile
    except Profile.DoesNotExist:
        raise PermissionDenied('La cuenta no tiene corredora asignada.')
    if write and profile.role not in ('editor', 'admin'):
        logging.getLogger('nuam').warning('Escritura denegada user_id=%s broker_id=%s role=%s', request.user.pk, profile.broker_id, profile.role)
        raise PermissionDenied('El auditor solo puede consultar.')
    return profile.broker


def visible_records(broker):
    # Override official records by a live local key BEFORE applying filters/pagination.
    override = Qualification.objects.filter(broker=broker, deleted=False, instrument_id=OuterRef('instrument_id'), year=OuterRef('year'), sequence=OuterRef('sequence'))
    details = FactorDetail.objects.filter(qualification_id=OuterRef('pk')).order_by('column').values(
        item=JSONObject(column='column', amount=Cast('amount', CharField()), factor=Cast('factor', CharField())),
    )
    return Qualification.objects.annotate(local_override=Exists(override), _serialized_details=ArraySubquery(details)).filter(deleted=False).filter(Q(broker=broker) | Q(broker__isnull=True, local_override=False)).select_related('instrument')


def paginated(request, queryset, serializer, default=25):
    try:
        page = max(1, int(request.query_params.get('page', 1)))
        size = min(100, max(1, int(request.query_params.get('page_size', default))))
    except ValueError:
        raise ValidationError('Paginación inválida.')
    count = queryset.count()
    return JsonResponse({'count': count, 'page': page, 'pages': max(1, math.ceil(count / size)), 'results': [serializer(r) for r in queryset[(page-1)*size:page*size]]})


@api_view(['GET', 'POST'])
def qualifications(request):
    broker = broker_for(request, write=request.method == 'POST')
    if request.method == 'POST':
        return JsonResponse(save_record(request.user, request.data), status=201)
    records = visible_records(broker)
    if market := request.query_params.get('market'):
        if market not in MARKETS:
            raise ValidationError('Mercado inválido.')
        records = records.filter(instrument__market=market)
    if year := request.query_params.get('year'):
        if not year.isdigit() or not 1900 <= int(year) <= 2200:
            raise ValidationError('Ejercicio inválido.')
        records = records.filter(year=year)
    if origin := request.query_params.get('origin'):
        if origin not in ('Oficial', 'Local'):
            raise ValidationError('Origen inválido.')
        records = records.filter(broker__isnull=(origin == 'Oficial'))
    if query := request.query_params.get('q'):
        records = records.filter(instrument__symbol__icontains=query[:100])
    return paginated(request, records.order_by('-year', 'instrument__symbol', 'sequence'), record_json)


def own_record(request, record_id, write=False):
    broker = broker_for(request, write=write)
    try:
        return Qualification.objects.select_for_update().select_related('instrument').get(pk=record_id, broker=broker, deleted=False)
    except Qualification.DoesNotExist:
        logging.getLogger('nuam').warning('Acceso denegado user_id=%s broker_id=%s qualification_id=%s', request.user.pk, broker.pk, record_id)
        raise PermissionDenied('Registro no disponible para esta cuenta.')


@api_view(['GET', 'PUT'])
@transaction.atomic
def qualification_detail(request, record_id):
    if request.method == 'GET':
        try:
            return JsonResponse(record_json(visible_records(broker_for(request)).get(pk=record_id)))
        except Qualification.DoesNotExist:
            logging.getLogger('nuam').warning('Acceso denegado user_id=%s qualification_id=%s', request.user.pk, record_id)
            raise PermissionDenied('Registro no disponible para esta cuenta.')
    return JsonResponse(save_record(request.user, request.data, record=own_record(request, record_id, write=True)))


@api_view(['POST'])
@transaction.atomic
def qualification_delete(request, record_id):
    if request.data != {'confirm': True}:
        raise ValidationError('Debes confirmar la eliminación.')
    delete_record(request.user, own_record(request, record_id, write=True))
    return JsonResponse({'detail': 'Ajuste eliminado. El registro oficial permanece disponible.'})


@api_view(['POST'])
def calculate_view(request):
    broker_for(request, write=True)
    return JsonResponse({'details': details_from_payload(request.data)})


@api_view(['GET'])
def audit_view(request):
    records = AuditEvent.objects.filter(broker=broker_for(request)).select_related('user', 'batch').order_by('-at')
    return paginated(request, records, lambda r: {'id': str(r.pk), 'at': r.at.isoformat(), 'user': r.user.username, 'action': r.action, 'record_id': str(r.record_id), 'before': r.before, 'after': r.after, 'batch': str(r.batch_id) if r.batch_id else None})


@api_view(['POST'])
def import_preview(request):
    broker = broker_for(request, write=True)
    uploaded = request.FILES.get('file')
    if not uploaded or not uploaded.name.lower().endswith('.csv') or uploaded.size > MAX_BYTES:
        raise ValidationError('Selecciona un archivo .csv de hasta 8 MiB.')
    content = uploaded.read(MAX_BYTES + 1)
    try:
        text = content.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ValidationError('El archivo debe usar UTF-8.')
    if '\x00' in text:
        raise ValidationError('El archivo contiene caracteres inválidos.')
    try:
        separator = ';' if text.splitlines() and text.splitlines()[0].count(';') > text.splitlines()[0].count(',') else ','
        reader = csv.reader(io.StringIO(text, newline=''), delimiter=separator, strict=True)
        headers = next(reader, [])
        is_teacher = headers == TEACHER_HEADERS
        if headers not in (CSV_HEADERS, TEACHER_HEADERS):
            raise ValidationError({'headers': 'Encabezados incorrectos.', 'expected': CSV_HEADERS})
        rows, errors, keys, preview_rows = [], [], set(), []
        instrument_markets = dict(Instrument.objects.values_list('symbol', 'market'))
        for index, cells in enumerate(reader, start=2):
            if index > MAX_ROWS + 1:
                raise ValidationError('Máximo 10000 filas de datos.')
            if len(cells) != len(headers):
                errors.append({'row': index, 'detail': 'La cantidad de columnas es incorrecta.'})
                continue
            try:
                if is_teacher:
                    data = teacher_row(cells)
                else:
                    data = dict(zip(CSV_METADATA, cells[:len(CSV_METADATA)]))
                    data['values'] = cells[len(CSV_METADATA):]
                    if data['isfut'].lower() not in ('true', 'false', '1', '0'):
                        raise ValidationError('ISFUT debe ser true, false, 1 o 0.')
                    data['isfut'] = data['isfut'].lower() in ('true', '1')
                symbol, market, year, sequence, details = validate_payload(data)
                if symbol in instrument_markets and instrument_markets[symbol] != market:
                    raise ValidationError('El mercado no coincide con el instrumento existente o con otra fila del archivo.')
                instrument_markets[symbol] = market
                key = (symbol, year, sequence)
                if key in keys:
                    raise ValidationError('Llave repetida dentro del archivo.')
                keys.add(key)
                rows.append({'row': index, 'data': data})
                preview_rows.append({'row': index, 'data': data, 'details': details})
            except ValidationError as exc:
                errors.append({'row': index, 'detail': exc.detail})
    except csv.Error:
        raise ValidationError('CSV mal formado: revisa comillas y separadores.')
    if not rows and not errors:
        raise ValidationError('El archivo no tiene filas de datos.')
    batch = ImportBatch.objects.create(broker=broker, user=request.user, filename=Path(uploaded.name).name[:120], original=content, sha256=hashlib.sha256(content).hexdigest(), rows=rows, errors=errors)
    return JsonResponse({'id': str(batch.pk), 'sha256': batch.sha256, 'count': len(rows), 'errors': errors, 'preview': preview_rows, 'format': 'docente' if is_teacher else 'grupo', 'policy': 'Todo o nada. No se confirma si existe algún error.'})


@api_view(['POST'])
@transaction.atomic
def import_confirm(request, batch_id):
    from rest_framework.exceptions import NotFound
    broker = broker_for(request, write=True)
    try:
        batch = ImportBatch.objects.select_for_update().get(pk=batch_id, broker=broker, user=request.user)
    except ImportBatch.DoesNotExist:
        raise NotFound('Carga no disponible.')
    if batch.errors:
        raise ValidationError('Corrige el archivo y vuelve a previsualizar. No se guardó ninguna calificación.')
    if batch.confirmed:
        return JsonResponse({'count': len(batch.rows), 'detail': 'Esta carga ya estaba confirmada. No se repitieron cambios.'})
    save_batch(request.user, batch.rows, batch)
    batch.confirmed = True
    batch.save(update_fields=['confirmed'])
    return JsonResponse({'count': len(batch.rows), 'detail': 'Carga confirmada sin duplicados.'})


@api_view(['GET'])
def import_original(request, batch_id):
    from rest_framework.exceptions import NotFound
    try:
        batch = ImportBatch.objects.get(pk=batch_id, broker=broker_for(request))
    except ImportBatch.DoesNotExist:
        raise NotFound('Archivo no disponible.')
    response = HttpResponse(bytes(batch.original), content_type='application/octet-stream')
    response['Content-Disposition'] = 'attachment; filename="original.csv"'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
