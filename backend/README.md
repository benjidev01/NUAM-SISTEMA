# Backend NUAM

Implementación Django/DRF con PostgreSQL. La guía completa de instalación y pruebas está en [README de la raíz](../README.md). Modelos y migraciones en core; cálculo decimal en core/domain.py; validación y transacciones en core/services.py; endpoints en core/api.py.

No se publica .env, contraseñas ni archivos de datos reales. El registro técnico queda en logs/application.log; la auditoría de negocio se conserva en PostgreSQL. Para reproducir las pruebas usa manage.py test core y benchmark.py, según la guía.
