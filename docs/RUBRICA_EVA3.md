# Comprobación de los 15 criterios EVA3 al 6 de diciembre

Fuente: tarea AAI 1398966, curso 56735, revisada el 5 de diciembre. Las ponderaciones suman 100. Esta matriz indica evidencias y límites; no asigna una nota.

| Criterio | Peso | Evidencia en este ZIP | Resultado y límite |
|---|---:|---|---|
| 3.1.1.1 Funciones y negocio | 5 | API, interfaz, HDU, 53 pruebas, CSV docente | Ingreso, consulta, cálculo, edición, baja, carga y auditoría comprobados |
| 3.1.1.2 Consistencia visual | 5 | GUIA_ESTILO, catálogo HDU, browser-review-2026-12-05 | Recorrido 390×844 registrado; revisión externa pendiente |
| 3.1.2.3 Estructura BD | 5 | Diez migraciones, modelo y diagrama, copia limpia | FK, llave única, 30 detalles y JSONB/BYTEA comprobados |
| 3.1.2.4 Normalización y consultas | 5 | Entidades separadas, índices, paginación, RP-01 | p95 0,984 s; consulta cumple 1,5 s. Carga35,359 s NO cumple5s |
| 3.1.3.5 Seguridad | 5 | SEGURIDAD, ESTANDARES E01–10, tests | Roles, aislamiento, CSRF, auditoría, rechazo de archivos y rollback comprobados |
| 3.1.3.6 Colaboración | 10 | Reparto real, historial Git local y REVISION_DEL_EQUIPO | Revisión y aceptación de compañeros requieren participación real |
| 3.1.4.7 Entorno | 5 | README, guía, locks, VALIDAR_NUAM.cmd | npm ci/build en copia nueva y migraciones/base nueva comprobados en este PC |
| 3.1.4.8 Documentación | 10 | Informe Word, guía, modelo, seguridad y protocolo | Preparada y revisada localmente; el equipo debe revisar su copia |
| 3.1.5.9 Cobertura | 10 | core/tests.py y PLAN_PRUEBAS | 53 casos automáticos; no equivale a todos los escenarios posibles |
| 3.1.5.10 Ejecución | 10 | tests-postgresql.log, performance.json, logs de copia limpia | 53 PASS34,052 s, build2,46 s; carga y consultas medidas |
| 3.1.5.11 Validación | 10 | HDU de oro, rollback, concurrencia, permisos, archivo docente | Validación técnica; validación independiente del equipo pendiente |
| 3.1.6.12 Esperado/obtenido | 5 | Tabla RT e informe, JSON actual e histórico | Se conservan también los resultados NO aprobados de carga |
| 3.1.6.13 Recomendaciones | 5 | PLAN_PRUEBAS, cierre, informe | Optimizar carga, repetir revisión independiente y medir infraestructura final |
| 3.1.6.14 Preguntas | 5 | Guía oral de Richard y recorrido por rol | Cada persona debe responder al profesor; no se acredita anticipadamente |
| 3.1.6.15 Informe | 5 | Informe Word con portada, índice, figuras, resultados y anexos | Copia local preparada; sin publicación ni envío por instrucción del usuario |

## Correcciones anteriores

EVA1: se mantiene el alcance del HDU, se relacionan necesidades con RF/RNF y pruebas, y se añade comparación concreta de metodologías y tendencias aplicadas. EVA2: se corrigen llave única, 30 detalles, aislamiento de todos los roles, CSV original/JSONB, estándares E-xx, guía de estilo y relaciones include/extend. El diagrama ya no atribuye importación al auditor. Las fechas reales de Jira, revisión de pares y defensa se distinguen de propuestas y trabajo automático.

## Límites de cierre

La meta de carga de 10.000 filas en5s no está cumplida en este equipo; no se modifica para aprobar. La revisión de compañeros/usabilidad y defensa requieren personas. Main, etiqueta y acceso docente no quedan acreditados por el ZIP; esta tarea no sube nada. No se promete 100 % ni calificación máxima.

## Demostración local

El 7 de diciembre Richard confirma que el docente solicita ejecutar el proyecto localmente. La demostración se prepara en este PC; no se requiere publicar la aplicación para esta presentación. La aceptación de compañeros y la defensa no se presentan como pruebas automáticas.
