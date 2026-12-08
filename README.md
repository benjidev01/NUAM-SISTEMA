# NUAM — Sistema de Calificaciones Tributarias

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/DRF-3.16-A30000)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-6-646CFF?logo=vite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![Pruebas](https://img.shields.io/badge/pruebas-53%20aprobadas-brightgreen)

Aplicación web para consultar calificaciones tributarias oficiales y mantener los ajustes privados de cada corredora: ingreso guiado, cálculo de 30 factores, edición, eliminación lógica, carga masiva por CSV y auditoría completa de cambios.

> **Proyecto académico** — Proyecto Integrado, INACAP. Utiliza solo datos ficticios y **no certifica cumplimiento tributario** para uso comercial.

---

## Tabla de contenidos

- [Funcionalidades](#funcionalidades)
- [Capturas](#capturas)
- [Arquitectura](#arquitectura)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Uso](#uso)
- [API](#api)
- [Carga masiva CSV](#carga-masiva-csv)
- [Pruebas y rendimiento](#pruebas-y-rendimiento)
- [Seguridad e integridad](#seguridad-e-integridad)
- [Documentación](#documentación)
- [Equipo](#equipo)

---

## Funcionalidades

- **Consulta** de registros oficiales por mercado (Acciones, CFI, Fondos mutuos), ejercicio, instrumento y fecha.
- **Ingreso en tres pasos** de una calificación: evento, 30 montos y cálculo.
- **Cálculo de factores** con aritmética decimal exacta (8 decimales, `ROUND_HALF_UP`). Si la suma supera 1 se rechaza, sin tolerancias ni redistribución.
- **Edición** de montos o factores, conservando los montos originales.
- **Eliminación lógica**: al eliminar un ajuste vuelve a mostrarse el dato oficial, si existía.
- **Carga masiva CSV** con vista previa paginada, validación de todas las filas y política *todo o nada*. Repetir un archivo actualiza sin duplicar.
- **Auditoría** inmutable con estado antes/después (JSONB) de cada cambio.
- **Multi-corredora**: los datos de cada corredora están aislados entre sí.
- **Roles**: operador y administrador (lectura/escritura sobre su corredora) y auditor (solo lectura).

## Capturas

**Panel general**

![Panel general de NUAM](docs/screenshots/panel-general.png)

**Nueva calificación — paso 1 de 3: datos del evento**

![Formulario de nueva calificación](docs/screenshots/nueva-calificacion.png)

## Arquitectura

| Capa | Tecnología |
|---|---|
| Frontend | React 18 + Vite 6 (proxy `/api` → Django) |
| Backend | Django 5.2 + Django REST Framework 3.16 |
| Base de datos | PostgreSQL 17 (nativo o Docker) |
| Autenticación | Sesiones Django + CSRF, cookies HttpOnly |

<p align="center">
  <img src="docs/diagrams/componentes.png" alt="Diagrama de componentes" width="48%">
  <img src="docs/diagrams/despliegue.png" alt="Diagrama de despliegue" width="48%">
</p>

Más diagramas en [`docs/diagrams/`](docs/diagrams/): modelo de datos, proceso y escenarios.

## Estructura del repositorio

```text
NUAM-SISTEMA/
├── backend/
│   ├── config/              # settings, urls, wsgi
│   ├── core/
│   │   ├── api.py           # endpoints REST
│   │   ├── domain.py        # cálculo decimal de factores
│   │   ├── services.py      # validación y transacciones (datos + auditoría)
│   │   ├── models.py        # modelos y restricciones
│   │   ├── migrations/      # 10 migraciones
│   │   ├── management/      # comando seed_demo
│   │   └── tests.py
│   ├── benchmark.py         # protocolo de rendimiento
│   ├── setup_local.py       # genera backend/.env con secretos aleatorios
│   └── requirements.lock.txt
├── frontend/
│   ├── public/plantilla_nuam.csv
│   └── src/                 # componentes y páginas React
├── docs/                    # modelo, pruebas, seguridad, evidencias, diagramas
├── compose.yaml             # PostgreSQL en Docker (opcional)
├── INICIAR_NUAM.cmd         # arranque en Windows
└── VALIDAR_NUAM.cmd         # validación completa en Windows
```

## Requisitos

- Git
- Python 3.14
- Node.js 24 (npm 11)
- PostgreSQL 17 **o** Docker

Versiones verificadas en Windows: Python 3.14.2, Node.js 24.16.0, npm 11.13.0, PostgreSQL 17.12. Las dependencias están fijadas en `backend/requirements.lock.txt` y `frontend/package-lock.json`.

## Instalación

Los comandos son para PowerShell en Windows. Hay una guía más detallada en [`GUIA_INSTALACION_WINDOWS.txt`](GUIA_INSTALACION_WINDOWS.txt).

### 1. Clonar y preparar el backend

```powershell
git clone <url-del-repositorio>
cd NUAM-SISTEMA/backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe setup_local.py
```

`setup_local.py` crea `backend/.env` con secretos aleatorios (no lo sobrescribe si ya existe). **No subas ese archivo al repositorio.** Consulta [`.env.example`](backend/.env.example) para ver las variables.

### 2. Base de datos

**Opción A — PostgreSQL instalado.** Desde una cuenta administradora, usando la contraseña de `backend/.env`:

```sql
CREATE ROLE nuam LOGIN CREATEDB PASSWORD '<DB_PASSWORD del .env>';
CREATE DATABASE nuam_eva3 OWNER nuam;
```

`CREATEDB` solo se usa para que Django cree la base de pruebas aislada; no se recomienda en producción.

**Opción B — Docker.** Cambia `DB_PORT=55432` en `.env` y, desde la raíz:

```powershell
docker compose --env-file backend/.env up -d db
```

El contenedor solo escucha en `127.0.0.1:55432` y guarda los datos en un volumen.

### 3. Migraciones, cuentas de demo y servidor

Desde `backend`:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
$env:DEMO_PASSWORD='Elige-Una-Clave-Local-De-12-Caracteres'
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

### 4. Frontend

En otra terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Abre **http://127.0.0.1:5173/**. Usa siempre `127.0.0.1` (no `localhost`): las cookies de sesión son distintas para cada dirección.

> Una vez instalado, en Windows puedes arrancar todo con `INICIAR_NUAM.cmd`.

## Uso

`seed_demo` crea seis cuentas para dos corredoras ficticias, con la contraseña definida en `DEMO_PASSWORD`:

| Corredora | Operador | Administrador | Auditor |
|---|---|---|---|
| Alfa | `alfa_operador` | `alfa_admin` | `alfa_auditor` |
| Beta | `beta_operador` | `beta_admin` | `beta_auditor` |

### Recorrido de demostración

1. Ingresa como Alfa y consulta el registro oficial: mercado CHILE, ejercicio 2026, secuencia 10001.
2. Crea una calificación nueva con los montos 8 = 192770580, 9 = 64161878, 10 = 0, 11 = 111812860 (el resto en 0).
3. Calcula: deberías obtener los factores 8 = 0,52277431 · 9 = 0,17400052 · 11 = 0,30322517. Guarda y recarga.
4. Intenta repetir la misma llave o una suma de factores mayor a 1: ambas se rechazan.
5. Modifica el monto 9 y revisa el antes/después en **Auditoría**.
6. Elimina el ajuste: vuelve a aparecer el dato oficial.
7. Importa `plantilla_nuam.csv`, revisa la vista previa y confirma. Prueba también los archivos con errores de `docs/fixtures/`.
8. Ingresa como Beta: los ajustes de Alfa no son visibles. Ingresa como auditor: no puede modificar datos.

## API

Todos los endpoints requieren sesión iniciada (excepto el login) y token CSRF en las operaciones de escritura.

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/session/` | Usuario y sesión actual |
| POST | `/api/login/` · `/api/logout/` | Iniciar / cerrar sesión |
| GET, POST | `/api/qualifications/` | Listar con filtros / crear calificación |
| GET, PUT | `/api/qualifications/<id>/` | Ver / editar calificación |
| POST | `/api/qualifications/<id>/delete/` | Eliminación lógica |
| POST | `/api/calculate/` | Calcular factores a partir de montos |
| GET | `/api/audit/` | Historial de auditoría |
| POST | `/api/imports/preview/` | Subir CSV y obtener vista previa |
| POST | `/api/imports/<batch_id>/confirm/` | Confirmar un lote |
| GET | `/api/imports/<batch_id>/original/` | Descargar el CSV original |

## Carga masiva CSV

- UTF-8 (con o sin BOM), separador `,` o `;`.
- Máximo 2 MiB y 2.000 filas por archivo.
- Una fila por evento, con las columnas `c8` a `c37` (los 30 factores o montos según `mode`).
- La corredora se toma de la sesión, no del archivo.
- Se rechazan fórmulas al inicio de un campo (`=`, `+`, `-`, `@`).
- El archivo original se conserva junto con su hash SHA-256, usuario y fecha.

Encabezados, reglas por campo y ejemplos en [`docs/FORMATO_CSV.md`](docs/FORMATO_CSV.md). Plantilla descargable: [`frontend/public/plantilla_nuam.csv`](frontend/public/plantilla_nuam.csv).

## Pruebas y rendimiento

Desde `backend`, con PostgreSQL encendido:

```powershell
.\.venv\Scripts\python.exe manage.py test core --verbosity 2 --noinput
.\.venv\Scripts\python.exe benchmark.py --rows 10000 --varied
```

Desde `frontend`:

```powershell
npm run build
```

Las pruebas crean y eliminan únicamente la base `test_<DB_NAME>`. En Windows, `VALIDAR_NUAM.cmd` ejecuta check, verificación de migraciones, pruebas y build, y guarda los logs en `validacion/`. No ejecutes las pruebas y el benchmark al mismo tiempo.

**Último resultado registrado (7 de diciembre de 2026):** 53 pruebas aprobadas, 10 migraciones, build correcto.

| Métrica (10.000 registros) | Meta | Resultado | Estado |
|---|---|---|---|
| Carga completa | ≤ 5 s | 35,359 s | ❌ No cumple |
| Consulta p95 (100 peticiones, 10 trabajadores) | ≤ 1,5 s | 0,984 s | ✅ Cumple |
| Errores HTTP | 0 | 0 | ✅ Cumple |

La medición usa el cliente de pruebas de Django contra PostgreSQL local (sin red, navegador ni producción). La meta de carga sigue pendiente; no se desactivaron validaciones, auditoría ni restricciones para mejorar los tiempos. Detalle en [`docs/evidence/performance.json`](docs/evidence/performance.json) y [`docs/CONFIGURACION_POSTGRESQL.md`](docs/CONFIGURACION_POSTGRESQL.md).

## Seguridad e integridad

- **Transacciones atómicas**: cada cambio y su registro de auditoría se guardan juntos; si falla uno, se revierten ambos.
- **Restricciones en la base**: llave única por evento, exactamente 30 detalles, tipos `NUMERIC`, índices y log inmutable en PostgreSQL.
- **Sesiones + CSRF** con cookies HttpOnly; no se guardan tokens en `localStorage` (reemplaza el JWT previsto originalmente, ver [`docs/SEGURIDAD.md`](docs/SEGURIDAD.md)).
- **Aislamiento por corredora** implementado en consultas y permisos del servidor, cubierto por pruebas para los tres roles. No se utiliza RLS de PostgreSQL.
- **Secretos fuera del repositorio**: `.env` y `logs/` están en `.gitignore`.
- Log técnico en `backend/logs/application.log`, separado de la auditoría de negocio.

## Documentación

| Documento | Contenido |
|---|---|
| [Modelo de datos](docs/MODELO_DATOS.md) | Entidades, relaciones y restricciones |
| [Plan de pruebas](docs/PLAN_PRUEBAS.md) | Casos funcionales y revisión manual |
| [Seguridad](docs/SEGURIDAD.md) | Decisiones de autenticación y permisos |
| [Formato CSV](docs/FORMATO_CSV.md) | Especificación de la carga masiva |
| [Configuración PostgreSQL](docs/CONFIGURACION_POSTGRESQL.md) | Ajustes y medición de rendimiento |
| [Estándares](docs/ESTANDARES.md) · [Guía de estilo](docs/GUIA_ESTILO.md) | Convenciones del proyecto |
| [Trazabilidad y metodología](docs/TRAZABILIDAD_Y_METODOLOGIA.md) | Requisitos y forma de trabajo |

## Equipo

Proyecto Integrado — INACAP

- **Benjamín Fuentes** — interfaz de usuario
- **Richard López** — entorno, integración, backend y pruebas
- **Fabián Arias** — requisitos y criterios de aceptación

