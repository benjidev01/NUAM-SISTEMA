"""Exercise the real Vite proxy, Django session/CSRF and PostgreSQL over HTTP."""
import csv
import http.cookiejar
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = os.getenv('SMOKE_BASE_URL', 'http://127.0.0.1:5173')
TOKEN = ''
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
steps = []


def request(path, method='GET', body=None, expected=200):
    global TOKEN
    req = urllib.request.Request(BASE + '/api/' + path, method=method, data=json.dumps(body).encode() if body is not None else None, headers={'Content-Type': 'application/json', 'X-CSRFToken': TOKEN, 'Origin': BASE})
    try:
        response = opener.open(req, timeout=30)
    except urllib.error.HTTPError as exc:
        response = exc
    data = json.loads(response.read())
    assert response.status == expected, (path, response.status, data)
    if isinstance(data, dict) and data.get('csrfToken'): TOKEN = data['csrfToken']
    steps.append({'path': path, 'method': method, 'status': response.status})
    return data


def main():
    password = os.environ['DEMO_PASSWORD']
    request('session/')
    request('login/', 'POST', {'username': 'alfa_operador', 'password': password})
    # Use a unique fictitious symbol; preserve the audit trail after soft deletion.
    symbol = 'HTTP-' + str(time.time_ns())[-12:]
    data = {'instrument': symbol, 'market': 'Acciones', 'year': '2026', 'sequence': '11001', 'payment_date': '2026-11-30', 'dividend': '1', 'historical_value': '100', 'description': 'Prueba HTTP ficticia', 'mode': 'amounts', 'values': ['192770580', '64161878', '0', '111812860'] + ['0']*26}
    created = request('qualifications/', 'POST', data, expected=201)
    assert created['details'][0]['factor'] == '0.52277431'
    record_id = created['id']
    queried = request('qualifications/?q=' + symbol)
    assert queried['count'] == 1 and queried['results'][0]['id'] == record_id
    request('qualifications/', 'POST', data, expected=409)
    data['values'][1] = '64161879'
    request(f'qualifications/{record_id}/', 'PUT', data)
    audit = request('audit/')
    assert any(event['record_id'] == record_id for event in audit['results'])
    request(f'qualifications/{record_id}/delete/', 'POST', {'confirm': False}, expected=400)
    assert request('qualifications/?q=' + symbol)['count'] == 1
    request(f'qualifications/{record_id}/delete/', 'POST', {'confirm': True})
    assert request('qualifications/?q=' + symbol)['count'] == 0
    request('logout/', 'POST', {})
    request('qualifications/', expected=403)
    output = Path(__file__).resolve().parents[1] / 'docs/evidence/http-smoke.json'
    output.write_text(json.dumps({'passed': True, 'transport': BASE, 'symbol': symbol, 'steps': steps, 'scope': 'Real HTTP proxy/API/database; not a browser interaction test.'}, indent=2), encoding='utf-8')
    print(f'HTTP integrado: {len(steps)} pasos aprobados. Sin credenciales en la evidencia.')


if __name__ == '__main__': main()
