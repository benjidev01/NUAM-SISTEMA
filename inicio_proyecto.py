"""Start the prepared local NUAM installation without changing credentials."""
from pathlib import Path
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from contextlib import contextmanager

BASE = Path(__file__).resolve().parent
PROJECT = BASE / 'NUAM-SISTEMA'
BACKEND = PROJECT / 'backend'
FRONTEND = PROJECT / 'frontend'
LOGS = PROJECT / 'logs' / 'arranque'
URL = 'http://127.0.0.1:5173/'


def port_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def ready(url, api=False):
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            body = response.read().decode('utf-8')
            return ('csrfToken' in json.loads(body)) if api else ('nuam' in body.lower())
    except (OSError, ValueError):
        return False


def wait_until(check, message, seconds=60):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.4)
    raise RuntimeError(message)


def spawn(args, cwd, env, name):
    with (LOGS / name).open('ab') as log:
        subprocess.Popen(
            [str(arg) for arg in args], cwd=cwd, env=env,
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )


@contextmanager
def startup_lock():
    handle = (LOGS / 'inicio.lock').open('a+b')
    handle.seek(0, 2)
    if not handle.tell():
        handle.write(b'0'); handle.flush()
    handle.seek(0)
    try:
        if os.name == 'nt':
            import msvcrt
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                raise RuntimeError('Ya hay un inicio en curso. Espera unos segundos y vuelve a abrir el acceso.')
        yield
    finally:
        handle.close()


def start():
    from dotenv import dotenv_values
    import psycopg
    if not (BACKEND / '.env').is_file():
        raise RuntimeError('Falta configurar backend/.env. Sigue la guia de instalacion del ZIP.')
    if not (FRONTEND / 'node_modules/vite/bin/vite.js').is_file():
        raise RuntimeError('Faltan las dependencias de React. Ejecuta npm.cmd ci dentro de frontend.')
    node = shutil.which('node')
    if not node:
        raise RuntimeError('No se encuentra Node.js. Instala los requisitos indicados en la guia.')
    env = os.environ.copy()
    env.update({key: value for key, value in dotenv_values(BACKEND / '.env').items() if value is not None})
    pg_bin = BASE / 'tools/postgresql17/pgsql/bin'
    if pg_bin.is_dir():
        env['PATH'] = str(pg_bin) + os.pathsep + env.get('PATH', '')
    host = env.get('DB_HOST', '127.0.0.1')
    port = int(env.get('DB_PORT', '5432'))

    def database_ready():
        try:
            with psycopg.connect(
                dbname=env.get('DB_NAME', 'nuam_eva3'), user=env.get('DB_USER', 'nuam'),
                password=env.get('DB_PASSWORD', ''), host=host, port=port, connect_timeout=2,
            ) as conn:
                return conn.execute('SELECT 1').fetchone()[0] == 1
        except psycopg.Error:
            return False

    if not database_ready():
        if port_open(host, port):
            raise RuntimeError('PostgreSQL responde, pero no conecta a la base. Revisa los datos de .env; no se cambiaron claves.')
        pg_data = BASE / 'tools/pgdata'
        if host not in ('127.0.0.1', 'localhost') or not (pg_bin / 'postgres.exe').is_file() or not (pg_data / 'PG_VERSION').is_file():
            raise RuntimeError('Enciende tu servidor PostgreSQL y vuelve a abrir el acceso. La guia indica como instalarlo.')
        pidfile = pg_data / 'postmaster.pid'
        if pidfile.exists():
            lines = pidfile.read_text(errors='replace').splitlines()
            if len(lines) > 3 and lines[3].isdigit() and int(lines[3]) != port and port_open('127.0.0.1', int(lines[3])):
                raise RuntimeError('Esta base ya usa otro puerto. Revisa DB_PORT; no se iniciara una segunda copia.')
        print('Iniciando PostgreSQL...', flush=True)
        spawn([pg_bin / 'postgres.exe', '-D', pg_data, '-p', port, '-h', '127.0.0.1'], pg_data.parent, env, 'postgresql.log')
        wait_until(database_ready, 'PostgreSQL no inicio. Revisa logs/arranque/postgresql.log.')
    else:
        print('PostgreSQL disponible.', flush=True)

    print('Comprobando las migraciones...', flush=True)
    with (LOGS / 'migraciones.log').open('ab') as log:
        subprocess.run([sys.executable, 'manage.py', 'migrate', '--noinput'], cwd=BACKEND, env=env,
                       stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=90)
    api_url = 'http://127.0.0.1:8000/api/session/'
    if not ready(api_url, api=True):
        if port_open('127.0.0.1', 8000):
            raise RuntimeError('El puerto 8000 esta ocupado por otra aplicacion. No se cerro ningun programa.')
        print('Iniciando el servidor del proyecto...', flush=True)
        spawn([sys.executable, 'manage.py', 'runserver', '127.0.0.1:8000', '--noreload'], BACKEND, env, 'django.log')
        wait_until(lambda: ready(api_url, api=True), 'El servidor no inicio. Revisa logs/arranque/django.log.')
    if not ready(URL):
        if port_open('127.0.0.1', 5173):
            raise RuntimeError('El puerto 5173 esta ocupado por otra aplicacion. No se cerro ningun programa.')
        print('Iniciando las pantallas...', flush=True)
        spawn([node, FRONTEND / 'node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', 5173, '--strictPort'], FRONTEND, env, 'react.log')
        wait_until(lambda: ready(URL), 'Las pantallas no iniciaron. Revisa logs/arranque/react.log.')
    print('LISTO: ' + URL, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sin-navegador', action='store_true')
    args = parser.parse_args()
    LOGS.mkdir(parents=True, exist_ok=True)
    try:
        with startup_lock():
            start()
        if not args.sin_navegador:
            if not webbrowser.open(URL, new=0):
                print('Abre esta direccion en tu navegador: ' + URL)
        return 0
    except Exception as exc:
        print('No se pudo iniciar: ' + str(exc), file=sys.stderr)
        print('Registros: ' + str(LOGS), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
