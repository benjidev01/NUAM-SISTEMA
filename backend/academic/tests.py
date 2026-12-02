from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from .csv_import import parse_csv_upload
from .models import CalificacionLocal, ImportacionCSV, LogAuditoria
from .serializers import CalificacionLocalSerializer


class CalificacionLocalModelTests(TestCase):
    def test_factor_preserves_eight_decimal_places(self):
        calificacion = CalificacionLocal.objects.create(
            nemotecnico="CHILE",
            periodo="2026",
            factor=Decimal("0.51526078"),
        )
        calificacion.refresh_from_db()
        self.assertEqual(calificacion.factor, Decimal("0.51526078"))
        self.assertEqual(calificacion.codigo, f"CAL-{calificacion.pk:03d}")


class CalificacionLocalSerializerTests(TestCase):
    def test_normalizes_symbol_and_requires_factor_with_at_most_eight_decimals(self):
        serializer = CalificacionLocalSerializer(
            data={
                "nemotecnico": "  chile ",
                "periodo": "2026",
                "factor": "0.51526078",
            }
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["nemotecnico"], "CHILE")

        invalid = CalificacionLocalSerializer(
            data={
                "nemotecnico": "CHILE",
                "periodo": "2026",
                "factor": "0.123456789",
            }
        )
        self.assertFalse(invalid.is_valid())
        self.assertIn("factor", invalid.errors)

        negative = CalificacionLocalSerializer(
            data={
                "nemotecnico": "CHILE",
                "periodo": "2026",
                "factor": "-0.1",
            }
        )
        self.assertFalse(negative.is_valid())
        self.assertIn("factor", negative.errors)


class ApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="operador",
            password="test-password-123",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_health_is_public_and_checks_sqlite(self):
        client = APIClient()
        response = client.get(
            "/api/health/",
            HTTP_ORIGIN="http://localhost:5173",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})
        self.assertEqual(
            response["Access-Control-Allow-Origin"],
            "http://localhost:5173",
        )

    def test_session_login_requires_csrf_and_does_not_expose_password(self):
        client = APIClient(enforce_csrf_checks=True)
        csrf_response = client.get("/api/auth/csrf/")
        csrf_token = csrf_response.data["csrfToken"]

        rejected = client.post(
            "/api/auth/login/",
            {"username": "operador", "password": "test-password-123"},
            format="json",
        )
        self.assertEqual(rejected.status_code, 403)

        accepted = client.post(
            "/api/auth/login/",
            {"username": "operador", "password": "test-password-123"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(accepted.status_code, 200, accepted.data)
        self.assertNotIn("password", accepted.data)
        self.assertEqual(client.get("/api/auth/me/").status_code, 200)

    def test_calificacion_crud_is_authenticated_and_audited(self):
        client = APIClient()
        self.assertEqual(client.get("/api/calificaciones/").status_code, 401)

        created = self.client.post(
            "/api/calificaciones/",
            {
                "nemotecnico": "copec",
                "periodo": "2025",
                "factor": "0.75000000",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["nemotecnico"], "COPEC")
        self.assertEqual(created.data["factor"], "0.75000000")
        pk = created.data["id"]

        found = self.client.get("/api/calificaciones/?search=COPEC")
        self.assertEqual(found.status_code, 200)
        self.assertEqual(found.data["results"][0]["id"], pk)
        found_by_code = self.client.get("/api/calificaciones/?search=CAL-001")
        self.assertEqual(found_by_code.status_code, 200)
        self.assertEqual(found_by_code.data["results"][0]["id"], pk)

        updated = self.client.patch(
            f"/api/calificaciones/{pk}/",
            {"factor": "0.50000001"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["factor"], "0.50000001")

        deleted = self.client.delete(f"/api/calificaciones/{pk}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(CalificacionLocal.objects.filter(pk=pk).exists())
        self.assertEqual(
            list(LogAuditoria.objects.values_list("accion", flat=True)),
            ["eliminar", "actualizar", "crear"],
        )

    def test_csv_import_persists_rows_and_audit_event(self):
        upload = SimpleUploadedFile(
            "calificaciones.csv",
            b"nemotecnico;periodo;factor\r\nCHILE;2026;0.51526078\r\n",
            content_type="text/csv",
        )
        response = self.client.post(
            "/api/importaciones/",
            {"file": upload},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, response.data)
        imported = ImportacionCSV.objects.get(pk=response.data["id"])
        self.assertEqual(imported.encabezados, ["nemotecnico", "periodo", "factor"])
        self.assertEqual(imported.filas, [["CHILE", "2026", "0.51526078"]])
        self.assertEqual(imported.cantidad_filas, 1)
        self.assertEqual(LogAuditoria.objects.get().accion, "importar")

        retrieved = self.client.get(f"/api/importaciones/{imported.pk}/")
        self.assertEqual(retrieved.status_code, 200)
        self.assertEqual(retrieved.data["nombre_archivo"], "calificaciones.csv")

    def test_csv_import_rejects_bad_extension_and_malformed_csv(self):
        wrong_extension = SimpleUploadedFile("data.txt", b"a,b\n1,2\n")
        response = self.client.post(
            "/api/importaciones/",
            {"file": wrong_extension},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ImportacionCSV.objects.count(), 0)

        malformed = SimpleUploadedFile("bad.csv", b'a,b\n"unfinished,2\n')
        response = self.client.post(
            "/api/importaciones/",
            {"file": malformed},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ImportacionCSV.objects.count(), 0)
        self.assertEqual(LogAuditoria.objects.count(), 0)

    def test_csv_parser_detects_delimiter_and_preserves_uneven_rows(self):
        upload = SimpleUploadedFile(
            "input.csv",
            b"a|b\n1|2|extra\n3\n",
        )
        parsed = parse_csv_upload(upload)
        self.assertEqual(parsed["separador"], "|")
        self.assertEqual(parsed["encabezados"], ["a", "b"])
        self.assertEqual(parsed["filas"], [["1", "2", "extra"], ["3"]])

    def test_audit_endpoint_is_read_only(self):
        response = self.client.post("/api/auditoria/", {}, format="json")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(self.client.get("/api/auditoria/").status_code, 200)

