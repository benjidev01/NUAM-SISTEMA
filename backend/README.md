# Backend NUAM

API REST de NUAM implementada con Django REST Framework y SQLite. La estructura de importación conserva los datos CSV recibidos porque el formato definitivo y su mapeo a calificaciones todavía no están acordados.

## Requisitos

- Python 3.10 o superior.
- `pip`.

## Instalación en Windows (PowerShell)

Desde la carpeta del proyecto:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Reemplaza `DJANGO_SECRET_KEY` en `.env` por una clave aleatoria. Puedes generarla con:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Luego ejecuta:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

La API estará en `http://127.0.0.1:8000/api/` y la comprobación pública de estado en `http://127.0.0.1:8000/api/health/`.

La base se crea como `backend/db.sqlite3`. No se debe subir `.env` ni la base de datos.

## Autenticación y CORS

Los recursos de calificaciones, importaciones y auditoría requieren autenticación. La API acepta sesión Django y autenticación HTTP Basic. Para React con sesión:

1. Solicita `GET /api/auth/csrf/` con `credentials: "include"`.
2. Envía `POST /api/auth/login/` con JSON `{"username":"…","password":"…"}`, las cookies recibidas y el encabezado `X-CSRFToken`.
3. Envía las cookies y `X-CSRFToken` en solicitudes de escritura.
4. Cierra sesión con `POST /api/auth/logout/`.

El origen Vite `http://localhost:5173` está permitido por defecto. Para la sesión de navegador usa también `http://localhost:8000` como API (no mezcles `localhost` con `127.0.0.1`, porque las cookies son específicas del host). Los orígenes permitidos se configuran con `CORS_ALLOWED_ORIGINS` y `CSRF_TRUSTED_ORIGINS`, separando múltiples valores con comas.

## Endpoints

Todos los endpoints protegidos usan prefijo `/api/`:

| Recurso | Métodos |
|---|---|
| `/health/` | `GET` público |
| `/auth/csrf/` | `GET` público |
| `/auth/login/` | `POST` público, protegido por CSRF |
| `/auth/logout/` | `POST` autenticado |
| `/auth/me/` | `GET` autenticado |
| `/calificaciones/` | `GET`, `POST` |
| `/calificaciones/{id}/` | `GET`, `PUT`, `PATCH`, `DELETE` |
| `/importaciones/` | `GET`, `POST` multipart con campo `file` |
| `/importaciones/{id}/` | `GET` |
| `/auditoria/` | `GET` |

Las listas se paginan (`page`, 50 registros por página). Calificaciones acepta `?search=` para buscar por nemotécnico, período o ID. Importaciones acepta `?search=` por nombre de archivo. Auditoría acepta `?search=` por acción, módulo, descripción y usuario.

El factor se recibe como decimal no negativo, admite hasta 8 decimales y se devuelve como cadena decimal. No se aplica un rango tributario porque no está definido en los requisitos disponibles.

### Carga CSV

La carga acepta archivos `.csv` UTF-8 (con o sin BOM), de hasta 5 MiB, separadores coma, punto y coma, tabulación o barra vertical, comillas estándar y primera fila como encabezado provisional. Se validan la lectura, el formato y el contenido no vacío. Se guardan encabezados, filas originales, separador, tamaño y nombre para su consulta posterior. Las filas de distinto ancho se conservan; no se mapean a calificaciones mientras el formato definitivo siga pendiente.

## Pruebas

```powershell
python manage.py test
```

Las pruebas usan una base SQLite temporal de Django y no necesitan datos reales.
