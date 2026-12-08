import csv
import io
from decimal import Decimal
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, IntegrityError, connection, transaction
from django.test import TestCase, TransactionTestCase, Client
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient
from .api import CSV_HEADERS, CSV_METADATA
from .domain import validate_details
from .models import AuditEvent, Broker, FactorDetail, ImportBatch, Instrument, Profile, Qualification
from .services import save_record


def payload(**changes):
    data = {'instrument': 'CHILE', 'market': 'Acciones', 'year': '2026', 'sequence': '10001', 'payment_date': '2026-11-30', 'dividend': '1', 'historical_value': '100', 'description': 'Dividendo de prueba', 'isfut': False, 'update_factor': '0', 'mode': 'amounts', 'values': ['192770580', '64161878', '0', '111812860'] + ['0'] * 26}
    data.update(changes)
    return data


def csv_file(rows, name='prueba.csv'):
    stream = io.StringIO(newline=''); writer = csv.writer(stream); writer.writerow(CSV_HEADERS)
    for row in rows:
        writer.writerow([row[h] for h in CSV_METADATA] + row['values'])
    return SimpleUploadedFile(name, stream.getvalue().encode('utf-8'), content_type='text/csv')


class DomainTests(TestCase):
    def test_decimal_cache_keeps_bounds_and_input_validation(self):
        from .domain import decimal_value
        self.assertEqual(decimal_value('2', Decimal('100')), Decimal('2'))
        with self.assertRaises(ValidationError):
            decimal_value('2', Decimal('1'))
        for value in [[], {}, 'NaN', '0.123456789', '-1']:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                decimal_value(value, Decimal('100'))

    def test_cached_calculation_does_not_share_mutable_results(self):
        values = ['0.5', '0.5'] + ['0'] * 28
        first = validate_details('factors', values)
        first[0]['factor'] = '0.90000000'
        first.append({'column': 38})
        again = validate_details('factors', values)
        self.assertEqual(len(again), 30)
        self.assertEqual(again[0]['factor'], '0.50000000')

    def test_hdu_example_all_30_columns(self):
        data = payload(); data['values'][17] = '71298705'; data['values'][22] = '15837333'
        details = validate_details('amounts', data['values'])
        self.assertEqual([details[i]['factor'] for i in [0, 1, 3]], ['0.52277431', '0.17400052', '0.30322517'])
        self.assertEqual(len(details), 30)
        self.assertEqual(Decimal(details[17]['factor']), (Decimal('71298705') / Decimal('368745318')).quantize(Decimal('.00000001')))
        self.assertEqual(sum(Decimal(d['factor']) for d in details[:12]), Decimal(1))

    def test_zero_denominator(self):
        with self.assertRaises(ValidationError): validate_details('amounts', ['0'] * 30)

    def test_half_up_overflow_is_rejected_not_tolerated(self):
        values = payload()['values']; values[1] = '100'
        with self.assertRaises(ValidationError): validate_details('amounts', values)

    def test_strict_factor_sum_no_tolerance(self):
        for value in ['1.10000000', '1.00000001', '1.00000006']:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_details('factors', [value] + ['0'] * 29)

    def test_precision_negative_nan_and_float_rejected(self):
        for value in ['0.123456789', '-1', 'NaN', 'Infinity', '1e999', 0.5]:
            with self.subTest(value=value), self.assertRaises(ValidationError): validate_details('factors', [value] + ['0'] * 29)

    def test_exact_30_columns(self):
        for count in [0, 29, 31]:
            with self.assertRaises(ValidationError): validate_details('factors', ['0'] * count)

    def test_credit_factor_also_cannot_exceed_one(self):
        values = ['0'] * 30
        values[29] = '1.00000001'
        with self.assertRaises(ValidationError):
            validate_details('factors', values)

    def test_official_catalog_contains_all_columns(self):
        from .catalog import CATALOG, MARKETS
        self.assertEqual(MARKETS, ('Acciones', 'CFI', 'Fondos mutuos'))
        self.assertEqual([f['column'] for f in CATALOG['factors']], list(range(8, 38)))
        self.assertIn('IDPC', CATALOG['factors'][0]['name'])
        self.assertIn('DEVOLUCION', CATALOG['factors'][-1]['name'])


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a = Broker.objects.create(name='Alfa'); cls.b = Broker.objects.create(name='Beta')
        cls.users = {}
        for broker, prefix in [(cls.a, 'alfa'), (cls.b, 'beta')]:
            for role in ['editor', 'admin', 'auditor']:
                user = get_user_model().objects.create_user(username=f'{prefix}_{role}', password='Prueba-Larga-2026!')
                Profile.objects.create(user=user, broker=broker, role=role); cls.users[user.username] = user

    def setUp(self):
        cache.clear(); self.client = APIClient(); self.client.force_authenticate(self.users['alfa_editor'])

    def post(self, path, data):
        return self.client.post('/api/' + path, data, format='json')

    def create(self, **changes):
        response = self.post('qualifications/', payload(**changes)); self.assertEqual(response.status_code, 201, response.content); return response.json()

    def test_unauthenticated_every_private_endpoint(self):
        self.client.force_authenticate(None)
        for method, path in [('get', 'qualifications/'), ('get', 'audit/'), ('post', 'calculate/'), ('post', 'imports/preview/')]:
            response = getattr(self.client, method)('/api/' + path)
            self.assertEqual(response.status_code, 403)

    def test_persist_and_requery(self):
        row = self.create(); self.assertEqual(Qualification.objects.count(), 1); self.assertEqual(FactorDetail.objects.count(), 30)
        result = self.client.get('/api/qualifications/').json(); self.assertEqual(result['results'][0]['id'], row['id'])
        self.assertEqual(AuditEvent.objects.count(), 1)

    def test_sequence_boundaries(self):
        for seq in ['9999', '10000', '10001.5', '2147483648']:
            self.assertEqual(self.post('qualifications/', payload(sequence=seq)).status_code, 400)
        self.create(sequence='10001')

    def test_duplicate_manual_is_409(self):
        self.create(); self.assertEqual(self.post('qualifications/', payload()).status_code, 409)
        self.assertEqual(Qualification.objects.count(), 1); self.assertEqual(AuditEvent.objects.count(), 1)

    def test_all_beta_roles_cannot_access_alfa(self):
        row = self.create()
        for role in ['editor', 'admin', 'auditor']:
            self.client.force_authenticate(self.users[f'beta_{role}'])
            self.assertEqual(self.client.get('/api/qualifications/').json()['count'], 0)
            self.assertEqual(self.client.get(f"/api/qualifications/{row['id']}/").status_code, 403)
            self.assertEqual(self.client.put(f"/api/qualifications/{row['id']}/", payload(), format='json').status_code, 403)
            self.assertEqual(self.post(f"qualifications/{row['id']}/delete/", {'confirm': True}).status_code, 403)
            self.assertEqual(self.client.get('/api/audit/').json()['count'], 0)

    def test_tenant_in_payload_rejected(self):
        data = payload(); data['broker'] = self.b.pk
        self.assertEqual(self.post('qualifications/', data).status_code, 400)

    def test_denied_access_returns_403_and_logs_security_event(self):
        row = self.create(); self.client.force_authenticate(self.users['beta_admin'])
        with patch('core.api.logging.getLogger') as logger:
            response = self.client.get(f"/api/qualifications/{row['id']}/")
        self.assertEqual(response.status_code, 403)
        logger.return_value.warning.assert_called_once()
        self.assertNotIn('CHILE', response.content.decode())

    def test_auditor_read_only(self):
        self.create(); self.client.force_authenticate(self.users['alfa_auditor'])
        self.assertEqual(self.client.get('/api/qualifications/').json()['count'], 1)
        self.assertEqual(self.post('qualifications/', payload(sequence='10002')).status_code, 403)

    def test_official_override_and_delete_restores(self):
        row = self.create(); local = Qualification.objects.get(pk=row['id'])
        official = Qualification.objects.create(broker=None, instrument=local.instrument, year=2026, sequence=10001, mode='factors')
        FactorDetail.objects.bulk_create([FactorDetail(qualification=official, column=i, amount=None, factor=0) for i in range(8, 38)])
        self.assertEqual(self.client.get('/api/qualifications/').json()['count'], 1)
        self.assertEqual(self.client.put(f'/api/qualifications/{official.pk}/', payload(), format='json').status_code, 403)
        self.assertEqual(self.post(f"qualifications/{row['id']}/delete/", {'confirm': False}).status_code, 400)
        self.assertEqual(self.post(f"qualifications/{row['id']}/delete/", {'confirm': True}).status_code, 200)
        restored = self.client.get('/api/qualifications/').json()['results']; self.assertEqual(restored[0]['origin'], 'Oficial')

    def test_edit_recalculates_and_audits_before_after(self):
        row = self.create(); data = payload(); data['values'][1] = '64161879'
        response = self.client.put(f"/api/qualifications/{row['id']}/", data, format='json')
        self.assertEqual(response.status_code, 200, response.content)
        event = AuditEvent.objects.latest('at'); self.assertNotEqual(event.before['details'], event.after['details'])
        self.assertEqual(event.action, 'actualizar')

    def test_audit_failure_rolls_back_entire_create(self):
        with patch('core.services.AuditEvent.objects.create', side_effect=RuntimeError('simulated')):
            with self.assertRaises(RuntimeError): save_record(self.users['alfa_editor'], payload())
        self.assertEqual(Qualification.objects.count(), 0); self.assertEqual(Instrument.objects.count(), 0)

    def test_unexpected_error_returns_safe_message(self):
        with patch('core.api.save_record', side_effect=RuntimeError('PRIVATE_INTERNAL_DETAIL')):
            response = self.post('qualifications/', payload())
        self.assertEqual(response.status_code, 500)
        self.assertNotIn('PRIVATE_INTERNAL_DETAIL', response.content.decode())

    def test_event_key_cannot_change_on_edit(self):
        row = self.create()
        response = self.client.put(f"/api/qualifications/{row['id']}/", payload(sequence='10002'), format='json')
        self.assertEqual(response.status_code, 400)

    def test_filters_and_pagination(self):
        self.create(); self.create(instrument='ISA', market='CFI', sequence='10002', year='2025')
        for query in ['market=Acciones', 'year=2026', 'q=CHILE', 'origin=Local&year=2026']:
            self.assertEqual(self.client.get('/api/qualifications/?' + query).json()['count'], 1)
        result = self.client.get('/api/qualifications/?page_size=1').json(); self.assertEqual(result['pages'], 2); self.assertEqual(len(result['results']), 1)

    def test_invalid_filter_values_rejected(self):
        for query in ['market=Otro', 'origin=Ajeno', 'year=99999', 'year=abc', 'page=abc']:
            self.assertEqual(self.client.get('/api/qualifications/?' + query).status_code, 400)

    def test_required_event_metadata(self):
        for changes in [{'payment_date': '2026-02-30'}, {'description': ''}, {'dividend': '-1'}, {'historical_value': 'NaN'}, {'description': '=HYPERLINK(1)'}]:
            self.assertEqual(self.post('qualifications/', payload(**changes)).status_code, 400)

    def test_hdu_event_fields_persist_edit_and_audit(self):
        row = self.create(isfut=True, update_factor='1.12345678')
        stored = self.client.get('/api/qualifications/' + row['id'] + '/').json()
        self.assertTrue(stored['isfut'])
        self.assertEqual(stored['update_factor'], '1.12345678')
        data = payload(isfut=False, update_factor='0')
        response = self.client.put('/api/qualifications/' + row['id'] + '/', data, format='json')
        self.assertEqual(response.status_code, 200)
        audit = AuditEvent.objects.order_by('-at').first()
        self.assertTrue(audit.before['isfut'])
        self.assertFalse(audit.after['isfut'])

    def test_market_types_and_country_rejected(self):
        for index, market in enumerate(['Acciones', 'CFI', 'Fondos mutuos']):
            self.create(instrument=f'MARKET-{index}', market=market)
            self.assertEqual(self.client.get('/api/qualifications/', {'market': market}).json()['count'], 1)
        for country in ['Chile', 'Perú', 'Colombia']:
            self.assertEqual(self.post('qualifications/', payload(market=country)).status_code, 400)

    def test_invalid_hdu_fields_rejected(self):
        for changes in [{'isfut': 'false'}, {'isfut': 1}, {'update_factor': '-1'}, {'update_factor': 'NaN'}, {'update_factor': '0.123456789'}]:
            self.assertEqual(self.post('qualifications/', payload(**changes)).status_code, 400)

    def test_manual_factor_adjustment_keeps_original_amounts(self):
        adjusted = ['0.5', '0.17', '0', '0.30'] + ['0'] * 26
        row = self.create(factor_overrides=adjusted)
        self.assertEqual(row['mode'], 'amounts')
        self.assertEqual(row['details'][0]['amount'], '192770580.00000000')
        self.assertEqual(row['details'][0]['factor'], '0.50000000')
        response = self.client.put('/api/qualifications/' + row['id'] + '/', payload(), format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['details'][0]['factor'], '0.52277431')
        audit = AuditEvent.objects.order_by('-at').first()
        self.assertEqual(audit.before['details'][0]['amount'], audit.after['details'][0]['amount'])
        self.assertNotEqual(audit.before['details'][0]['factor'], audit.after['details'][0]['factor'])

    def test_bad_factor_adjustment_rejected_without_write(self):
        self.assertEqual(self.post('qualifications/', payload(factor_overrides=['1.1'] + ['0'] * 29)).status_code, 400)
        self.assertEqual(Qualification.objects.count(), 0)
        self.assertEqual(AuditEvent.objects.count(), 0)

    def test_csv_complete_preview_includes_computed_factors_and_hdu_fields(self):
        rows = [payload(instrument=f'PREVIEW-{i}', sequence=str(10001+i), isfut=True, update_factor='1.2') for i in range(12)]
        result = self.preview(rows)
        self.assertEqual(len(result['preview']), 12)
        self.assertEqual(len(result['preview'][-1]['details']), 30)
        self.assertEqual(result['preview'][-1]['details'][0]['factor'], '0.52277431')
        self.assertTrue(result['preview'][0]['data']['isfut'])
        self.assertEqual(self.post(f"imports/{result['id']}/confirm/", {}).status_code, 200)
        self.assertEqual(Qualification.objects.filter(isfut=True, update_factor=Decimal('1.2')).count(), 12)

    def test_teacher_csv_adapter_preserves_decimals_and_calculation(self):
        from .csv_formats import TEACHER_HEADERS
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, delimiter=';'); writer.writerow(TEACHER_HEADERS)
        writer.writerow(['MONTOS', '2025', 'ACN', 'DOCENTE', '15-05-2025', '10001', '290', '48,50', 'Ejemplo HDU'] + payload()['values'])
        response = self.client.post('/api/imports/preview/', {'file': SimpleUploadedFile('docente.csv', stream.getvalue().encode('utf-8'))}, format='multipart')
        self.assertEqual(response.status_code, 200, response.content)
        batch = response.json()
        self.assertEqual(batch['format'], 'docente')
        self.assertEqual(batch['errors'], [])
        row = batch['preview'][0]
        self.assertEqual(row['data']['market'], 'Acciones')
        self.assertEqual(row['data']['historical_value'], '48.50')
        self.assertEqual(row['data']['payment_date'], '2025-05-15')
        self.assertEqual(row['details'][0]['factor'], '0.52277431')
        self.assertEqual(self.post(f"imports/{batch['id']}/confirm/", {}).status_code, 200)

    def test_original_teacher_files_report_row_errors_and_never_partially_save(self):
        from pathlib import Path
        fixtures = Path(__file__).resolve().parents[2] / 'docs/fixtures'
        for name in ['carga_masiva_prueba_nuam.csv', 'carga_masiva_errores_nuam.csv']:
            response = self.client.post('/api/imports/preview/', {'file': SimpleUploadedFile(name, (fixtures / name).read_bytes())}, format='multipart')
            self.assertEqual(response.status_code, 200, response.content)
            batch = response.json()
            self.assertEqual(batch['format'], 'docente')
            self.assertTrue(batch['errors'])
            self.assertTrue(all(error['row'] >= 2 for error in batch['errors']))
            self.assertEqual(self.post(f"imports/{batch['id']}/confirm/", {}).status_code, 400)
            self.assertEqual(Qualification.objects.count(), 0)

    def test_preview_detects_instrument_market_conflict_before_confirm(self):
        batch = self.preview([payload(instrument='CFI-DEMO', market='CFI'), payload(instrument='CFI-DEMO', market='Acciones', sequence='10002')])
        self.assertEqual(batch['errors'][0]['row'], 3)
        self.assertEqual(self.post(f"imports/{batch['id']}/confirm/", {}).status_code, 400)

    def preview(self, rows):
        r = self.client.post('/api/imports/preview/', {'file': csv_file(rows)}, format='multipart')
        self.assertEqual(r.status_code, 200, r.content); return r.json()

    def test_csv_preview_confirm_and_repeat_without_duplicates(self):
        preview = self.preview([payload(), payload(instrument='COPEC', sequence='10002')]); self.assertEqual(Qualification.objects.count(), 0)
        response = self.post(f"imports/{preview['id']}/confirm/", {}); self.assertEqual(response.status_code, 200)
        self.assertEqual(Qualification.objects.count(), 2)
        self.assertEqual(Qualification.objects.filter(source='archivo').count(), 2)
        self.post(f"imports/{preview['id']}/confirm/", {}); self.assertEqual(AuditEvent.objects.count(), 2)
        repeated = self.preview([payload(), payload(instrument='COPEC', sequence='10002')]); self.post(f"imports/{repeated['id']}/confirm/", {})
        self.assertEqual(Qualification.objects.count(), 2); self.assertEqual(AuditEvent.objects.count(), 4)
        original = self.client.get(f"/api/imports/{preview['id']}/original/"); self.assertEqual(original.status_code, 200)
        self.assertTrue(ImportBatch.objects.get(pk=preview['id']).sha256)

    def test_csv_row_errors_block_whole_batch(self):
        preview = self.preview([payload(), payload(sequence='9999')]); self.assertEqual(preview['errors'][0]['row'], 3)
        self.assertEqual(self.post(f"imports/{preview['id']}/confirm/", {}).status_code, 400); self.assertEqual(Qualification.objects.count(), 0)

    def test_csv_duplicate_within_file(self):
        preview = self.preview([payload(), payload()]); self.assertEqual(len(preview['errors']), 1)

    def test_confirm_rollback_on_late_conflict(self):
        self.create(instrument='ISA', market='Acciones', sequence='10003')
        preview = self.preview([payload(), payload(instrument='ISA', market='CFI', sequence='10002')])
        self.assertEqual(self.post(f"imports/{preview['id']}/confirm/", {}).status_code, 400)
        self.assertEqual(Qualification.objects.count(), 1); self.assertEqual(AuditEvent.objects.count(), 1)

    def test_csv_scope_other_broker_cannot_download_or_confirm(self):
        preview = self.preview([payload()]); self.client.force_authenticate(self.users['beta_admin'])
        self.assertEqual(self.client.get(f"/api/imports/{preview['id']}/original/").status_code, 404)
        self.assertEqual(self.post(f"imports/{preview['id']}/confirm/", {}).status_code, 404)

    def test_bad_csv_formats_and_limits(self):
        for name, content in [('bad.txt', b'text'), ('bad.csv', b''), ('bad.csv', b'wrong,header'), ('bad.csv', b'\xff\xfe'), ('bad.csv', b'x' * (8 * 1024 * 1024 + 1))]:
            response = self.client.post('/api/imports/preview/', {'file': SimpleUploadedFile(name, content)}, format='multipart')
            self.assertEqual(response.status_code, 400, response.content[:200])
        response = self.client.post('/api/imports/preview/', {'file': csv_file([payload(sequence=str(10001+i)) for i in range(10001)])}, format='multipart')
        self.assertEqual(response.status_code, 400)

    def test_login_csrf_and_logout(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post('/api/login/', {'username': 'alfa_editor', 'password': 'Prueba-Larga-2026!'}, content_type='application/json')
        self.assertEqual(response.status_code, 403)
        token = client.get('/api/session/').json()['csrfToken']
        response = client.post('/api/login/', {'username': 'alfa_editor', 'password': 'Prueba-Larga-2026!'}, content_type='application/json', HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200); token = response.json()['csrfToken']
        self.assertEqual(client.get('/api/qualifications/').status_code, 200)
        self.assertEqual(client.post('/api/logout/', {}, content_type='application/json', HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.assertEqual(client.get('/api/qualifications/').status_code, 403)

    def test_login_rate_limit(self):
        client = Client(); client.get('/api/session/')
        for _ in range(10): self.assertEqual(client.post('/api/login/', {'username': 'nobody', 'password': 'wrong'}, content_type='application/json').status_code, 401)
        self.assertEqual(client.post('/api/login/', {'username': 'nobody', 'password': 'wrong'}, content_type='application/json').status_code, 429)

    def test_audit_update_blocked_in_database(self):
        self.create()
        if connection.vendor != 'postgresql': self.skipTest('PostgreSQL trigger')
        with self.assertRaises(DatabaseError), transaction.atomic():
            with connection.cursor() as cursor: cursor.execute("UPDATE core_auditevent SET action='tamper'")

    def test_batch_audit_failure_rolls_back_all_rows_and_confirmation(self):
        batch = self.preview([payload(), payload(instrument='BATCH-SECOND', sequence='10002')])
        with patch('core.services._copy_audit_events', side_effect=RuntimeError('audit unavailable')):
            self.client.raise_request_exception = False
            response = self.post(f"imports/{batch['id']}/confirm/", {})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(Qualification.objects.count(), 0)
        self.assertEqual(FactorDetail.objects.count(), 0)
        self.assertEqual(AuditEvent.objects.count(), 0)
        self.assertFalse(ImportBatch.objects.get(pk=batch['id']).confirmed)

    def test_batch_update_preserves_record_id_and_complete_before_after(self):
        original = self.create()
        batch = self.preview([payload(description='Carga actualizada', isfut=True)])
        self.assertEqual(self.post(f"imports/{batch['id']}/confirm/", {}).status_code, 200)
        record = Qualification.objects.get()
        self.assertEqual(str(record.pk), original['id'])
        self.assertEqual(record.details.count(), 30)
        audit = AuditEvent.objects.get(batch_id=batch['id'])
        self.assertFalse(audit.before['isfut'])
        self.assertTrue(audit.after['isfut'])
        self.assertEqual(len(audit.before['details']), 30)
        self.assertEqual(len(audit.after['details']), 30)
        self.assertEqual(audit.after, self.client.get(f"/api/qualifications/{record.pk}/").json())

    def test_batch_sql_queries_do_not_grow_per_record(self):
        from django.test.utils import CaptureQueriesContext
        batch = self.preview([payload(instrument=f'BULK-{i}', sequence=str(10001+i)) for i in range(40)])
        with CaptureQueriesContext(connection) as queries:
            response = self.post(f"imports/{batch['id']}/confirm/", {})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertLess(len(queries), 30)
        self.assertEqual(FactorDetail.objects.count(), 1200)
        self.assertEqual(AuditEvent.objects.count(), 40)

    def test_batch_audit_copy_preserves_csv_special_characters(self):
        description = 'Reparto "especial", con tilde á; tab\t y salto\n y barra \\N'
        batch = self.preview([payload(description=description)])
        self.assertEqual(self.post(f"imports/{batch['id']}/confirm/", {}).status_code, 200)
        event = AuditEvent.objects.get(batch_id=batch['id'])
        self.assertIsNone(event.before)
        self.assertEqual(event.after['description'], description)
        self.assertEqual(len(event.after['details']), 30)

    def test_database_detail_guard_still_rejects_missing_row_and_factor_sum(self):
        row = self.create()
        for operation in ['missing', 'sum']:
            with self.subTest(operation=operation):
                with self.assertRaises(DatabaseError), transaction.atomic():
                    details = FactorDetail.objects.filter(qualification_id=row['id'])
                    if operation == 'missing':
                        details.filter(column=37).delete()
                    else:
                        details.filter(column=8).update(factor=Decimal('0.6'))
                    connection.check_constraints()
        self.assertEqual(FactorDetail.objects.count(), 30)

    def test_database_detail_guard_rechecks_after_constraints_were_forced(self):
        row = self.create()
        connection.check_constraints()
        with self.assertRaises(DatabaseError), transaction.atomic():
            FactorDetail.objects.filter(qualification_id=row['id'], column=37).delete()
            connection.check_constraints()

    def test_unique_constraint_even_without_api(self):
        row = self.create(); q = Qualification.objects.get(pk=row['id'])
        with self.assertRaises(IntegrityError), transaction.atomic():
            Qualification.objects.create(broker=self.a, instrument=q.instrument, year=q.year, sequence=q.sequence, mode='factors')


class ConcurrencyTests(TransactionTestCase):
    def test_concurrent_detail_updates_cannot_commit_sum_above_one(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections
        broker = Broker.objects.create(name='Suma concurrente')
        user = get_user_model().objects.create_user(username='suma_concurrente')
        Profile.objects.create(user=user, broker=broker, role='editor')
        client = APIClient(); client.force_authenticate(user)
        response = client.post('/api/qualifications/', payload(mode='factors', values=['0.4', '0.4'] + ['0'] * 28), format='json')
        self.assertEqual(response.status_code, 201, response.content)
        record_id = response.json()['id']
        barrier = Barrier(2)

        def update_column(column):
            close_old_connections()
            try:
                with transaction.atomic():
                    FactorDetail.objects.filter(qualification_id=record_id, column=column).update(factor=Decimal('0.6'))
                    barrier.wait(timeout=10)
                return 'committed'
            except DatabaseError:
                return 'rejected'
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(update_column, [8, 9]))
        self.assertEqual(sorted(results), ['committed', 'rejected'])
        self.assertEqual(sum(FactorDetail.objects.filter(qualification_id=record_id).values_list('factor', flat=True)), Decimal('1'))

    def test_simultaneous_same_key_only_one_record(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from django.db import close_old_connections
        broker = Broker.objects.create(name='Concurrente')
        user = get_user_model().objects.create_user(username='concurrente')
        Profile.objects.create(user=user, broker=broker, role='editor')
        barrier = Barrier(2)

        def create_once(_):
            close_old_connections()
            try:
                client = APIClient(); client.force_authenticate(get_user_model().objects.get(pk=user.pk)); barrier.wait(timeout=10)
                return client.post('/api/qualifications/', payload(), format='json').status_code
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(create_once, range(2)))
        self.assertEqual(sorted(statuses), [201, 409])
        self.assertEqual(Qualification.objects.count(), 1)
        self.assertEqual(AuditEvent.objects.count(), 1)
