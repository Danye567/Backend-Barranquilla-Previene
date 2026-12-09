import csv
import io
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel, ValidationError
from sqlalchemy import insert, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.schemas.eventos import EventoCreate
from app.schemas.hogares import HogarCreate
from app.schemas.inmuebles import InmuebleCreate
from app.services.hogares import refresh_property_totals


FileType = Literal["inmuebles", "hogares", "eventos"]
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_UPLOAD_ROWS = 5000
CHUNK_SIZE = 500
IMPORTS: dict[str, tuple[str, str, type[BaseModel]]] = {
    "inmuebles": ("inmuebles", "id_inmueble", InmuebleCreate),
    "hogares": ("hogares", "id_hogar", HogarCreate),
    "eventos": ("eventos", "id_evento", EventoCreate),
}
NEIGHBORHOOD_CASES = {
    "LA CHINITA": "La Chinita",
    "LA LUZ": "La Luz",
    "LAS MALVINAS": "Las Malvinas",
    "CAMPO ALEGRE": "Campo Alegre",
    "EL BOSQUE": "El Bosque",
}


def import_csv(
    session: Session,
    tables: Mapping[str, Any],
    *,
    file_name: str | None,
    raw: bytes,
    file_type: FileType,
    confirm: bool,
) -> dict[str, Any]:
    if file_name is None or not file_name.lower().endswith(".csv"):
        raise ValueError("El archivo debe tener extensión .csv.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("El archivo supera el límite de 10 MB.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("El CSV debe estar codificado en UTF-8.") from exc

    table_name, id_field, schema = IMPORTS[file_type]
    reader = csv.DictReader(io.StringIO(text, newline=""))
    expected_headers = set(schema.model_fields)
    if reader.fieldnames is None or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("El CSV no tiene encabezados válidos o repite columnas.")
    if set(reader.fieldnames) != expected_headers:
        missing = sorted(expected_headers - set(reader.fieldnames))
        unknown = sorted(set(reader.fieldnames) - expected_headers)
        details = []
        if missing:
            details.append("Faltan columnas: " + ", ".join(missing))
        if unknown:
            details.append("Columnas no reconocidas: " + ", ".join(unknown))
        raise ValueError("; ".join(details))

    try:
        source_rows = list(reader)
    except csv.Error as exc:
        raise ValueError("El CSV contiene una fila mal formada.") from exc
    if not source_rows:
        raise ValueError("El CSV no contiene filas de datos.")
    if len(source_rows) > MAX_UPLOAD_ROWS:
        raise ValueError(f"El archivo supera el máximo de {MAX_UPLOAD_ROWS} filas.")

    errors: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    row_numbers: dict[str, int] = {}
    seen: set[str] = set()
    for row_number, raw_row in enumerate(source_rows, start=2):
        if None in raw_row:
            errors.append({"fila": row_number, "error": "La fila tiene más valores que columnas."})
            continue
        row = {
            key: value.strip() if isinstance(value, str) else value
            for key, value in raw_row.items()
        }
        row = {key: (None if value == "" else value) for key, value in row.items()}
        try:
            validated = schema.model_validate(row)
        except ValidationError as exc:
            message = "; ".join(
                f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
                for error in exc.errors()
            )
            errors.append({"fila": row_number, "error": message})
            continue

        if file_type == "inmuebles":
            validated = _apply_documented_property_cleaning(validated)
        record = validated.model_dump()
        record_id = str(record[id_field])
        if record_id in seen:
            errors.append(
                {
                    "fila": row_number,
                    "error": f"{id_field} duplicado dentro del archivo: {record_id}.",
                }
            )
            continue
        seen.add(record_id)
        records.append(record)
        row_numbers[record_id] = row_number

    table = tables[table_name]
    existing_ids: set[str] = set()
    record_ids = list(row_numbers)
    for start in range(0, len(record_ids), CHUNK_SIZE):
        chunk = record_ids[start : start + CHUNK_SIZE]
        existing_ids.update(
            str(value)
            for value in session.scalars(
                select(table.c[id_field]).where(table.c[id_field].in_(chunk))
            )
        )
    for record_id in sorted(existing_ids):
        errors.append(
            {
                "fila": row_numbers[record_id],
                "error": f"{id_field} ya existe en la base de datos: {record_id}.",
            }
        )

    if file_type in {"inmuebles", "eventos"}:
        _validate_foreign_keys(
            session,
            tables["zonas"],
            records,
            field="id_zona",
            row_key=id_field,
            row_numbers=row_numbers,
            errors=errors,
        )
    elif file_type == "hogares":
        _validate_foreign_keys(
            session,
            tables["inmuebles"],
            records,
            field="id_inmueble",
            row_key=id_field,
            row_numbers=row_numbers,
            errors=errors,
        )

    report = {
        "tipo_archivo": file_type,
        "filas_leidas": len(source_rows),
        "filas_validas": len(source_rows)
        - len({error["fila"] for error in errors}),
        "errores": errors,
        "guardado": False,
        "confirmacion_requerida": not confirm and not errors,
    }
    if errors or not confirm:
        return report

    try:
        session.execute(insert(table), records)
        if file_type == "hogares":
            for property_id in sorted({record["id_inmueble"] for record in records}):
                refresh_property_totals(session, tables, property_id)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise
    report["guardado"] = True
    return report


def _validate_foreign_keys(
    session: Session,
    referenced_table: Any,
    records: list[dict[str, Any]],
    *,
    field: str,
    row_key: str,
    row_numbers: Mapping[str, int],
    errors: list[dict[str, Any]],
) -> None:
    references = sorted({str(record[field]) for record in records})
    existing: set[str] = set()
    for start in range(0, len(references), CHUNK_SIZE):
        chunk = references[start : start + CHUNK_SIZE]
        if chunk:
            existing.update(
                str(value)
                for value in session.scalars(
                    select(referenced_table.c[field]).where(
                        referenced_table.c[field].in_(chunk)
                    )
                )
            )
    for record in records:
        reference = str(record[field])
        if reference not in existing:
            record_id = str(record[row_key])
            errors.append(
                {
                    "fila": row_numbers[record_id],
                    "error": f"{field} no existe en la base de datos: {reference}.",
                }
            )


def _apply_documented_property_cleaning(
    validated: InmuebleCreate,
) -> InmuebleCreate:
    updates: dict[str, Any] = {}
    if validated.barrio in NEIGHBORHOOD_CASES:
        updates["barrio"] = NEIGHBORHOOD_CASES[validated.barrio]
    if validated.latitud < 0:
        updates["latitud"] = validated.longitud
        updates["longitud"] = validated.latitud
    return validated.model_copy(update=updates) if updates else validated
