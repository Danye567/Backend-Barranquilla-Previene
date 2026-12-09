from collections.abc import Mapping
from datetime import datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.visitas import VisitaUpdate
from app.services.audit import record_change
from app.services.hogares import refresh_property_totals
from app.services.risk import calculate_and_persist_risks


PROPERTY_FIELDS = (
    "material_predominante",
    "estado_estructural",
    "tiene_alcantarillado",
)
HOUSEHOLD_FIELDS = (
    "num_personas",
    "menores_5",
    "adultos_mayores",
    "personas_discapacidad",
    "acepta_notificaciones",
)


def update_assigned_visit(
    session: Session,
    tables: dict[str, Any],
    visit: Mapping[str, Any],
    payload: VisitaUpdate,
) -> dict[str, Any]:
    visits = tables["visitas"]
    properties = tables["inmuebles"]
    households = tables["hogares"]
    history = tables["historial_cambios"]
    visit_id = visit["id_visita"]

    if visit["estado_visita"] == "completada":
        raise HTTPException(status_code=409, detail="La visita ya está completada.")

    property_row = session.execute(
        select(properties)
        .where(properties.c.id_inmueble == visit["id_inmueble"])
        .with_for_update()
    ).mappings().one()

    property_changes = payload.model_dump(
        include=set(PROPERTY_FIELDS),
        exclude_unset=True,
    )
    for field, new_value in property_changes.items():
        record_change(
            session,
            history,
            visit_id=visit_id,
            field=field,
            old_value=property_row[field],
            new_value=new_value,
        )
    if property_changes:
        session.execute(
            properties.update()
            .where(properties.c.id_inmueble == visit["id_inmueble"])
            .values(**property_changes)
        )

    updated_household_ids: set[str] = set()
    for household_change in payload.hogares:
        if household_change.id_hogar in updated_household_ids:
            raise HTTPException(
                status_code=422,
                detail=f"El hogar {household_change.id_hogar} aparece más de una vez.",
            )
        updated_household_ids.add(household_change.id_hogar)
        row = session.execute(
            select(households)
            .where(
                households.c.id_hogar == household_change.id_hogar,
                households.c.id_inmueble == visit["id_inmueble"],
            )
            .with_for_update()
        ).mappings().one_or_none()
        if row is None:
            raise HTTPException(
                status_code=422,
                detail=f"El hogar {household_change.id_hogar} no pertenece a esta visita.",
            )
        values = household_change.model_dump(exclude={"id_hogar"}, exclude_unset=True)
        resulting_people = values.get("num_personas", row["num_personas"])
        for field in ("menores_5", "adultos_mayores", "personas_discapacidad"):
            if values.get(field, row[field]) > resulting_people:
                raise HTTPException(
                    status_code=422,
                    detail=f"{field} no puede superar num_personas en el hogar {household_change.id_hogar}.",
                )
        for field, new_value in values.items():
            record_change(
                session,
                history,
                visit_id=visit_id,
                household_id=household_change.id_hogar,
                field=field,
                old_value=row[field],
                new_value=new_value,
            )
        if values:
            session.execute(
                households.update()
                .where(households.c.id_hogar == household_change.id_hogar)
                .values(**values)
            )

    if payload.estado_visita == "completada":
        now = datetime.now()
        new_date = now.date()
        record_change(
            session,
            history,
            visit_id=visit_id,
            field="fecha_ultima_visita",
            old_value=property_row["fecha_ultima_visita"],
            new_value=new_date,
        )
        session.execute(
            properties.update()
            .where(properties.c.id_inmueble == visit["id_inmueble"])
            .values(fecha_ultima_visita=new_date)
        )
        record_change(
            session,
            history,
            visit_id=visit_id,
            field="estado_visita",
            old_value=visit["estado_visita"],
            new_value="completada",
        )
        session.execute(
            visits.update()
            .where(visits.c.id_visita == visit_id)
            .values(estado_visita="completada", fecha_cierre=now)
        )
    else:
        record_change(
            session,
            history,
            visit_id=visit_id,
            field="estado_visita",
            old_value=visit["estado_visita"],
            new_value="en_proceso",
        )
        session.execute(
            visits.update()
            .where(visits.c.id_visita == visit_id)
            .values(estado_visita="en_proceso")
        )

    if updated_household_ids:
        refresh_property_totals(session, tables, visit["id_inmueble"])
    try:
        risk_summary = calculate_and_persist_risks(session, tables)
    except ValueError as exc:
        session.rollback()
        raise HTTPException(
            status_code=422,
            detail=f"No fue posible recalcular el riesgo con los datos actuales: {exc}",
        ) from exc
    return {
        "id_visita": visit_id,
        "estado_visita": payload.estado_visita,
        "riesgo_recalculado": True,
        "inmuebles_recalculados": risk_summary["total_inmuebles"],
        "detalle": "Los datos se guardaron y se recalcularon los riesgos.",
    }
