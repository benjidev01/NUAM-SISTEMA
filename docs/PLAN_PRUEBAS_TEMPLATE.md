# Plantilla anterior — referencia histórica

El protocolo actualizado, resultados ejecutados y pendientes reales están en [PLAN_PRUEBAS.md](PLAN_PRUEBAS.md). La tabla siguiente es la plantilla original sin ejecución y se conserva como antecedente.

| ID | Módulo | Precondición | Pasos | Resultado esperado | Resultado obtenido | Estado | Evidencia |
|---|---|---|---|---|---|---|---|
| PT-01 | Login | Usuario de prueba activo | Iniciar sesión con credenciales válidas | Acceso autorizado | Pendiente | Pendiente | |
| PT-02 | Login | Credenciales incorrectas | Intentar iniciar sesión | Acceso rechazado sin filtrar detalles | Pendiente | Pendiente | |
| PT-03 | Calificación | Sesión válida | Crear registro con datos válidos | Registro guardado y visible | Pendiente | Pendiente | |
| PT-04 | Cálculo | Montos de prueba conocidos | Calcular factores | Resultado decimal con 8 posiciones | Pendiente | Pendiente | |
| PT-05 | CSV | Archivo con estructura válida | Previsualizar y confirmar | Importación íntegra | Pendiente | Pendiente | |
| PT-06 | CSV | Archivo con una fila inválida | Intentar confirmar | Rechazo controlado sin importación parcial | Pendiente | Pendiente | |
| PT-07 | Seguridad | Usuario de corredor A | Solicitar recurso privado del corredor B | Acceso denegado | Pendiente | Pendiente | |
| PT-08 | Auditoría | Registro existente | Modificar calificación | Evento de auditoría generado | Pendiente | Pendiente | |

Registrar fecha, responsable, entorno, versión/commit, datos usados y captura o log por cada ejecución.
