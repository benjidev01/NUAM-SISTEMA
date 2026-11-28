# NUAM - Base inicial de desarrollo

Base de trabajo para la Evaluación 3 de Proyecto Integrado.

## Arquitectura acordada
- Frontend: React + Vite
- Backend: Django REST Framework (a desarrollar por Fabián)
- Base de datos: PostgreSQL (a desarrollar por Fabián)
- Despliegue y pruebas: responsabilidad principal de Richard

## Estado
Este repositorio contiene una base inicial de frontend navegable con datos ficticios.
**No es todavía un sistema conectado a la API ni una implementación tributaria real.**
No usar datos reales ni credenciales reales.

## Requisitos
- Node.js 20 o superior
- npm

## Ejecutar frontend
```bash
cd frontend
npm install
npm run dev
```
Abrir la URL local que muestra Vite (normalmente http://localhost:5173).

## Equipo y ramas sugeridas
- `main`: versión integrada y estable.
- `feature/frontend-benjamin`
- `feature/backend-fabian`
- `feature/testing-richard`

Cada integrante debe trabajar en su rama, hacer commits descriptivos y abrir Pull Request hacia `main`.
No subir `.env`, contraseñas, tokens ni datos personales.

## Próximos pasos
1. Fabián crea el backend Django, modelos, migraciones y API.
2. Benjamín conecta los componentes React a los endpoints reales.
3. Richard documenta instalación, prepara despliegue y ejecuta el plan de pruebas.
4. Los tres revisan los Pull Requests y validan el sistema integrado.
