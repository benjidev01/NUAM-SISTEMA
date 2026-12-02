import csv
import io
from collections import Counter

from rest_framework.exceptions import ValidationError

CSV_DELIMITERS = (",", ";", "\t", "|")
MAX_CSV_SIZE = 5 * 1024 * 1024


def parse_csv_upload(upload):
    if not upload.name.lower().endswith(".csv"):
        raise ValidationError({"file": "El archivo debe tener extensión .csv."})
    if upload.size > MAX_CSV_SIZE:
        raise ValidationError({"file": "El archivo no puede superar los 5 MiB."})
    if upload.size == 0:
        raise ValidationError({"file": "El archivo CSV está vacío."})

    try:
        content = upload.read().decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValidationError(
            {"file": "El archivo debe estar codificado en UTF-8."}
        ) from exc

    if not content.strip():
        raise ValidationError({"file": "El archivo CSV está vacío."})

    candidates = []
    parse_errors = []
    for delimiter in CSV_DELIMITERS:
        try:
            records = [
                row
                for row in csv.reader(
                    io.StringIO(content, newline=""),
                    delimiter=delimiter,
                    strict=True,
                )
                if any(value.strip() for value in row)
            ]
        except csv.Error as exc:
            parse_errors.append(exc)
            continue

        frequencies = Counter(len(row) for row in records)
        most_common_count, most_common_frequency = (
            frequencies.most_common(1)[0] if frequencies else (1, 0)
        )
        multi_column_count = sum(len(row) > 1 for row in records)
        score = (
            multi_column_count * 1000
            + most_common_frequency * 10
            + most_common_count / 100
        )
        candidates.append((score, delimiter, records))

    if not candidates:
        detail = str(parse_errors[0]) if parse_errors else "Formato CSV inválido."
        raise ValidationError({"file": f"No se pudo interpretar el CSV: {detail}"})

    _, delimiter, records = max(candidates, key=lambda candidate: candidate[0])
    if not records:
        raise ValidationError({"file": "El archivo CSV no contiene registros."})

    headers, *rows = records
    if not any(value.strip() for value in headers):
        raise ValidationError({"file": "La primera fila debe contener encabezados."})

    return {
        "separador": delimiter,
        "encabezados": headers,
        "filas": rows,
    }
