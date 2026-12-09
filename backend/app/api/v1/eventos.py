from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.repositories.base import TableRepository
from app.schemas.common import success
from app.schemas.eventos import EventoCreate, EventoUpdate


router = APIRouter(prefix="/eventos", tags=["eventos"])
office_user = require_roles("oficina")


@router.get("")
def list_events(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    id_zona: str | None = Query(default=None, max_length=10),
    tipo_evento: str | None = Query(default=None, max_length=60),
    desde: date | None = None,
    hasta: date | None = None,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    if desde and hasta and desde > hasta:
        raise HTTPException(status_code=422, detail="'desde' no puede ser posterior a 'hasta'.")
    events = tables["eventos"]
    filters = {}
    if id_zona:
        filters["id_zona"] = id_zona
    if tipo_evento:
        filters["tipo_evento"] = tipo_evento
    conditions = [events.c[name] == value for name, value in filters.items()]
    if desde:
        conditions.append(events.c.fecha >= desde)
    if hasta:
        conditions.append(events.c.fecha <= hasta)
    rows = session.execute(
        select(events)
        .where(*conditions)
        .order_by(events.c.fecha.desc(), events.c.id_evento.asc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    ).mappings().all()
    count_conditions = [events.c[name] == value for name, value in filters.items()]
    if desde:
        count_conditions.append(events.c.fecha >= desde)
    if hasta:
        count_conditions.append(events.c.fecha <= hasta)
    total = session.scalar(
        select(func.count()).select_from(events).where(*count_conditions)
    )
    return success(
        [dict(row) for row in rows],
        meta={
            "page": page,
            "page_size": page_size,
            "total": int(total or 0),
        },
    )


@router.get("/{event_id}")
def get_event(
    event_id: str,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    row = TableRepository(tables["eventos"]).get(session, "id_evento", event_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Evento no encontrado.")
    return success(dict(row))


@router.post("", status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventoCreate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    result = session.execute(insert(tables["eventos"]).values(**payload.model_dump()))
    session.commit()
    return success({"id_evento": result.inserted_primary_key[0]})


@router.patch("/{event_id}")
def update_event(
    event_id: str,
    payload: EventoUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    events = tables["eventos"]
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Debes enviar al menos un campo.")
    result = session.execute(
        events.update().where(events.c.id_evento == event_id).values(**changes)
    )
    if result.rowcount == 0 and TableRepository(events).get(session, "id_evento", event_id) is None:
        raise HTTPException(status_code=404, detail="Evento no encontrado.")
    session.commit()
    return success({"id_evento": event_id, "actualizado": True})
