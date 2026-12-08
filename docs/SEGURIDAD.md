# Controles y límites de seguridad

Fuente de clasificación: [OWASP Top 10:2025](https://top10.owasp.org/2025/). Este cuadro corrige los números de 2021 utilizados en la EVA2; no equivale a una certificación de seguridad.

| Riesgo 2025 | Control concreto | Código y comprobación |
|---|---|---|
| A01 Acceso roto | Sesión obligatoria, filtrado por corredora y permisos incluso para admin/auditor | api.broker_for/own_record/visible_records; pruebas de Beta contra Alfa y de cargas ajenas |
| A02 Mala configuración | Secretos fuera de Git; hosts explícitos; cookies seguras fuera de DEBUG | config/settings.py, setup_local.py; `manage.py check` |
| A03 Cadena de suministro | Dependencias fijadas y fuentes oficiales | requirements.lock.txt, package-lock.json; revisión de dependencias pendiente de repetición antes de publicar |
| A04 Fallos criptográficos | Hash Django para contraseñas; no registrar claves; HTTPS requerido fuera del entorno local | auth Django, sesión HttpOnly; no se declara HTTPS local |
| A05 Inyección | ORM parametrizado, columnas y tipos validados, React escapa texto; se rechazan fórmulas de CSV | services.validate_payload; pruebas de entradas inválidas |
| A06 Diseño inseguro | Reglas comunes, llave única, transacciones, fuente oficial inmutable | domain.py, services.py y migraciones |
| A07 Autenticación | Inicio/cierre de sesión, rotación de sesión y CSRF; máximo10 intentos fallidos por5min/IP | login_view y pruebas con CSRF real |
| A08 Integridad de datos | Original/hash de CSV, errores por fila, confirmación todo o nada, idempotencia de lote | import_preview/import_confirm; pruebas de reenvío y reversión |
| A09 Registro y alertas | Antes/después, usuario, corredora, fecha, origen y lote; inmutable en base | AuditEvent y triggers; alertas automáticas de operación quedan como mejora |
| A10 Excepciones | Respuestas genéricas, transacciones y log técnico separado sin cuerpo/credenciales | exception_handler; pruebas de falla de auditoría |

## Matriz de acceso corregida

| Operación | Sin sesión | Operador | Administrador | Auditor |
|---|---|---|---|---|
| Consultar oficiales | No | Sí | Sí | Sí |
| Consultar ajustes propios | No | Sí | Sí | Sí |
| Crear/modificar/eliminar/cargar propios | No | Sí | Sí | No |
| Leer/escribir otra corredora | No | No | No | No |
| Leer log propio | No | Sí | Sí | Sí |
| Modificar/borrar log u oficiales | No | No | No | No |

## Cambio respecto al diseño JWT/RLS

Se mantiene React, DRF y PostgreSQL. Se implementó sesión Django con cookie HttpOnly y CSRF porque la aplicación funciona bajo el mismo origen mediante el proxy. Permite cierre e invalidación en el servidor y evita almacenar JWT en el navegador. No se afirma que JWT o RLS estén implementados. El aislamiento se demuestra en la API con pruebas de consulta y modificación para todos los roles. Una evolución a clientes externos exigiría revisar autenticación, CORS y almacenamiento de tokens.

El entorno local es para datos ficticios: DEBUG=True y HTTP de bucle local. Para producción: servidor WSGI, HTTPS, DEBUG=False, hosts restringidos, secreto propio, rol de base con privilegios mínimos, respaldo/restauración, monitoreo y caché de intentos compartida. El limitador de intentos actual usa memoria de un proceso, apropiada para esta demostración; no ofrece protección distribuida. No publicar el servidor de desarrollo.
