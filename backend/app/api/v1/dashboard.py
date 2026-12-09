from sqlalchemy import func, select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import success
from app.services.risk import MODEL_APPROVED


router = APIRouter(tags=["dashboard"])
office_user = require_roles("oficina")


@router.get("/dashboard")
def get_dashboard(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    properties = tables["inmuebles"]
    households = tables["hogares"]
    events = tables["eventos"]
    alerts = tables["alertas_calidad"]
    visits = tables["visitas"]
    risks = tables["resultados_riesgo"]
    zones = tables["zonas"]

    totals = session.execute(
        select(
            func.count().label("total_inmuebles"),
            func.coalesce(func.sum(properties.c.num_personas), 0).label("total_personas"),
            func.coalesce(func.sum(properties.c.menores_5), 0).label("menores_5"),
            func.coalesce(func.sum(properties.c.adultos_mayores), 0).label("adultos_mayores"),
            func.coalesce(
                func.sum(properties.c.personas_discapacidad), 0
            ).label("personas_discapacidad"),
        ).select_from(properties)
    ).mappings().one()
    counts = {
        "total_hogares": session.scalar(select(func.count()).select_from(households)),
        "total_zonas": session.scalar(select(func.count()).select_from(zones)),
        "total_eventos": session.scalar(select(func.count()).select_from(events)),
        "total_alertas_pendientes": session.scalar(
            select(func.count()).select_from(alerts).where(
                alerts.c.estado_alerta == "pendiente"
            )
        ),
        "total_visitas_abiertas": session.scalar(
            select(func.count()).select_from(visits).where(
                visits.c.estado_visita != "completada"
            )
        ),
        "total_resultados_riesgo": session.scalar(select(func.count()).select_from(risks)),
    }
    return success(
        {
            **dict(totals),
            **{name: int(value or 0) for name, value in counts.items()},
            "riesgo_calculado": MODEL_APPROVED and bool(counts["total_resultados_riesgo"]),
        }
    )


@router.get("/indicadores")
def get_indicators(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    risks = tables["resultados_riesgo"]
    properties = tables["inmuebles"]
    statement = (
        select(
            risks.c.nivel,
            func.count().label("total_inmuebles"),
            func.coalesce(func.sum(properties.c.num_personas), 0).label("total_personas"),
            func.coalesce(func.sum(properties.c.menores_5), 0).label("menores_5"),
            func.coalesce(func.sum(properties.c.adultos_mayores), 0).label("adultos_mayores"),
            func.coalesce(
                func.sum(properties.c.personas_discapacidad), 0
            ).label("personas_discapacidad"),
        )
        .select_from(
            risks.join(properties, risks.c.id_inmueble == properties.c.id_inmueble)
        )
        .group_by(risks.c.nivel)
        .order_by(risks.c.nivel)
    )
    rows = session.execute(statement).mappings().all()
    critical = next((row for row in rows if row["nivel"] == "critico"), None)
    return success(
        {
            "por_nivel": [dict(row) for row in rows],
            "criticos": (
                {
                    "total_inmuebles": critical["total_inmuebles"],
                    "total_personas": critical["total_personas"],
                    "menores_5": critical["menores_5"],
                    "adultos_mayores": critical["adultos_mayores"],
                    "personas_discapacidad": critical["personas_discapacidad"],
                }
                if critical
                else None
            ),
            "riesgo_calculado": MODEL_APPROVED and bool(rows),
            "nota": None if rows else "No hay resultados guardados; no se presentan ceros como evaluaciones.",
        }
    )
