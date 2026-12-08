Revision local 7/12: 53 pruebas PASS34,052 s; build2,46 s. Carga10000:35,359 s (NO cumple5s), consultas p950,984 s (cumple1,5s), cero errores. Ver COMPROBACION_LOCAL_2026_12_07.txt. Los resultados fechados anteriores se conservan a continuacion.

# Resultados vigentes del 6 de diciembre de 2026

52 pruebas aprobadas en 34,822 s; build 2,91 s; diez migraciones. 10.000 registros: 31,035 s, p95consulta0,745 s, cero errores. Carga NO cumple5s; consulta cumple 1,5 s. Prueba adicional: auditoría por COPY conserva comillas, tildes, tabuladores, saltos y barras. El protocolo RP-01 y tests-postgresql.log contienen la ejecución actual. La sección siguiente conserva el protocolo y resultados históricos del 1 de diciembre, no sustituye la ejecución actual.

# Plan, ejecución y resultados — 1 diciembre 2026

Versión inicial de referencia: a66ccd5 (base de Benjamín). La extensión integrada incluye Django, PostgreSQL, servicios de negocio y ConnectedApp. Identificar la versión exacta con `git rev-parse HEAD` después de integrar la propuesta; no usar el hash de la base como si contuviera los cambios nuevos.

## Entorno y protocolo

Windows, Python3.14.2, PostgreSQL17.12 nativo, Django5.2.19, DRF3.16.1, Node24.16.0 y npm11.13.0. Datos ficticios. Pruebas automáticas en una base separada `test_nuam_eva3`, con migraciones reales. Backend: `python manage.py test core --verbosity 2 --noinput`. Compilación: `npm ci` y `npm run build` desde frontend.

La ejecución automática más reciente terminó con **44 pruebas aprobadas en 34,839 s**. La primera ejecución de26casos tuvo un fallo al usar para edición montos cuyo redondeo suma1,00000001: el servidor rechazó correctamente. Se incorporó ese caso como prueba de límite y se cambió el dato del caso de edición por64161879, que permite probar la modificación sin contradecir la regla. Las ejecuciones posteriores pasaron.

## Relación con el protocolo RT

| Caso | Datos/pasos | Esperado | Obtenido y evidencia | Estado |
|---|---|---|---|---|
| RT01 entorno | Instalar dependencias, migrar PostgreSQL y construir React | Sistema instalable y sin errores de esquema | Migraciones 1–7 aplicadas; check sin problemas; build correcto | Comprobado en entorno local; repetición por compañero pendiente |
| RT02 autenticación | Clave válida/incorrecta, sin CSRF, cerrar sesión,10fallos | Rechazo de acceso inválido, tokenCSRF obligatorio y cierre efectivo | Tests login_csrf_and_logout, login_rate_limit, unauthenticated_every_private_endpoint | Aprobado automático |
| RT03 aislamiento | Beta operador/admin/auditor solicitan ID privado de Alfa y lote CSV | Sin lectura, escritura, borrado ni descarga | Tests all_beta_roles_cannot_access_alfa, csv_scope_other_broker_cannot_download_or_confirm, tenant_in_payload_rejected | Aprobado automático |
| RT04 oficiales | Oficial y ajuste con misma llave; editar oficial; eliminar ajuste | Oficial inmutable; prioridad local; retorno al oficial | official_override_and_delete_restores | Aprobado automático |
| RT05 cálculo | HDU,30columnas, montos25/30 con mismo divisor | F8=.52277431,F9=.17400052,F11=.30322517; suma≤1 | hdu_example_all_30_columns | Aprobado automático |
| RT06 límites | Divisor0,9decimales,NaN,negativos,secuencias9999/10000,1.00000001/1.00000006/1.1 | No guardar | precision_negative_nan_and_float_rejected, strict_factor_sum_no_tolerance, half_up_overflow_is_rejected_not_tolerated, sequence_boundaries | Aprobado automático |
| RT07 duplicados | Repetición y dos peticiones simultáneas con igual llave | Una creación y un409; una sola auditoría | duplicate_manual_is_409, unique_constraint_even_without_api, simultaneous_same_key_only_one_record | Aprobado automático |
| RT08 edición/log | Cambiar monto9 a64161879; simular caída del log; alterar log mediante SQL | Recalcular, antes/después, revertir si falla log, no alterar auditoría | edit_recalculates_and_audits_before_after, audit_failure_rolls_back_entire_create, audit_update_blocked_in_database | Aprobado automático |
| RT09 eliminación | Confirmación falsa y verdadera; baja lógica | Cancelar conserva; confirmar oculta y registra | official_override_and_delete_restores | Aprobado automático; recorrido visual pendiente |
| RT10 CSV | Correcto, fila9999, duplicados internos, malUTF8, renombrado, reenvío, fallo última fila | Todo o nada; error por fila; original/hash; actualizar sin duplicar | Pruebas csv_* y confirm_rollback_on_late_conflict | Aprobado automático con formato del grupo; adaptador docente y archivos originales comprobados; lotes inválidos bloqueados |
| RT11 rendimiento | 2000 filas;100 consultas;10 trabajadores | Carga≤120 s,p95≤2 s,0errores (criterio local propuesto antes de ejecutar) | performance.json:81,953 s; mediana 0,630 s; p95 1,008 s;0errores | Aprobado en arnés Django/PostgreSQL; no producción |
| RT12 interfaz/usuarios | Navegador,formulario3pasos,recarga,edición,borrado,CSV y390px | Funciones conectadas y tabla con desplazamiento propio | Recorrido integrado comprobado; incidencia de fecha corregida y repetida; browser-review.md | Revisión de implementación realizada; opinión independiente e instalación por compañero pendientes |

El resultado de un testAPI no prueba automáticamente el navegador. Los tests de Django usan peticiones de prueba; el benchmark mide código y base de datos sin la red ni TLS. No se registraron Bandit,k6 ni pruebas de usuarios si no se ejecutaron.

## Comprobaciones adicionales

Filtros y paginación, valores inválidos de filtros,30columnasexactas, auditor solo lectura, metadatos obligatorios, llave inmutable al editar y respuesta genérica ante excepción interna. Véase core/tests.py y el log completo de ejecución.

## Revisión manual que debe completar el equipo

Otro integrante instala usando solo README. Anotar fecha, equipo, versiones y cualquier paso omitido. Ingresar con Alfa, crear el ejemplo, recargar y verificar persistencia; editar; cancelar/confirmar borrado; revisar log. Cerrar sesión y entrar con Beta y auditor. Importar los ejemplos válidos e inválidos; repetir. Revisar390/1440px y teclado. Cada observación del compañero se registra con cambio y nueva comprobación. No inventar comentarios ni firmas.

## Recomendaciones basadas en los resultados

1. Mantener pruebas de suma estricta y concurrencia como regresión antes de cada integración.
2. Revisar con el docente la política HALF_UP: aquí se rechaza cualquier exceso; no se redistribuye automáticamente una diferencia de redondeo.
3. Mantener transacción única de datos/log. Si se separa el log a otro servicio, diseñar una entrega transaccional fiable antes de reemplazarla.
4. Antes de producción, medir sobre infraestructura real, revisar índices con ese volumen, habilitarHTTPS y limitar privilegios/cachécompartida. El resultado local no acredita capacidad productiva.

## Regresión del HDU y revisión del 1 de diciembre

Se añadieron casos de ISFUT/actualización, tipos de mercado y rechazo de países, ajuste manual que conserva montos, límite individual del factor, catálogo de 30 nombres, vista previa completa, adaptación del CSV docente y conflicto de mercado antes de confirmar. Se probaron los dos archivos originales sin modificarlos.

En navegador se comprobó precarga CFI/2025, calendario con fecha 2025-12-10, ISFUT marcado, actualización 1.12345678 y el registro ficticio CFI-RICHARD. El cálculo de oro produjo los valores esperados. Se ajustó F8 a 0.5 y al volver a editar se conservó el monto 192770580.00000000. El archivo docente de 33 filas mostró 19 válidas/14 errores, confirmó bloqueo del botón y navegación a la segunda página de factores.

La matriz sigue distinguiendo prueba técnica de retroalimentación de un compañero: esta última no está realizada. No se afirma que las pruebas enumeren literalmente todos los escenarios posibles de un sistema productivo.
