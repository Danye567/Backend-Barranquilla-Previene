from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def refresh_property_totals(
    session: Session,
    tables: dict[str, Any],
    property_id: str,
) -> None:
    households = tables["hogares"]
    summary = session.execute(
        select(
            func.count().label("num_hogares"),
            func.coalesce(func.sum(households.c.num_personas), 0).label("num_personas"),
            func.coalesce(func.sum(households.c.menores_5), 0).label("menores_5"),
            func.coalesce(func.sum(households.c.adultos_mayores), 0).label("adultos_mayores"),
            func.coalesce(
                func.sum(households.c.personas_discapacidad), 0
            ).label("personas_discapacidad"),
        )
        .where(households.c.id_inmueble == property_id)
    ).mappings().one()
    session.execute(
        tables["inmuebles"]
        .update()
        .where(tables["inmuebles"].c.id_inmueble == property_id)
        .values(**dict(summary))
    )
