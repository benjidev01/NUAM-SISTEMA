import os
import re

from django.contrib.auth import authenticate, login, logout
from django.db import DatabaseError, connection, transaction
from django.db.models import Q
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import filters, mixins, status, viewsets
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .csv_import import parse_csv_upload
from .models import CalificacionLocal, ImportacionCSV, LogAuditoria
from .serializers import (
    CalificacionLocalSerializer,
    ImportacionCSVSerializer,
    LogAuditoriaSerializer,
)


def _calificacion_snapshot(instance):
    return {
        "id": instance.pk,
        "codigo": instance.codigo,
        "nemotecnico": instance.nemotecnico,
        "periodo": instance.periodo,
        "factor": format(instance.factor, ".8f"),
    }


def _record_audit(request, action, object_id, description, before=None, after=None):
    LogAuditoria.objects.create(
        usuario=request.user if request.user.is_authenticated else None,
        accion=action,
        modulo="calificaciones",
        objeto_id=str(object_id),
        descripcion=description,
        valores_anteriores=before,
        valores_nuevos=after,
    )


class CalificacionSearchFilter(filters.SearchFilter):
    def filter_queryset(self, request, queryset, view):
        terms = self.get_search_terms(request)
        if not terms:
            return queryset

        for term in terms:
            condition = (
                Q(nemotecnico__icontains=term)
                | Q(periodo__icontains=term)
            )
            code_match = re.fullmatch(r"CAL-(\d+)", term, flags=re.IGNORECASE)
            if code_match:
                condition |= Q(pk=int(code_match.group(1)))
            elif term.isdecimal():
                condition |= Q(pk=int(term))
            queryset = queryset.filter(condition)
        return queryset


class HealthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except DatabaseError:
            return Response(
                {"status": "error", "database": "unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({"status": "ok", "database": "ok"})


class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(csrf_protect)
    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return Response(
                {"detail": "Se requieren usuario y contraseña."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response(
                {"detail": "Credenciales inválidas."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, user)
        return Response(
            {"id": user.pk, "username": user.get_username()},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    def get(self, request):
        return Response(
            {
                "id": request.user.pk,
                "username": request.user.get_username(),
                "is_staff": request.user.is_staff,
            }
        )


class CalificacionLocalViewSet(viewsets.ModelViewSet):
    queryset = CalificacionLocal.objects.all()
    serializer_class = CalificacionLocalSerializer
    filter_backends = [CalificacionSearchFilter]
    search_fields = ["nemotecnico", "periodo"]

    def perform_create(self, serializer):
        with transaction.atomic():
            instance = serializer.save()
            _record_audit(
                self.request,
                "crear",
                instance.pk,
                f"Se creó la calificación {instance.codigo}.",
                after=_calificacion_snapshot(instance),
            )

    def perform_update(self, serializer):
        before = _calificacion_snapshot(serializer.instance)
        with transaction.atomic():
            instance = serializer.save()
            _record_audit(
                self.request,
                "actualizar",
                instance.pk,
                f"Se actualizó la calificación {instance.codigo}.",
                before=before,
                after=_calificacion_snapshot(instance),
            )

    def perform_destroy(self, instance):
        before = _calificacion_snapshot(instance)
        with transaction.atomic():
            _record_audit(
                self.request,
                "eliminar",
                instance.pk,
                f"Se eliminó la calificación {instance.codigo}.",
                before=before,
            )
            instance.delete()


class ImportacionCSVViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = ImportacionCSV.objects.select_related("usuario").all()
    serializer_class = ImportacionCSVSerializer
    parser_classes = [MultiPartParser, FormParser]
    filter_backends = [filters.SearchFilter]
    search_fields = ["nombre_archivo"]
    http_method_names = ["get", "post", "head", "options"]

    def create(self, request):
        upload = request.FILES.get("file")
        if upload is None:
            return Response(
                {"file": "Envía el archivo en el campo multipart 'file'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        parsed = parse_csv_upload(upload)
        file_name = os.path.basename(upload.name.replace("\\", "/"))
        with transaction.atomic():
            importacion = ImportacionCSV.objects.create(
                usuario=request.user,
                nombre_archivo=file_name,
                separador=parsed["separador"],
                encabezados=parsed["encabezados"],
                filas=parsed["filas"],
                cantidad_filas=len(parsed["filas"]),
                tamano_bytes=upload.size,
            )
            LogAuditoria.objects.create(
                usuario=request.user,
                accion="importar",
                modulo="importaciones",
                objeto_id=str(importacion.pk),
                descripcion=f"Se registró {file_name} con {len(parsed['filas'])} filas.",
                valores_nuevos={
                    "id": importacion.pk,
                    "nombre_archivo": file_name,
                    "cantidad_filas": len(parsed["filas"]),
                },
            )

        return Response(
            self.get_serializer(importacion).data,
            status=status.HTTP_201_CREATED,
        )


class LogAuditoriaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LogAuditoria.objects.select_related("usuario").all()
    serializer_class = LogAuditoriaSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["accion", "modulo", "descripcion", "usuario__username"]
