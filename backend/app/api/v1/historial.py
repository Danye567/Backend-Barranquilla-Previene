from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_tables
from app.database.connection import get_db
from app.schemas.common import success


router = APIRouter(prefix="/historial", tags=["historial"])


@router.get("")
def list_history(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    id_visita: int | None = Query(default=None, gt=0),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    user: dict = Depends(get_current_user),
) -> dict:
    history = tables["historial_cambios"]
    visits = tables["visitas"]
    conditions = []
    if user["rol"] == "campo":
        conditions.append(visits.c.id_usuario == user["id_usuario"])
    elif user["rol"] != "oficina":
        raise HTTPException(status_code=403, detail="No tienes permisos para consultar el historial.")
    if id_visita is not None:
        conditions.append(history.c.id_visita == id_visita)
    statement = (
        select(history)
        .select_from(history.join(visits, history.c.id_visita == visits.c.id_visita))
        .where(*conditions)
        .order_by(history.c.cambiado_en.desc(), history.c.id_cambio.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    count_stmt = (
        select(func.count())
        .select_from(history.join(visits, history.c.id_visita == visits.c.id_visita))
        .where(*conditions)
    )
    total = int(session.scalar(count_stmt) or 0)
    return success(
        [dict(row) for row in session.execute(statement).mappings().all()],
        meta={"page": page, "page_size": page_size, "total": total},
    )


@router.get("/{visit_id}")
def get_visit_history(
    visit_id: int,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    user: dict = Depends(get_current_user),
) -> dict:
    history = tables["historial_cambios"]
    visits = tables["visitas"]
    visit = session.execute(
        select(visits).where(visits.c.id_visita == visit_id)
    ).mappings().one_or_none()
    if visit is None:
        raise HTTPException(status_code=404, detail="Visita no encontrada.")
    if user["rol"] == "campo" and visit["id_usuario"] != user["id_usuario"]:
        raise HTTPException(status_code=403, detail="Esta visita no está asignada a tu usuario.")
    if user["rol"] not in {"oficina", "campo"}:
        raise HTTPException(status_code=403, detail="No tienes permisos para consultar el historial.")
    rows = session.execute(
        select(history)
        .where(history.c.id_visita == visit_id)
        .order_by(history.c.cambiado_en, history.c.id_cambio)
    ).mappings().all()
    return success([dict(row) for row in rows])
