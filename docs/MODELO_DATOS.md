# Modelo implementado

La calificación representa un evento identificado por instrumento, ejercicio y secuencia dentro de una corredora. `broker=NULL` identifica la fuente oficial. Un ajuste local con la misma llave se muestra antes que el oficial. Eliminarlo lógicamente permite volver a mostrar el oficial.

```mermaid
erDiagram
  Broker ||--o{ Profile : pertenece
  User ||--|| Profile : identifica
  Broker ||--o{ Qualification : mantiene
  Instrument ||--o{ Qualification : identifica
  Qualification ||--|{ FactorDetail : contiene_30
  Broker ||--o{ ImportBatch : carga
  User ||--o{ ImportBatch : realiza
  ImportBatch o|--o{ AuditEvent : origina
  Broker ||--o{ AuditEvent : posee
  User ||--o{ AuditEvent : registra
```

| Entidad | Atributos y función |
|---|---|
| Broker | PK, nombre único; corredora ficticia |
| User/Profile | Usuario Django con hash, FK corredora y rol; una cuenta no elige su corredora desde una petición |
| Instrument | Nemotécnico único (50 caracteres) y mercado; evita repetir el mercado en cada detalle |
| Qualification | UUID, FK corredora/instrumento, ejercicio, secuencia, fecha de pago, dividendo, valor histórico, descripción, ISFUT, factor de actualización, modo, fuente, baja lógica y hora de modificación |
| FactorDetail | PK, FK calificación, columna 8–37, monto NUMERIC(24,8), factor NUMERIC(12,8); 30 filas por calificación |
| ImportBatch | UUID, FK usuario/corredora, original BYTEA, SHA-256, nombre, hora, filas/errores JSONB y confirmación |
| AuditEvent | UUID, FK usuario/corredora/lote, registro afectado, hora, acción y antes/después JSONB |

Normalización: el mercado depende del instrumento, el rol y corredora dependen de la cuenta, y cada factor depende de una sola calificación y columna. No se guardan 30 columnas repetidas en la tabla principal ni se copia el registro oficial a otra corredora. Los JSONB se usan para instantáneas históricas y cargas, no para reemplazar claves ni relaciones de negocio.

Mercados permitidos: Acciones, CFI y Fondos mutuos, también restringidos en PostgreSQL. Cada factor está entre 0 y 1; factor de actualización no negativo.

Restricciones: llave única local `(broker,instrument,year,sequence)`; índice único parcial para oficial; secuencia local >10000; ejercicio1900–2200; montos y factores no negativos; columna8–37; columna única por calificación. Triggers diferidos comprueban30detalles y suma8–19≤1 al confirmar la transacción. Triggers de PostgreSQL impiden modificar datos oficiales y cambiar/borrar auditoría. Las reglas también se validan antes en el servicio para presentar errores comprensibles.

Índices: corredora/ejercicio/baja, instrumento/ejercicio/secuencia y corredora/fecha de auditoría. Consulta paginada de25, máximo100, con `select_related` y `ArraySubquery` para recuperar los detalles ordenados como JSON sin crear 30 objetos ORM por cada resultado. La prioridad local se resuelve con una subconsulta Exists antes de filtrar.

La migración 0008 conserva la comprobación diferida de 30 detalles y suma ≤1, pero encola los eventos afectados mediante tablas de transición. La cola es temporal de cada conexión y se vacía al confirmar. Se vuelve a programar una comprobación si un evento cambia después de forzar restricciones inmediatas. No se desactivan CHECK, claves foráneas, protección de la fuente oficial ni auditoría. La carga escribe los detalles numéricos validados mediante COPY dentro de la misma transacción; el texto del CSV no se ejecuta como SQL.

El original CSV se relaciona con el log mediante ImportBatch. Así puede recuperarse exactamente el archivo recibido y comprobarse su hash. En nube se puede mover ese binario a almacenamiento privado y conservar su clave/hash en PostgreSQL; requiere HTTPS, copia de seguridad y permisos de infraestructura. Esta proyección no se presenta como despliegue cloud ejecutado.
