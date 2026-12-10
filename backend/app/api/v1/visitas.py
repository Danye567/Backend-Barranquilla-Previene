from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.repositories.base import TableRepository
from app.schemas.common import success
from app.schemas.visitas import VisitaCreate, VisitaUpdate
from app.services.visitas import update_assigned_visit


router = APIRouter(tags=["visitas"])
office_user = require_roles("oficina")
field_user = require_roles("campo")


@router.get("/visitas")
def list_visits(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    estado_visita: str | None = None,
    id_usuario: int | None = Query(default=None, gt=0),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    visits = tables["visitas"]
    filters = {}
    if estado_visita:
        if estado_visita not in {"asignada", "en_proceso", "completada"}:
            raise HTTPException(status_code=422, detail="El estado de visita no es válido.")
        filters["estado_visita"] = estado_visita
    if id_usuario:
        filters["id_usuario"] = id_usuario
    repo = TableRepository(visits)
    rows = repo.list(
        session,
        filters=filters,
        limit=page_size,
        offset=(page - 1) * page_size,
        order_by="creada_en",
        descending=True,
    )
    return success(
        [dict(row) for row in rows],
        meta={"page": page, "page_size": page_size, "total": repo.count(session, filters)},
    )


@router.post("/visitas", status_code=status.HTTP_201_CREATED)
def create_visit(
    payload: VisitaCreate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    properties = tables["inmuebles"]
    users = tables["usuarios"]
    visit_table = tables["visitas"]
    property_exists = session.scalar(
        select(properties.c.id_inmueble).where(
            properties.c.id_inmueble == payload.id_inmueble
        )
    )
    if property_exists is None:
        raise HTTPException(status_code=422, detail="El inmueble indicado no existe.")
    field_worker = session.execute(
        select(users.c.id_usuario).where(
            users.c.id_usuario == payload.id_usuario,
            users.c.rol == "campo",
            users.c.activo.is_(True),
        )
    ).scalar_one_or_none()
    if field_worker is None:
        raise HTTPException(status_code=422, detail="La visita debe asignarse a un usuario de campo activo.")
    if payload.id_alerta is not None:
        alerts = tables["alertas_calidad"]
        alert = session.execute(
            select(alerts.c.id_alerta).where(
                alerts.c.id_alerta == payload.id_alerta,
                alerts.c.id_inmueble == payload.id_inmueble,
            )
        ).scalar_one_or_none()
        if alert is None:
            raise HTTPException(status_code=422, detail="La alerta no corresponde al inmueble indicado.")
    result = session.execute(insert(visit_table).values(**payload.model_dump()))
    session.commit()
    return success({"id_visita": result.inserted_primary_key[0]})


@router.get("/mis-visitas")
def list_my_visits(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    user: dict = Depends(field_user),
) -> dict:
    visits = tables["visitas"]
    repo = TableRepository(visits)
    filters = {"id_usuario": user["id_usuario"]}
    rows = repo.list(
        session,
        filters=filters,
        limit=page_size,
        offset=(page - 1) * page_size,
        order_by="creada_en",
        descending=True,
    )
    return success(
        [dict(row) for row in rows],
        meta={"page": page, "page_size": page_size, "total": repo.count(session, filters)},
    )


@router.get("/mis-visitas/{visit_id}")
def get_my_visit_details(
    visit_id: int,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    user: dict = Depends(field_user),
) -> dict:
    visit = session.execute(
        select(tables["visitas"]).where(
            tables["visitas"].c.id_visita == visit_id,
            tables["visitas"].c.id_usuario == user["id_usuario"],
        )
    ).mappings().one_or_none()
    if visit is None:
        raise HTTPException(status_code=404, detail="Visita no encontrada o no asignada a este funcionario.")

    property_row = session.execute(
        select(tables["inmuebles"]).where(
            tables["inmuebles"].c.id_inmueble == visit["id_inmueble"]
        )
    ).mappings().one()
    household_rows = session.execute(
        select(
            tables["hogares"].c.id_hogar,
            tables["hogares"].c.num_personas,
            tables["hogares"].c.menores_5,
            tables["hogares"].c.adultos_mayores,
            tables["hogares"].c.personas_discapacidad,
            tables["hogares"].c.acepta_notificaciones,
        ).where(tables["hogares"].c.id_inmueble == visit["id_inmueble"])
    ).mappings().all()
    return success(
        {
            "visita": dict(visit),
            "inmueble": {
                field: property_row[field]
                for field in (
                    "id_inmueble",
                    "direccion_aprox",
                    "barrio",
                    "localidad",
                    "material_predominante",
                    "estado_estructural",
                    "tiene_alcantarillado",
                )
            },
            "hogares": [dict(row) for row in household_rows],
        }
    )


@router.put("/visitas/{visit_id}")
def update_visit(
    visit_id: int,
    payload: VisitaUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    user: dict = Depends(field_user),
) -> dict:
    visits = tables["visitas"]
    visit = session.execute(
        select(visits)
        .where(
            visits.c.id_visita == visit_id,
            visits.c.id_usuario == user["id_usuario"],
        )
        .with_for_update()
    ).mappings().one_or_none()
    if visit is None:
        raise HTTPException(status_code=404, detail="Visita no encontrada o no asignada a este funcionario.")
    result = update_assigned_visit(session, tables, visit, payload)
    return success(result)
