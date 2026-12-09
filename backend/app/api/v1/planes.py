from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.core.parametros_plan import PLAN_RULES_APPROVED
from app.database.connection import get_db
from app.schemas.common import success
from app.services.plan import generate_and_persist_plan, simulate_plan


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
        meta={"plan_generado": bool(rows), "reglas_aprobadas": PLAN_RULES_APPROVED},
    )


@router.get("/simulacion")
def get_plan_simulation(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    try:
        result = simulate_plan(session, tables)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return success(result)


@router.post("/generar")
def generate_plan(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    try:
        result = generate_and_persist_plan(session, tables)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return success(result)
