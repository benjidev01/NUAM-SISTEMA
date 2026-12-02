from rest_framework import serializers

from .models import CalificacionLocal, ImportacionCSV, LogAuditoria


class CalificacionLocalSerializer(serializers.ModelSerializer):
    codigo = serializers.CharField(read_only=True)

    class Meta:
        model = CalificacionLocal
        fields = [
            "id",
            "codigo",
            "nemotecnico",
            "periodo",
            "factor",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "codigo", "created_at", "updated_at"]

    def validate_nemotecnico(self, value):
        value = value.strip().upper()
        if not value:
            raise serializers.ValidationError("El nemotécnico no puede estar vacío.")
        return value

    def validate_periodo(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("El período no puede estar vacío.")
        return value


class ImportacionCSVSerializer(serializers.ModelSerializer):
    usuario = serializers.CharField(source="usuario.username", read_only=True)

    class Meta:
        model = ImportacionCSV
        fields = [
            "id",
            "usuario",
            "nombre_archivo",
            "separador",
            "encabezados",
            "filas",
            "cantidad_filas",
            "tamano_bytes",
            "creado_en",
        ]
        read_only_fields = fields


class LogAuditoriaSerializer(serializers.ModelSerializer):
    usuario_responsable = serializers.CharField(
        source="usuario.username",
        read_only=True,
        default=None,
    )

    class Meta:
        model = LogAuditoria
        fields = [
            "id",
            "fecha_hora",
            "usuario_responsable",
            "accion",
            "modulo",
            "objeto_id",
            "descripcion",
            "valores_anteriores",
            "valores_nuevos",
        ]
        read_only_fields = fields
