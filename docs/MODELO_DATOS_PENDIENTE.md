# Modelo de datos NUAM - pendiente de validación

Entidades descritas en el informe anterior:
- Corredor
- Usuario
- Instrumento
- EventoDividendo
- CalificacionOriginalNUAM
- CalificacionLocal
- LogAuditoria

Antes de crear migraciones, Fabián debe validar atributos, cardinalidades, claves foráneas, restricciones e índices con el modelo del informe y el docente.

Decisiones importantes:
- Mantener precisión decimal para factores tributarios (no usar float para cálculos).
- Definir la estrategia de JSONB para valores antes/después de auditoría.
- Revisar aislamiento por corredor/tenant.
- Definir índices según consultas reales.
- Confirmar si la pauta exige una base NoSQL independiente o si PostgreSQL con JSONB satisface el alcance.
