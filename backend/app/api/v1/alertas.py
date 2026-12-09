from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import InputModel, success


router = APIRouter(prefix="/alertas", tags=["alertas"])
office_user = require_roles("oficina")


class AlertStatusUpdate(InputModel):
    estado_alerta: str


@router.get("")
def list_alerts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    estado_alerta: str | None = None,
    tipo_alerta: str | None = None,
    id_inmueble: str | None = None,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    alerts = tables["alertas_calidad"]
    properties = tables["inmuebles"]
    risks = tables["resultados_riesgo"]
    filters = {}
    for name, value in (
        ("estado_alerta", estado_alerta),
        ("tipo_alerta", tipo_alerta),
        ("id_inmueble", id_inmueble),
    ):
        if value is not None:
            filters[name] = value
    conditions = [alerts.c[name] == value for name, value in filters.items()]
    statement = (
        select(
            alerts,
            risks.c.puntaje.label("puntaje"),
            risks.c.nivel.label("nivel"),
        )
        .select_from(
            alerts.join(properties, alerts.c.id_inmueble == properties.c.id_inmueble)
            .outerjoin(risks, alerts.c.id_inmueble == risks.c.id_inmueble)
        )
        .where(*conditions)
        .order_by(alerts.c.creada_en.desc(), alerts.c.id_alerta.desc())
        .limit(page_size)
        .offset((page - 1) * page_size)
    )
    count = session.scalar(
        select(func.count()).select_from(alerts).where(*conditions)
    )
    return success(
        [dict(row) for row in session.execute(statement).mappings().all()],
        meta={"page": page, "page_size": page_size, "total": int(count or 0)},
    )


@router.patch("/{alert_id}")
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    if payload.estado_alerta not in {"pendiente", "resuelta"}:
        raise HTTPException(status_code=422, detail="El estado de alerta no es válido.")
    alerts = tables["alertas_calidad"]
    row = session.execute(
        select(alerts.c.id_alerta).where(alerts.c.id_alerta == alert_id)
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Alerta no encontrada.")
    session.execute(
        alerts.update()
        .where(alerts.c.id_alerta == alert_id)
        .values(
            estado_alerta=payload.estado_alerta,
            resuelta_en=datetime.now() if payload.estado_alerta == "resuelta" else None,
        )
    )
    session.commit()
    return success({"id_alerta": alert_id, "estado_alerta": payload.estado_alerta})
