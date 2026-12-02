# NUAM - Evaluación 3

Sistema académico NUAM: frontend React + Vite y API Django REST Framework. El backend usa SQLite local de forma predeterminada.

> El frontend es actualmente un prototipo y sus filas de demostración son ficticias. El esquema tributario detallado y el formato CSV final siguen pendientes de validación; no cargues datos reales.

## Requisitos

- Python 3.10 o superior.
- Node.js 20 o superior y npm.

## Ejecutar backend (Windows / PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Configura un `DJANGO_SECRET_KEY` local en `backend/.env`, luego:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

La API queda en `http://localhost:8000/api/`; estado: `http://localhost:8000/api/health/`. La base SQLite queda en `backend/db.sqlite3` y ambos archivos locales están ignorados por Git. Para detalles de autenticación, CSV y endpoints, consulta [backend/README.md](backend/README.md).

## Ejecutar frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite muestra la dirección local, normalmente `http://localhost:5173`.

## Conectar React

El prototipo todavía no consume la API. Configura el cliente HTTP para usar `http://localhost:8000/api/`, habilitar cookies (`credentials: "include"`) y usar el flujo CSRF/sesión descrito en [backend/README.md](backend/README.md). Mantén `localhost` en frontend y API para que las cookies de sesión funcionen en navegador. Los datos seed del frontend deben sustituirse al integrarlo; las respuestas de calificaciones incluyen `id`, `codigo`, `nemotecnico`, `periodo` y `factor`.

No subas `.env`, contraseñas, tokens, la base SQLite ni información personal.
