# Estándares verificables de esta implementación

Estos identificadores describen la versión integrada. No se presume que los códigos de documentos anteriores tengan la misma numeración.

| ID | Estándar | Dónde se aplica | Prueba o evidencia |
|---|---|---|---|
| E-01 | Consultas parametrizadas, nunca SQL de usuario concatenado | ORM en api/services | filtros inválidos, llave única |
| E-02 | Validar en servidor campos, tamaño, tipo y rango | services.validate_payload y domain.validate_details | límites, metadatos, CSV |
| E-03 | Escapar salida y rechazar fórmulas en textos CSV | React y validación de description/symbol | payload inválido y revisión UI |
| E-04 | Decimal desde texto y ocho decimales, suma estricta | domain.py | ejemploHDU, suma>1, redondeo |
| E-05 | Datos y log juntos; auditoría solo inserción | services.py, modelos y triggers | rollback y UPDATE SQL rechazado |
| E-06 | Error externo genérico y registro técnico separado | api.exception_handler, LOGGING | unexpected_error_returns_safe_message |
| E-07 | Fijar dependencias y no publicar secretos | archivos lock, .gitignore y setup_local | instalación/build y lista de archivos versionados |
| E-08 | Mínimo privilegio y corredor de sesión, también para admin | broker_for/own_record/visible_records | SCRUM-13, RT-03, todos los roles deBeta |
| E-09 | Sesiones HttpOnly, CSRF y cierre del lado servidor | Django sesión, login/logout | test_login_csrf_and_logout |
| E-10 | Límites y procesamiento transaccional de archivos | import_preview/import_confirm/save_batch | CSV incorrecto,10001filas,8MiB,reenvío y fallo del log en el lote |

Ejemplo para la interrogación: SCRUM-13 → E-08 y E-09 → sesión y consulta filtrada → prueba RT-03. El criterio exige403 y registro del intento: test_denied_access_returns_403_and_logs_security_event comprueba ambos, sin devolver datos de otra corredora.
