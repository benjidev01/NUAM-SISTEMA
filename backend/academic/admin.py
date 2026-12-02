from django.contrib import admin

from .models import CalificacionLocal, ImportacionCSV, LogAuditoria


@admin.register(CalificacionLocal)
class CalificacionLocalAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nemotecnico", "periodo", "factor", "updated_at")
    search_fields = ("nemotecnico", "periodo")


@admin.register(ImportacionCSV)
class ImportacionCSVAdmin(admin.ModelAdmin):
    list_display = ("nombre_archivo", "cantidad_filas", "usuario", "creado_en")
    readonly_fields = (
        "usuario",
        "nombre_archivo",
        "separador",
        "encabezados",
        "filas",
        "cantidad_filas",
        "tamano_bytes",
        "creado_en",
    )


@admin.register(LogAuditoria)
class LogAuditoriaAdmin(admin.ModelAdmin):
    list_display = ("fecha_hora", "usuario", "accion", "modulo", "objeto_id")
    list_filter = ("accion", "modulo")
    search_fields = ("usuario__username", "descripcion", "objeto_id")
    readonly_fields = (
        "usuario",
        "accion",
        "modulo",
        "objeto_id",
        "descripcion",
        "valores_anteriores",
        "valores_nuevos",
        "fecha_hora",
    )
