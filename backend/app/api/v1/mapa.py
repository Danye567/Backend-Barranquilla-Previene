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
    critical_by_zone: dict[str, int] = {}
    if risk_results_exist:
        critical_rows = session.execute(
            select(risks.c.id_inmueble, properties.c.id_zona)
            .select_from(risks.join(
                properties, risks.c.id_inmueble == properties.c.id_inmueble
            ))
            .where(risks.c.nivel == "critico")
        ).all()
        for _, zone_id in critical_rows:
            critical_by_zone[zone_id] = critical_by_zone.get(zone_id, 0) + 1

    result = []
    for feature in features:
        source_properties = feature.get("properties") or {}
        zone_id = source_properties.get("id_zona")
        if source_properties.get("elemento") != "zona" or zone_id not in zone_by_id:
            continue
        zone = zone_by_id[zone_id]
        aggregate = totals_by_zone.get(
            zone_id, {"total_inmuebles": 0, "total_personas": 0}
        )
        result.append(
            {
                "type": "Feature",
                "geometry": feature.get("geometry"),
                "properties": {
                    "id_zona": zone_id,
                    "nombre_zona": zone["nombre_zona"],
                    "tipo_amenaza": zone["tipo_amenaza"],
                    "localidad": zone["localidad"],
                    "nivel_amenaza": source_properties.get("nivel_amenaza"),
                    "total_inmuebles": aggregate["total_inmuebles"],
                    "total_personas": aggregate["total_personas"],
                    "total_criticos": critical_by_zone.get(zone_id, 0),
                },
            }
        )
    return {
        "type": "FeatureCollection",
        "features": result,
        "meta": {"riesgo_calculado": risk_results_exist},
    }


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
