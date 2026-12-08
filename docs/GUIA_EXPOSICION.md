# Cómo explicar el aporte

Usar solo lo que cada integrante pueda mostrar y explicar. No atribuirse commits de compañeros ni declarar pruebas que no se ejecutaron.

Richard: «Preparé el entorno y conecté la interfaz con Django y PostgreSQL. Separé los datos por corredora, dejé el cálculo decimal y registré los cambios junto con sus datos. Preparé y ejecuté pruebas de funciones, seguridad y concurrencia. Para cada resultado puedo mostrar el caso, la salida y el archivo relacionado».

Ejemplo para seguir una historia Must: ingresar calificación → formulario en tres pasos (ConnectedApp.Editor) → POST /api/qualifications/ → validación en services/domain → Qualification y30FactorDetail → AuditEvent dentro de la misma transacción → prueba test_persist_and_requery y test_hdu_example_all_30_columns. Vincular este recorrido con la historia real en Jira al revisar el tablero; no inventar un identificador.

Si preguntan por seguridad: la pantalla no decide el dueño. `broker_for` toma la corredora de la sesión y `own_record` exige ese dueño para cambiar. Un Administrador de Beta tampoco puede tocar Alfa. Probarlo cambiando el ID, no solo mirando el menú.

Si preguntan por datos: la llave única evita que dos peticiones creen el mismo evento; la prueba concurrente espera una respuesta201 y otra409. La carga usa esa llave para actualizar. El archivo original y el log tienen vínculo al lote.

Si preguntan por decimales: Decimal se crea desde texto, se divide por montos8–19, se redondea HALF_UP a8posiciones y se vuelve a comprobar suma≤1. Un redondeo que produce1,00000001 se rechaza; no se agrega tolerancia.

Si preguntan por un fallo: se encontró que la versión inicial perdía registros al recargar. Ahora el servicio los guarda en PostgreSQL. Mostrar la misma calificación después de recargar y su evento en Auditoría. No confundir un error detectado por el desarrollador con retroalimentación de un usuario.

Antes de presentar, Benjamín y Fabián deben repetir el recorrido y completar una revisión real: fecha, quién probó, comentario, cambio realizado y nueva prueba. También deben explicar sus propios aportes. Esto no se puede completar escribiendo nombres de personas que no participaron en la revisión.
