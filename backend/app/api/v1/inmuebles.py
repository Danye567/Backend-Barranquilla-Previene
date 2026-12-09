from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, insert, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import success
from app.schemas.inmuebles import InmuebleCreate, InmuebleUpdate


router = APIRouter(prefix="/inmuebles", tags=["inmuebles"])
office_user = require_roles("oficina")
AGGREGATE_FIELDS = {
    "num_hogares",
    "num_personas",
    "menores_5",
    "adultos_mayores",
    "personas_discapacidad",
}


@router.get("")
def list_properties(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    q: str | None = Query(default=None, max_length=100),
    localidad: str | None = Query(default=None, max_length=50),
    barrio: str | None = Query(default=None, max_length=60),
    id_zona: str | None = Query(default=None, max_length=10),
    tipo_amenaza: str | None = Query(default=None),
    nivel: str | None = Query(default=None),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict[str, Any]:
    properties = tables["inmuebles"]
    risks = tables["resultados_riesgo"]
    conditions = []
    for column, value in (
        ("localidad", localidad),
        ("barrio", barrio),
        ("id_zona", id_zona),
        ("tipo_amenaza", tipo_amenaza),
    ):
        if value is not None:
            conditions.append(properties.c[column] == value)
    if nivel is not None:
        if nivel not in {"critico", "alto", "medio", "bajo"}:
            raise HTTPException(status_code=422, detail="El nivel de riesgo no es válido.")
        conditions.append(risks.c.nivel == nivel)
    if q:
        conditions.append(
            properties.c.id_inmueble.like(f"%{q}%")
            | properties.c.direccion_aprox.like(f"%{q}%")
            | properties.c.barrio.like(f"%{q}%")
        )

    statement = (
        select(
            properties,
            risks.c.puntaje.label("puntaje"),
            risks.c.nivel.label("nivel"),
            risks.c.posicion.label("posicion"),
            risks.c.incompleto.label("incompleto"),
            risks.c.explicacion.label("explicacion"),
        )
        .select_from(properties.outerjoin(
            risks, properties.c.id_inmueble == risks.c.id_inmueble
        ))
        .where(*conditions)
        .order_by(
            case((risks.c.posicion.is_(None), 1), else_=0),
            risks.c.posicion.asc(),
            properties.c.id_inmueble.asc(),
        )
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    rows = session.execute(statement).mappings().all()
    count_stmt = (
        select(func.count())
        .select_from(properties.outerjoin(
            risks, properties.c.id_inmueble == risks.c.id_inmueble
        ))
        .where(*conditions)
    )
    return success(
        [dict(row) for row in rows],
        meta={
            "page": page,
            "page_size": page_size,
            "total": int(session.scalar(count_stmt) or 0),
            "riesgo_calculado": bool(session.scalar(select(func.count()).select_from(risks))),
        },
    )


@router.get("/{property_id}")
def get_property(
    property_id: str,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    properties = tables["inmuebles"]
    risks = tables["resultados_riesgo"]
    row = session.execute(
        select(
            properties,
            risks.c.amenaza.label("amenaza"),
            risks.c.vulnerabilidad_fisica.label("vulnerabilidad_fisica"),
            risks.c.vulnerabilidad_social.label("vulnerabilidad_social"),
            risks.c.exposicion.label("exposicion"),
            risks.c.puntaje.label("puntaje"),
            risks.c.nivel.label("nivel"),
            risks.c.posicion.label("posicion"),
            risks.c.incompleto.label("incompleto"),
            risks.c.explicacion.label("explicacion"),
        )
        .select_from(properties.outerjoin(
            risks, properties.c.id_inmueble == risks.c.id_inmueble
        ))
        .where(properties.c.id_inmueble == property_id)
    ).mappings().one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Inmueble no encontrado.")
    return success(dict(row))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_property(
    payload: InmuebleCreate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    properties = tables["inmuebles"]
    values = payload.model_dump()
    result = session.execute(insert(properties).values(**values))
    session.commit()
    return success({"id_inmueble": result.inserted_primary_key[0]})


@router.patch("/{property_id}")
def update_property(
    property_id: str,
    payload: InmuebleUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    properties = tables["inmuebles"]
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Debes enviar al menos un campo.")
    if AGGREGATE_FIELDS.intersection(changes):
        raise HTTPException(
            status_code=422,
            detail="Los totales de hogares y personas se actualizan desde sus hogares o una visita.",
        )
    result = session.execute(
        properties.update()
        .where(properties.c.id_inmueble == property_id)
        .values(**changes)
    )
    if result.rowcount == 0:
        exists = session.execute(
            select(properties.c.id_inmueble).where(properties.c.id_inmueble == property_id)
        ).scalar_one_or_none()
        if exists is None:
            raise HTTPException(status_code=404, detail="Inmueble no encontrado.")
    session.commit()
    return success({"id_inmueble": property_id, "actualizado": True})
