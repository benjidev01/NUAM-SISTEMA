# Revisión del paquete por el equipo

Esta pauta permite comprobar la copia antes de presentarla. No es un acta aprobada: cada persona debe anotar lo que realmente hizo. No publicar contraseñas ni el archivo .env.

## Instalación y revisión cruzada

Una persona que no haya preparado la copia extrae el ZIP en otra carpeta y sigue README.md. Ejecuta VALIDAR_NUAM.cmd después de instalar las dependencias y aplicar las migraciones. Registra aquí la versión y conserva los archivos de la carpeta validacion.

| Dato | Completar después de ejecutar |
|---|---|
| Persona, fecha y equipo | |
| Versión o SHA256 del ZIP | |
| Python, Node y PostgreSQL | |
| Instalación desde la guía | |
| Resultado del validador | |
| Paso que hubo que corregir | |
| Corrección y nueva comprobación | |

## Recorrido de aceptación

| Tarea | Resultado esperado | Resultado observado y evidencia |
|---|---|---|
| Alfa crea el ejemplo del HDU | 30 factores; .52277431, .17400052 y .30322517 en 8, 9 y 11 | |
| Recargar y editar | Datos conservados; ajuste no borra montos originales | |
| Repetir llave o suma mayor que 1 | Rechazo sin guardar cambios parciales | |
| CSV válido y repetirlo | Vista previa, confirmar, actualizar sin duplicar | |
| CSV con errores | Filas identificadas; confirmación bloqueada | |
| Auditoría | Usuario, fecha y datos antes/después | |
| Beta solicita registro de Alfa | Sin acceso, incluso como administrador | |
| Auditor intenta escribir | Operación rechazada | |
| Borrar ajuste local | Confirmación requerida; oficial permanece | |
| Teclado y pantalla pequeña | Foco visible; botones accesibles; tabla con desplazamiento interno | |

## Observación de otra persona

Pedir a alguien de otro grupo que busque una calificación e intente crear el ejemplo sin indicarle dónde pulsar. Anotar su comentario tal como lo expresó, la dificultad concreta, el cambio realizado y el resultado de repetir la tarea. No completar esta sección con comentarios supuestos.

Persona y fecha: ____________________

Tarea y comentario: ____________________

Cambio y nueva comprobación: ____________________

## Defensa y decisión de cierre

Benjamín explica la interfaz y muestra su historia. Fabián explica la necesidad, prioridades y aceptación. Richard muestra entorno, integración, seguridad y pruebas; relaciona SCRUM-13, E-08/E-09 y RT-03. Cada uno responde primero la pregunta concreta del docente y después muestra su evidencia.

Registrar la revisión real de la rama antes de integrar. Este ZIP no publica cambios, no modifica Jira y no realiza el envío al AAI. Confirmar con el docente el plazo, número de grupo y formato formal de entrega.
