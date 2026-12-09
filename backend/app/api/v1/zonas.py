from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import insert
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.repositories.base import TableRepository
from app.schemas.common import success
from app.schemas.zonas import ZonaCreate, ZonaUpdate


router = APIRouter(prefix="/zonas", tags=["zonas"])
office_user = require_roles("oficina")


@router.get("")
def list_zones(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    localidad: str | None = Query(default=None, max_length=50),
    tipo_amenaza: str | None = Query(default=None),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    filters = {}
    if localidad:
        filters["localidad"] = localidad
    if tipo_amenaza:
        filters["tipo_amenaza"] = tipo_amenaza
    repo = TableRepository(tables["zonas"])
    rows = repo.list(
        session,
        filters=filters,
        limit=page_size,
        offset=(page - 1) * page_size,
        order_by="id_zona",
    )
    return success(
        [dict(row) for row in rows],
        meta={"page": page, "page_size": page_size, "total": repo.count(session, filters)},
    )


@router.get("/{zone_id}")
def get_zone(
    zone_id: str,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    row = TableRepository(tables["zonas"]).get(session, "id_zona", zone_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Zona no encontrada.")
    return success(dict(row))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_zone(
    payload: ZonaCreate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    result = session.execute(insert(tables["zonas"]).values(**payload.model_dump()))
    session.commit()
    return success({"id_zona": result.inserted_primary_key[0]})


@router.patch("/{zone_id}")
def update_zone(
    zone_id: str,
    payload: ZonaUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    zones = tables["zonas"]
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Debes enviar al menos un campo.")
    result = session.execute(
        zones.update().where(zones.c.id_zona == zone_id).values(**changes)
    )
    if result.rowcount == 0 and TableRepository(zones).get(session, "id_zona", zone_id) is None:
        raise HTTPException(status_code=404, detail="Zona no encontrada.")
    session.commit()
    return success({"id_zona": zone_id, "actualizada": True})
