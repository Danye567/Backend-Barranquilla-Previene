from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.repositories.base import TableRepository
from app.schemas.common import success
from app.schemas.hogares import HogarCreate, HogarUpdate
from app.services.hogares import refresh_property_totals


router = APIRouter(prefix="/hogares", tags=["hogares"])
office_user = require_roles("oficina")


@router.get("/consentimiento-por-zona")
def count_notification_consent_by_zone(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    households = tables["hogares"]
    properties = tables["inmuebles"]
    rows = session.execute(
        select(
            properties.c.id_zona,
            func.count(households.c.id_hogar).label("hogares_consentidos"),
        )
        .select_from(households.join(properties, households.c.id_inmueble == properties.c.id_inmueble))
        .where(households.c.acepta_notificaciones.is_(True))
        .group_by(properties.c.id_zona)
    ).mappings().all()
    return success([dict(row) for row in rows])


@router.get("")
def list_households(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    id_inmueble: str | None = Query(default=None, max_length=12),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    repo = TableRepository(tables["hogares"])
    filters = {"id_inmueble": id_inmueble} if id_inmueble else None
    rows = repo.list(
        session,
        filters=filters,
        limit=page_size,
        offset=(page - 1) * page_size,
        order_by="id_hogar",
    )
    return success(
        [dict(row) for row in rows],
        meta={"page": page, "page_size": page_size, "total": repo.count(session, filters)},
    )


@router.get("/{household_id}")
def get_household(
    household_id: str,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    row = TableRepository(tables["hogares"]).get(session, "id_hogar", household_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Hogar no encontrado.")
    return success(dict(row))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_household(
    payload: HogarCreate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    households = tables["hogares"]
    properties = tables["inmuebles"]
    exists = session.execute(
        select(properties.c.id_inmueble)
        .where(
            properties.c.id_inmueble == payload.id_inmueble
        )
        .with_for_update()
    ).scalar_one_or_none()
    if exists is None:
        raise HTTPException(status_code=422, detail="El inmueble indicado no existe.")
    session.execute(insert(households).values(**payload.model_dump()))
    refresh_property_totals(session, tables, payload.id_inmueble)
    session.commit()
    return success({"id_hogar": payload.id_hogar})


@router.patch("/{household_id}")
def update_household(
    household_id: str,
    payload: HogarUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    households = tables["hogares"]
    current = session.execute(
        select(households).where(households.c.id_hogar == household_id)
    ).mappings().one_or_none()
    if current is None:
        raise HTTPException(status_code=404, detail="Hogar no encontrado.")
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Debes enviar al menos un campo.")
    property_ids = {current["id_inmueble"], changes.get("id_inmueble", current["id_inmueble"])}
    session.execute(
        select(tables["inmuebles"].c.id_inmueble)
        .where(tables["inmuebles"].c.id_inmueble.in_(sorted(property_ids)))
        .order_by(tables["inmuebles"].c.id_inmueble)
        .with_for_update()
    ).all()
    session.execute(
        households.update().where(households.c.id_hogar == household_id).values(**changes)
    )
    refresh_property_totals(
        session,
        tables,
        changes.get("id_inmueble", current["id_inmueble"]),
    )
    if changes.get("id_inmueble") and changes["id_inmueble"] != current["id_inmueble"]:
        refresh_property_totals(session, tables, current["id_inmueble"])
    session.commit()
    return success({"id_hogar": household_id, "actualizado": True})
