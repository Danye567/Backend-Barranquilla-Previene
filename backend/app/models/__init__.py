from collections.abc import Mapping

from sqlalchemy import Engine, MetaData, Table, inspect


TABLE_NAMES = (
    "zonas",
    "inmuebles",
    "hogares",
    "eventos",
    "tmp_inmuebles",
    "tmp_hogares",
    "tmp_eventos",
    "usuarios",
    "resultados_riesgo",
    "plan_zonas",
    "alertas_calidad",
    "visitas",
    "historial_cambios",
)

REQUIRED_COLUMNS: Mapping[str, set[str]] = {
    "zonas": {"id_zona", "nombre_zona", "tipo_amenaza", "localidad"},
    "inmuebles": {
        "id_inmueble",
        "direccion_aprox",
        "barrio",
        "localidad",
        "latitud",
        "longitud",
        "id_zona",
        "num_personas",
    },
    "hogares": {"id_hogar", "id_inmueble", "num_personas", "acepta_notificaciones"},
    "eventos": {"id_evento", "fecha", "id_zona", "latitud", "longitud"},
    "tmp_inmuebles": {"id_inmueble"},
    "tmp_hogares": {"id_hogar"},
    "tmp_eventos": {"id_evento"},
    "usuarios": {"id_usuario", "usuario", "contrasena_hash", "rol", "activo"},
    "resultados_riesgo": {"id_inmueble", "puntaje", "nivel", "explicacion"},
    "plan_zonas": {"id_zona", "orden", "medida", "justificacion"},
    "alertas_calidad": {"id_alerta", "id_inmueble", "tipo_alerta", "estado_alerta"},
    "visitas": {"id_visita", "id_inmueble", "id_usuario", "estado_visita"},
    "historial_cambios": {"id_cambio", "id_visita", "campo", "valor_anterior", "valor_nuevo"},
}


def reflect_existing_schema(engine: Engine) -> dict[str, Table]:
    inspector = inspect(engine)
    existing = set(inspector.get_table_names())
    missing = set(TABLE_NAMES) - existing
    if missing:
        raise RuntimeError(
            "Faltan tablas de la base existente: " + ", ".join(sorted(missing))
        )

    metadata = MetaData()
    metadata.reflect(bind=engine, only=list(TABLE_NAMES), resolve_fks=True)
    tables = {name: metadata.tables[name] for name in TABLE_NAMES}

    mismatches = []
    for name, required in REQUIRED_COLUMNS.items():
        missing_columns = required - set(tables[name].columns.keys())
        if missing_columns:
            mismatches.append(f"{name}: {', '.join(sorted(missing_columns))}")
    if mismatches:
        raise RuntimeError(
            "El esquema MariaDB no coincide con los campos requeridos por la API: "
            + "; ".join(mismatches)
        )
    return tables


__all__ = ["TABLE_NAMES", "reflect_existing_schema"]