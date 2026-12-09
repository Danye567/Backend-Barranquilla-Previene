from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import success


router = APIRouter(prefix="/plan", tags=["planes"])
office_user = require_roles("oficina")


@router.get("")
def get_intervention_plan(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    plans = tables["plan_zonas"]
    zones = tables["zonas"]
    properties = tables["inmuebles"]
    coverage = (
        select(
            properties.c.id_zona,
            func.count().label("total_inmuebles"),
            func.coalesce(func.sum(properties.c.num_personas), 0).label("total_personas"),
        )
        .group_by(properties.c.id_zona)
        .subquery()
    )
    statement = (
        select(
            plans,
            zones.c.nombre_zona,
            zones.c.tipo_amenaza,
            zones.c.localidad,
            func.coalesce(coverage.c.total_inmuebles, 0).label("total_inmuebles"),
            func.coalesce(coverage.c.total_personas, 0).label("total_personas"),
        )
        .select_from(
            plans.join(zones, plans.c.id_zona == zones.c.id_zona)
            .outerjoin(coverage, plans.c.id_zona == coverage.c.id_zona)
        )
        .order_by(plans.c.orden, plans.c.id_zona)
    )
    rows = session.execute(statement).mappings().all()
    return success(
        [dict(row) for row in rows],
        meta={"plan_generado": bool(rows), "reglas_aprobadas": False},
    )


@router.get("/simulacion")
def simulate_plan(_: dict = Depends(office_user)) -> None:
    raise HTTPException(
        status_code=409,
        detail=(
            "Simulación bloqueada: faltan reglas aprobadas para las medidas y sus "
            "efectos sobre amenaza, vulnerabilidad y exposición."
        ),
    )


@router.post("/generar")
def generate_plan(_: dict = Depends(office_user)) -> None:
    raise HTTPException(
        status_code=409,
        detail="No se genera el plan hasta que el equipo apruebe las reglas de intervención y priorización.",
    )
