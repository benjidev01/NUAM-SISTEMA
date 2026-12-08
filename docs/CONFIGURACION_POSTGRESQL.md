# Configuración de la demostración local

La copia preparada usa PostgreSQL 17, puerto 55432 y base nuam_eva3. Otra instalación normalmente usa el puerto 5432: la guía explica cómo configurarlo en .env. No se debe copiar la carpeta física de la base a otro computador.

## Memoria de PostgreSQL

En esta copia se detectó shared_buffers=400kB. Se cambió a 128MB y se comprobó el arranque. fsync y synchronous_commit siguen activados: no se desactiva la escritura segura para obtener un tiempo menor.

Para revisar tu propia instalación, desde pgAdmin o psql:

```sql
SHOW shared_buffers;
SHOW fsync;
SHOW synchronous_commit;
```

La configuración de referencia usa 128MB de shared_buffers. Si tu instalación tiene menos y cuentas con memoria disponible, una cuenta administradora puede consultar `SHOW config_file`, cambiar solamente `shared_buffers = '128MB'` en ese archivo y reiniciar su servidor PostgreSQL. El proyecto no cambia automáticamente el servidor de otro computador. Registrar la memoria y el conector junto al resultado de rendimiento.

## Conector Python

Las dependencias incluyen psycopg y su distribución binaria. En la comprobación final el conector binario instalado cargó correctamente. Los scripts de arranque y validación dejan que psycopg elija la implementación disponible; ya no fuerzan el respaldo Python.

Para ver qué conector estás usando, dentro de backend y con el entorno instalado:

```powershell
.\.venv\Scripts\python.exe -c "import psycopg; print(psycopg.pq.__impl__)"
```

Si habías definido PSYCOPG_IMPL=python para un diagnóstico anterior, esa variable afecta solo las terminales donde está definida. En una terminal nueva no hace falta establecerla. La guía conserva el respaldo con libpq oficial para los equipos donde el conector binario no esté disponible; no se cambian las protecciones de Windows.

## Estado del esquema

Hay diez migraciones. La novena comprueba juntos los eventos afectados por cada transacción y bloquea sus registros antes de validar, para evitar que dos cambios simultáneos dejen una suma mayor que uno. La décima elimina el índice simple duplicado de FactorDetail: la clave foránea permanece y el índice único por calificación/columna ya permite buscar por calificación.
