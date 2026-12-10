import json
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import REPOSITORY_ROOT
from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import success
from app.services.risk import MODEL_APPROVED



router = APIRouter(tags=["mapa"])
office_user = require_roles("oficina")
GEOJSON_FILE = REPOSITORY_ROOT / "database" / "datos" / "zonas_amenaza.geojson"


@lru_cache(maxsize=1)
def _read_geodata() -> dict[str, Any]:
    try:
        with GEOJSON_FILE.open(encoding="utf-8-sig") as source:
            data = json.load(source)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("No fue posible leer database/datos/zonas_amenaza.geojson.") from exc
    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise RuntimeError("El archivo geográfico no contiene una FeatureCollection válida.")
    return data


@router.get("/publico/zonas")
def public_zones(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
) -> dict[str, Any]:
    try:
        features = _read_geodata()["features"]
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    zones = tables["zonas"]
    properties = tables["inmuebles"]
    risks = tables["resultados_riesgo"]
    risk_results_exist = MODEL_APPROVED and bool(
        session.scalar(select(func.count()).select_from(risks))
    )

    zone_rows = session.execute(select(zones)).mappings().all()
    zone_by_id = {row["id_zona"]: row for row in zone_rows}
    totals = session.execute(
        select(
            properties.c.id_zona,
            func.count().label("total_inmuebles"),
            func.coalesce(func.sum(properties.c.num_personas), 0).label("total_personas"),
        )
        .group_by(properties.c.id_zona)
    ).mappings().all()
    totals_by_zone = {row["id_zona"]: dict(row) for row in totals}
    level_by_zone = _levels_by_group(session, properties, risks, properties.c.id_zona) if risk_results_exist else {}
    plans = tables["plan_zonas"]
    plan_by_zone = {
        row["id_zona"]: row
        for row in session.execute(select(plans.c.id_zona, plans.c.orden, plans.c.medida)).mappings()
    }

    result = []
    for feature in features:
        source_properties = feature.get("properties") or {}
        zone_id = source_properties.get("id_zona")
        if source_properties.get("elemento") == "cauce":
            # Los cauces son geografía pública: se dibujan en el mapa sin datos de inmuebles.
            result.append(
                {
                    "type": "Feature",
                    "geometry": feature.get("geometry"),
                    "properties": {"id_zona": zone_id, "elemento": "cauce"},
                }
            )
            continue
        if source_properties.get("elemento") != "zona" or zone_id not in zone_by_id:
            continue
        zone = zone_by_id[zone_id]
        aggregate = totals_by_zone.get(
            zone_id, {"total_inmuebles": 0, "total_personas": 0}
        )
        levels = level_by_zone.get(zone_id, {})
        plan = plan_by_zone.get(zone_id)
        result.append(
            {
                "type": "Feature",
                "geometry": feature.get("geometry"),
                "properties": {
                    "id_zona": zone_id,
                    "nombre_zona": zone["nombre_zona"],
                    "tipo_amenaza": zone["tipo_amenaza"],
                    "localidad": zone["localidad"],
                    "barrios": source_properties.get("barrios"),
                    "nivel_amenaza": source_properties.get("nivel_amenaza"),
                    "elemento": "zona",
                    "total_inmuebles": int(aggregate["total_inmuebles"]),
                    "total_personas": int(aggregate["total_personas"]),
                    "total_criticos": levels.get("critico", 0),
                    "total_altos": levels.get("alto", 0),
                    "orden": plan["orden"] if plan else None,
                    "medida": plan["medida"] if plan else None,
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "features": result,
        "meta": {"riesgo_calculado": risk_results_exist},
    }


# Un barrio con menos de este número de inmuebles en riesgo alto o crítico no muestra la cifra
# exacta en la vista pública: con números tan pequeños se podría adivinar de qué casa se trata.
MINIMO_PUBLICO = 5


def _levels_by_group(session: Session, properties, risks, group_column) -> dict[str, dict[str, int]]:
    """Cuántos inmuebles hay en cada nivel de riesgo, por zona o por barrio."""
    rows = session.execute(
        select(group_column.label("grupo"), risks.c.nivel, func.count().label("total"))
        .select_from(risks.join(properties, risks.c.id_inmueble == properties.c.id_inmueble))
        .group_by(group_column, risks.c.nivel)
    ).mappings()
    result: dict[str, dict[str, int]] = {}
    for row in rows:
        result.setdefault(row["grupo"], {})[row["nivel"]] = int(row["total"])
    return result


@router.get("/publico/barrios")
def public_neighborhoods(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
) -> dict:
    """Totales por barrio para la vista pública (R8): nunca datos de un inmueble o de un hogar."""
    properties = tables["inmuebles"]
    risks = tables["resultados_riesgo"]
    risk_results_exist = MODEL_APPROVED and bool(
        session.scalar(select(func.count()).select_from(risks))
    )
    rows = session.execute(
        select(
            properties.c.barrio,
            properties.c.localidad,
            func.count().label("total_inmuebles"),
            func.group_concat(properties.c.id_zona.distinct()).label("zonas"),
        )
        .group_by(properties.c.barrio, properties.c.localidad)
        .order_by(properties.c.barrio)
    ).mappings().all()
    levels = _levels_by_group(session, properties, risks, properties.c.barrio) if risk_results_exist else {}
    result = []
    for row in rows:
        level = levels.get(row["barrio"], {})
        high = level.get("critico", 0) + level.get("alto", 0)
        total = int(row["total_inmuebles"])
        hidden = 0 < high < MINIMO_PUBLICO
        result.append(
            {
                "barrio": row["barrio"],
                "localidad": row["localidad"],
                "zonas": sorted((row["zonas"] or "").split(",")) if row["zonas"] else [],
                "total_inmuebles": total,
                # None cuando la cifra es menor que MINIMO_PUBLICO: la pantalla muestra "menos de 5".
                "total_alto_o_critico": None if hidden else high,
                "pct_alto_o_critico": None if hidden or not total else round(100 * high / total, 1),
            }
        )
    return success(
        result,
        meta={"riesgo_calculado": risk_results_exist, "minimo_publico": MINIMO_PUBLICO},
    )


@router.get("/mapa")
def office_map(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict[str, Any]:
    try:
        geodata = _read_geodata()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    properties = tables["inmuebles"]
    risks = tables["resultados_riesgo"]
    events = tables["eventos"]
    statement = (
        select(
            properties,
            risks.c.puntaje.label("puntaje"),
            risks.c.nivel.label("nivel"),
            risks.c.incompleto.label("incompleto"),
        )
        .select_from(properties.outerjoin(
            risks, properties.c.id_inmueble == risks.c.id_inmueble
        ))
    )
    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [float(row["longitud"]), float(row["latitud"])],
            },
            "properties": {**dict(row), "elemento": "inmueble"},
        }
        for row in session.execute(statement).mappings()
    ]
    for row in session.execute(select(events)).mappings():
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(row["longitud"]), float(row["latitud"])],
                },
                "properties": {**dict(row), "elemento": "evento"},
            }
        )
    features.extend(geodata["features"])
    return {
        "type": "FeatureCollection",
        "features": features,
        "meta": {
            "riesgo_calculado": MODEL_APPROVED
            and bool(session.scalar(select(func.count()).select_from(risks)))
        },
    }


@router.get("/publico/estadisticas")
def public_statistics(
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
) -> dict:
    properties = tables["inmuebles"]
    zones = tables["zonas"]
    rows = session.execute(
        select(
            zones.c.id_zona,
            zones.c.nombre_zona,
            zones.c.tipo_amenaza,
            zones.c.localidad,
            func.count(properties.c.id_inmueble).label("total_inmuebles"),
            func.coalesce(func.sum(properties.c.num_personas), 0).label("total_personas"),
        )
        .select_from(zones.outerjoin(
            properties, zones.c.id_zona == properties.c.id_zona
        ))
        .group_by(
            zones.c.id_zona,
            zones.c.nombre_zona,
            zones.c.tipo_amenaza,
            zones.c.localidad,
        )
        .order_by(zones.c.id_zona)
    ).mappings().all()
    return success(
        [dict(row) for row in rows],
        meta={"riesgo_calculado": False},
    )
