import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import success
from app.services.risk import MODEL_APPROVED, calculate_and_persist_risks


router = APIRouter(tags=["riesgos"])
office_user = require_roles("oficina")
RISK_FIELDS = (
    "id_inmueble",
    "amenaza",
    "vulnerabilidad_fisica",
    "vulnerabilidad_social",
    "exposicion",
    "puntaje",
    "nivel",
    "posicion",
    "incompleto",
    "explicacion",
    "calculado_en",
)


@router.get("/riesgos")
def list_risk_results(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    nivel: str | None = None,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    risks = tables["resultados_riesgo"]
    conditions = []
    if nivel:
        if nivel not in {"critico", "alto", "medio", "bajo"}:
            raise HTTPException(status_code=422, detail="El nivel de riesgo no es válido.")
        conditions.append(risks.c.nivel == nivel)
    rows = session.execute(
        select(risks)
        .where(*conditions)
        .order_by(risks.c.posicion.asc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    ).mappings().all()
    total = session.scalar(select(func.count()).select_from(risks).where(*conditions))
    return success(
        [dict(row) for row in rows],
        meta={
            "page": page,
            "page_size": page_size,
            "total": int(total or 0),
            "modelo_aprobado": MODEL_APPROVED,
        },
    )


@router.post("/riesgos/calcular")
def calculate_risk(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    try:
        result = calculate_and_persist_risks(session, tables)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return success(result)


@router.get("/resultados.csv")
def export_results_csv(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> StreamingResponse:
    risks = tables["resultados_riesgo"]
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(RISK_FIELDS)
    for row in session.execute(select(risks).order_by(risks.c.posicion.asc())).mappings():
        writer.writerow([_csv_safe(row[field]) for field in RISK_FIELDS])
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="resultados.csv"'},
    )


def _csv_safe(value):
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value
