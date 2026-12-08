"""Repeatable performance/stress protocol in an isolated Django test database."""
import os
import json
import statistics
import time
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from django.db import connection, close_old_connections
from django.test.utils import setup_databases, teardown_databases, setup_test_environment, teardown_test_environment
from rest_framework.test import APIClient
from core.models import Broker, Profile, Qualification
from core.tests import payload, csv_file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rows', type=int, choices=[2000, 10000], default=2000)
    parser.add_argument('--output', default='performance.json')
    parser.add_argument('--varied', action='store_true', help='Use a different amount vector in each row (no repeated-vector cache benefit).')
    args = parser.parse_args()
    row_count = args.rows
    import_limit, query_limit = (5, 1.5) if row_count == 10000 else (120, 2)
    setup_test_environment()
    databases = setup_databases(verbosity=0, interactive=False)
    result = {'protocol': 'RP-01', 'rows': row_count, 'requests': 100, 'workers': 10, 'data_pattern': 'distinct amount vectors' if args.varied else 'repeated HDU example vector', 'acceptance': {'import_seconds_max': import_limit, 'list_p95_seconds_max': query_limit, 'http_errors_max': 0}}
    try:
        broker = Broker.objects.create(name='Rendimiento ficticio')
        user = get_user_model().objects.create_user(username='rendimiento')
        Profile.objects.create(user=user, broker=broker, role='editor')
        client = APIClient(); client.force_authenticate(user)
        rows = [payload(instrument=f'PERF-{i:05d}', sequence=str(10001+i)) for i in range(row_count)]
        if args.varied:
            for i, row in enumerate(rows):
                row['values'] = [str(i + 1), str(row_count - i)] + ['0'] * 28
        started = time.perf_counter()
        preview = client.post('/api/imports/preview/', {'file': csv_file(rows)}, format='multipart')
        result['preview_seconds'] = round(time.perf_counter() - started, 3)
        assert preview.status_code == 200, preview.content[:500]
        response = client.post(f"/api/imports/{preview.json()['id']}/confirm/", {}, format='json')
        result['import_seconds'] = round(time.perf_counter() - started, 3)
        assert response.status_code == 200, response.content[:500]
        assert Qualification.objects.count() == row_count
        result['confirmed_records'] = Qualification.objects.count()

        def query(_):
            close_old_connections()
            try:
                c = APIClient(); c.force_authenticate(get_user_model().objects.get(pk=user.pk))
                start = time.perf_counter(); r = c.get('/api/qualifications/?page_size=25&year=2026')
                return time.perf_counter() - start, r.status_code, len(r.json().get('results', []))
            finally:
                connection.close()
        with ThreadPoolExecutor(max_workers=10) as pool:
            samples = list(pool.map(query, range(100)))
        times = sorted(x[0] for x in samples)
        result.update(list_median_seconds=round(statistics.median(times), 3), list_p95_seconds=round(times[94], 3), http_errors=sum(x[1] != 200 or x[2] != 25 for x in samples))
        result['approved'] = result['import_seconds'] <= import_limit and result['list_p95_seconds'] <= query_limit and result['http_errors'] == 0
        result['scope'] = 'Django test client + PostgreSQL; excludes network, browser, TLS and production deployment.'
        output = Path(__file__).resolve().parents[1] / 'docs' / 'evidence' / Path(args.output).name
        output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps(result, indent=2))
        if not result['approved']: raise SystemExit(1)
    finally:
        teardown_databases(databases, verbosity=0)
        teardown_test_environment()


if __name__ == '__main__': main()
