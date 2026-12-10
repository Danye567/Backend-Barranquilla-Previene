import csv
import io
import json
import zipfile
from collections.abc import Mapping
from datetime import date, timedelta
from xml.etree import ElementTree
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
    """Revisa y, si se confirma, guarda un archivo CSV, TXT, XLSX o JSON.

    Conserva el nombre import_csv porque la ruta y las pruebas ya lo usan.
    Cada formato se convierte primero en encabezados + filas, y desde ahí
    la validación es la misma para todos.
    """
    extension = _extension(file_name)
    if extension not in READERS:
        raise ValueError(
            "El archivo debe ser .csv, .txt, .xlsx o .json "
            "(los Excel antiguos .xls deben guardarse como .xlsx)."
        )
    if len(raw) > MAX_UPLOAD_BYTES:
        raise ValueError("El archivo supera el límite de 10 MB.")

    table_name, id_field, schema = IMPORTS[file_type]
    headers, source_rows, line_numbers = READERS[extension](raw)
    expected_headers = set(schema.model_fields)
    if not headers or len(headers) != len(set(headers)):
        raise ValueError("El archivo no tiene encabezados válidos o repite columnas.")
    if set(headers) != expected_headers:
        missing = sorted(expected_headers - set(headers))
        unknown = sorted(set(headers) - expected_headers)
        details = []
        if missing:
            details.append("Faltan columnas: " + ", ".join(missing))
        if unknown:
            details.append("Columnas no reconocidas: " + ", ".join(unknown))
        raise ValueError("; ".join(details))

    if not source_rows:
        raise ValueError("El archivo no contiene filas de datos.")
    if len(source_rows) > MAX_UPLOAD_ROWS:
        raise ValueError(f"El archivo supera el máximo de {MAX_UPLOAD_ROWS} filas.")

    date_fields = {
        name
        for name, field in schema.model_fields.items()
        if "date" in str(field.annotation)
    }
    errors: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    row_numbers: dict[str, int] = {}
    seen: set[str] = set()
    for row_number, raw_row in zip(line_numbers, source_rows):
        if not isinstance(raw_row, dict):
            errors.append({"fila": row_number, "error": "El registro no es un objeto con columnas."})
            continue
        if None in raw_row:
            errors.append({"fila": row_number, "error": "La fila tiene más valores que columnas."})
            continue
        if set(raw_row) != expected_headers:
            errors.append(
                {"fila": row_number, "error": "El registro no tiene las mismas columnas que el encabezado."}
            )
            continue
        row = {
            key: value.strip() if isinstance(value, str) else value
            for key, value in raw_row.items()
        }
        row = {key: (None if value == "" else value) for key, value in row.items()}
        if extension == ".xlsx":
            row = _excel_dates(row, date_fields)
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


# ---------------------------------------------------------------------------
# Lectores por formato. Cada uno devuelve (encabezados, filas, número de cada
# fila) para que los errores digan la fila que ve el usuario en su archivo.
# ---------------------------------------------------------------------------

Rows = tuple[list[str], list[Any], list[int]]
XLSX_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
EXCEL_EPOCH = date(1899, 12, 30)


def _extension(file_name: str | None) -> str:
    if not file_name or "." not in file_name:
        return ""
    return "." + file_name.rsplit(".", 1)[1].lower()


def _decode(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("El archivo debe estar codificado en UTF-8.") from exc


def _read_delimited(text: str, delimiter: str) -> Rows:
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    try:
        rows = list(reader)
    except csv.Error as exc:
        raise ValueError("El archivo contiene una fila mal formada.") from exc
    return list(reader.fieldnames or []), rows, list(range(2, len(rows) + 2))


def _read_csv(raw: bytes) -> Rows:
    return _read_delimited(_decode(raw), ",")


def _read_txt(raw: bytes) -> Rows:
    """Texto con columnas separadas por tabulador, punto y coma, coma o barra."""
    text = _decode(raw)
    first_line = text.split("\n", 1)[0]
    delimiter = max("\t;,|", key=first_line.count)
    return _read_delimited(text, delimiter)


def _read_json(raw: bytes) -> Rows:
    """Lista de objetos, o un objeto con esa lista en "data" o en el tipo de archivo."""
    try:
        content = json.loads(_decode(raw))
    except json.JSONDecodeError as exc:
        raise ValueError(f"El JSON no es válido (línea {exc.lineno}).") from exc
    if isinstance(content, dict):
        lists = [value for value in content.values() if isinstance(value, list)]
        content = content.get("data", lists[0] if len(lists) == 1 else None)
    if not isinstance(content, list):
        raise ValueError("El JSON debe ser una lista de registros.")
    if not content:
        return [], [], []
    if not isinstance(content[0], dict):
        raise ValueError("Cada registro del JSON debe ser un objeto con columnas.")
    return list(content[0]), content, list(range(1, len(content) + 1))


def _read_xlsx(raw: bytes) -> Rows:
    """Lee la primera hoja de un .xlsx con la librería estándar (zip + XML)."""
    try:
        book = zipfile.ZipFile(io.BytesIO(raw))
        shared: list[str] = []
        if "xl/sharedStrings.xml" in book.namelist():
            root = ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
            shared = [
                "".join(text.text or "" for text in item.iter(f"{{{XLSX_NS['m']}}}t"))
                for item in root.findall("m:si", XLSX_NS)
            ]
        sheets = sorted(
            name for name in book.namelist()
            if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
        )
        if not sheets:
            raise ValueError("El Excel no tiene hojas.")
        sheet = ElementTree.fromstring(book.read(sheets[0]))
    except (zipfile.BadZipFile, ElementTree.ParseError, KeyError) as exc:
        raise ValueError("No se pudo leer el Excel. Guárdelo como .xlsx e intente de nuevo.") from exc

    table: list[tuple[int, dict[int, str]]] = []
    for row in sheet.iter(f"{{{XLSX_NS['m']}}}row"):
        cells: dict[int, str] = {}
        for cell in row.findall("m:c", XLSX_NS):
            column = _column_index(cell.get("r", ""))
            kind = cell.get("t", "n")
            if kind == "inlineStr":
                value = "".join(t.text or "" for t in cell.iter(f"{{{XLSX_NS['m']}}}t"))
            else:
                node = cell.find("m:v", XLSX_NS)
                value = node.text or "" if node is not None else ""
                if kind == "s" and value:
                    value = shared[int(value)]
                elif kind == "n":
                    value = _clean_number(value)
            cells[column if column >= 0 else len(cells)] = value
        if any(value.strip() for value in cells.values()):
            table.append((int(row.get("r", len(table) + 1)), cells))
    if not table:
        return [], [], []

    _, header_cells = table[0]
    columns = [i for i in sorted(header_cells) if header_cells[i].strip()]
    headers = [header_cells[i].strip() for i in columns]
    rows = [{headers[n]: cells.get(i, "") for n, i in enumerate(columns)} for _, cells in table[1:]]
    return headers, rows, [number for number, _ in table[1:]]


def _column_index(reference: str) -> int:
    letters = "".join(char for char in reference if char.isalpha())
    index = 0
    for char in letters.upper():
        index = index * 26 + (ord(char) - 64)
    return index - 1


def _clean_number(value: str) -> str:
    """Excel guarda 3 como "3" pero a veces 3.0 o 0.30000000000000004."""
    try:
        number = float(value)
    except ValueError:
        return value
    if number.is_integer():
        return str(int(number))
    return repr(round(number, 10))


def _excel_dates(row: dict[str, Any], date_fields: set[str]) -> dict[str, Any]:
    """Una fecha con formato de fecha en Excel llega como número de días."""
    for field in date_fields:
        value = row.get(field)
        if isinstance(value, str) and value.isdigit():
            row[field] = (EXCEL_EPOCH + timedelta(days=int(value))).isoformat()
    return row


READERS = {
    ".csv": _read_csv,
    ".txt": _read_txt,
    ".xlsx": _read_xlsx,
    ".json": _read_json,
}
