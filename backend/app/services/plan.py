"""Plan por zona y simulación.

Las reglas están en app/core/parametros_plan.py. Aquí no hay fórmulas de riesgo: para
simular una medida se cambian los datos del inmueble que esa medida mejoraría y se vuelve
a calcular con calculate_property_risk, la misma función del cálculo oficial.
"""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.parametros_plan import (
    FALLBACK_MEASURE,
    HAZARD_WORKS,
    MAIN_MEASURE_CANDIDATES,
    RELOCATION_EXPOSURE,
    RELOCATION_HAZARD_LEVEL,
    RELOCATION_STATE,
    STATE_IMPROVEMENT,
    SUPPORT_MEASURE,
    TARGET_LEVEL,
    VULNERABLE_FIELDS,
    ZONE_ORDER_CRITERIA,
)
from app.services.risk import RiskResult, calculate_property_risk


# Límite de la columna plan_zonas.justificacion.
JUSTIFICATION_MAX = 500

# Nombre de la obra de cada amenaza, para la justificación.
WORKS_TEXT = {
    "deslizamiento": "muro de contención",
    "inundacion": "alcantarillado",
}


@dataclass(frozen=True)
class CriticalProperty:
    """Un inmueble crítico, la medida que lo saca de crítico (o None) y su riesgo hoy."""

    row: Mapping[str, Any]
    antes: RiskResult
    medida_posible: str | None
    despues: RiskResult | None


@dataclass(frozen=True)
class ZonePlan:
    id_zona: str
    medida: str
    justificacion: str
    criticos_antes: int
    criticos_despues: int
    personas_antes: int
    personas_despues: int
    poblacion_vulnerable: int
    suma_puntajes: Decimal
    orden: int = 0

    def database_values(self) -> dict[str, Any]:
        return {
            "id_zona": self.id_zona,
            "orden": self.orden,
            "medida": self.medida,
            "justificacion": self.justificacion,
            "criticos_antes": self.criticos_antes,
            "criticos_despues": self.criticos_despues,
            "personas_antes": self.personas_antes,
            "personas_despues": self.personas_despues,
        }


def mitigated_property(property_row: Mapping[str, Any]) -> dict[str, Any]:
    """Datos del inmueble después de mitigar: obra según la amenaza y estado un paso mejor."""
    changed = dict(property_row)
    changed.update(HAZARD_WORKS.get(property_row["tipo_amenaza"], {}))
    state = property_row["estado_estructural"]
    # Bueno se queda igual y un estado vacío sigue vacío: no se inventa.
    changed["estado_estructural"] = STATE_IMPROVEMENT.get(state, state)
    return changed


def _can_relocate(property_row: Mapping[str, Any]) -> bool:
    return (
        property_row["nivel_amenaza"] == RELOCATION_HAZARD_LEVEL
        and property_row["estado_estructural"] == RELOCATION_STATE
    )


def evaluate_critical_property(
    property_row: Mapping[str, Any],
    households: Sequence[Mapping[str, Any]],
    antes: RiskResult,
) -> CriticalProperty:
    """Prueba primero mitigar; si no basta y cumple las condiciones, reubicar."""
    after_mitigation = calculate_property_risk(mitigated_property(property_row), households)
    if after_mitigation.nivel != TARGET_LEVEL:
        return CriticalProperty(property_row, antes, "mitigar", after_mitigation)
    if _can_relocate(property_row):
        after_relocation = calculate_property_risk(
            property_row, households, exposicion_simulada=RELOCATION_EXPOSURE
        )
        if after_relocation.nivel != TARGET_LEVEL:
            return CriticalProperty(property_row, antes, "reubicar", after_relocation)
    return CriticalProperty(property_row, antes, None, None)


def _main_measure(critical: Sequence[CriticalProperty]) -> str:
    """La medida que saca más personas de crítico; si empatan, la primera de la lista."""
    if not critical:
        # Sin críticos no hay nada que mitigar ni reubicar: basta comunicar.
        return SUPPORT_MEASURE
    people: Counter[str] = Counter()
    count: Counter[str] = Counter()
    for item in critical:
        if item.medida_posible:
            people[item.medida_posible] += item.antes.personas
            count[item.medida_posible] += 1
    if not count:
        return FALLBACK_MEASURE
    candidates = [measure for measure in MAIN_MEASURE_CANDIDATES if count[measure]]
    return max(
        candidates,
        key=lambda measure: (
            people[measure],
            count[measure],
            -MAIN_MEASURE_CANDIDATES.index(measure),
        ),
    )


def _plural(number: int, singular: str, plural: str) -> str:
    return f"{number} {singular if number == 1 else plural}"


def _justification(
    hazard: str,
    measure: str,
    critical: Sequence[CriticalProperty],
    covered: Sequence[CriticalProperty],
    notifiable_households: int,
) -> str:
    total = len(critical)
    covered_people = sum(item.antes.personas for item in covered)
    covered_text = (
        f"{len(covered)} de {_plural(total, 'inmueble crítico', 'inmuebles críticos')} "
        f"({_plural(covered_people, 'persona', 'personas')})"
    )
    one = len(covered) == 1
    if measure == "mitigar":
        work = WORKS_TEXT.get(hazard)
        how = (
            f"{work} y mejoramiento de la casa"
            if work
            else "mejoramiento de la casa (en esta amenaza el modelo no tiene un dato de obra)"
        )
        text = f"Mitigar: {covered_text} {'sale' if one else 'salen'} de crítico con {how}."
    elif measure == "reubicar":
        text = (
            f"Reubicar: {covered_text} {'tiene' if one else 'tienen'} amenaza alta y casa "
            f"en mal estado, y la obra con mejoramiento no {'lo' if one else 'los'} saca "
            "de crítico."
        )
    elif measure == FALLBACK_MEASURE:
        people = _plural(sum(item.antes.personas for item in critical), "persona", "personas")
        text = (
            f"Vigilar: ninguna medida del plan saca de crítico a su único inmueble crítico "
            f"({people}). Requiere visita y seguimiento."
            if total == 1
            else f"Vigilar: ninguna medida del plan saca de crítico a sus {total} inmuebles "
            f"críticos ({people}). Requieren visita y seguimiento."
        )
    else:
        text = "Comunicar: la zona no tiene inmuebles críticos."

    pending = [item for item in critical if item.medida_posible != measure]
    if pending and measure in MAIN_MEASURE_CANDIDATES:
        options = Counter(item.medida_posible for item in pending)
        parts = [
            _plural(options[name], f"se podría {name}", f"se podrían {name}")
            for name in MAIN_MEASURE_CANDIDATES
            if options[name]
        ]
        if options[None]:
            parts.append(
                f"{options[None]} sin medida que {'lo' if options[None] == 1 else 'los'} baje"
            )
        verb = "Queda" if len(pending) == 1 else "Quedan"
        text += (
            f" {verb} {_plural(len(pending), 'crítico', 'críticos')} que esta medida no "
            f"cubre: {', '.join(parts)}."
        )

    if critical:
        text += (
            " Comunicar como apoyo: "
            + (
                f"{_plural(notifiable_households, 'hogar', 'hogares')} de los inmuebles "
                "críticos "
                + ("acepta" if notifiable_households == 1 else "aceptan")
                + " notificaciones."
                if notifiable_households
                else "ningún hogar de los inmuebles críticos acepta notificaciones."
            )
        )

    if len(text) > JUSTIFICATION_MAX:
        raise ValueError(f"La justificación supera {JUSTIFICATION_MAX} caracteres: {text}")
    return text


def _zone_plan(
    zone: Mapping[str, Any],
    properties: Sequence[Mapping[str, Any]],
    households_by_property: Mapping[str, Sequence[Mapping[str, Any]]],
) -> ZonePlan:
    critical: list[CriticalProperty] = []
    for property_row in properties:
        households = households_by_property.get(property_row["id_inmueble"], ())
        antes = calculate_property_risk(property_row, households)
        if antes.nivel == TARGET_LEVEL:
            critical.append(evaluate_critical_property(property_row, households, antes))

    measure = _main_measure(critical)
    # Solo se simula la medida principal de la zona.
    covered = [item for item in critical if item.medida_posible == measure]
    notifiable = sum(
        1
        for item in critical
        for household in households_by_property.get(item.row["id_inmueble"], ())
        if household.get("acepta_notificaciones")
    )
    personas_antes = sum(item.antes.personas for item in critical)
    return ZonePlan(
        id_zona=str(zone["id_zona"]),
        medida=measure,
        justificacion=_justification(
            zone["tipo_amenaza"], measure, critical, covered, notifiable
        ),
        criticos_antes=len(critical),
        criticos_despues=len(critical) - len(covered),
        personas_antes=personas_antes,
        personas_despues=personas_antes - sum(item.antes.personas for item in covered),
        poblacion_vulnerable=sum(
            int(item.row[field] or 0) for item in critical for field in VULNERABLE_FIELDS
        ),
        suma_puntajes=sum((item.antes.puntaje for item in critical), Decimal("0")),
    )


def build_zone_plans(
    zones: Sequence[Mapping[str, Any]],
    properties: Sequence[Mapping[str, Any]],
    households: Sequence[Mapping[str, Any]],
) -> list[ZonePlan]:
    """Arma el plan de todas las zonas, ya ordenado y con su número de orden."""
    properties_by_zone: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for property_row in properties:
        properties_by_zone[property_row["id_zona"]].append(property_row)
    households_by_property: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for household in households:
        households_by_property[household["id_inmueble"]].append(household)

    plans = [
        _zone_plan(zone, properties_by_zone.get(zone["id_zona"], ()), households_by_property)
        for zone in zones
    ]
    plans.sort(
        key=lambda plan: tuple(-getattr(plan, field) for field in ZONE_ORDER_CRITERIA)
        + (plan.id_zona,)
    )
    return [
        replace(plan, orden=position)
        for position, plan in enumerate(plans, start=1)
    ]


def _load_plan_data(session: Session, tables: dict[str, Any]) -> list[ZonePlan]:
    zones = session.execute(select(tables["zonas"])).mappings().all()
    properties = session.execute(select(tables["inmuebles"])).mappings().all()
    households = session.execute(select(tables["hogares"])).mappings().all()
    return build_zone_plans(zones, properties, households)


def generate_and_persist_plan(session: Session, tables: dict[str, Any]) -> dict[str, Any]:
    """Calcula el plan y lo guarda en plan_zonas. Si se vuelve a generar, se actualiza."""
    plans = _load_plan_data(session, tables)
    values = [plan.database_values() for plan in plans]
    try:
        if values:
            statement = mysql_insert(tables["plan_zonas"]).values(values)
            statement = statement.on_duplicate_key_update(
                orden=statement.inserted.orden,
                medida=statement.inserted.medida,
                justificacion=statement.inserted.justificacion,
                criticos_antes=statement.inserted.criticos_antes,
                criticos_despues=statement.inserted.criticos_despues,
                personas_antes=statement.inserted.personas_antes,
                personas_despues=statement.inserted.personas_despues,
                calculado_en=func.current_timestamp(),
            )
            session.execute(statement)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise
    return plan_summary(plans)


def simulate_plan(session: Session, tables: dict[str, Any]) -> dict[str, Any]:
    """Simula el plan con los datos de hoy, sin guardar nada.

    Usa las mismas funciones que el plan guardado: si una visita cambió un dato, la
    simulación ya lo refleja aunque el plan no se haya vuelto a generar.
    """
    plans = _load_plan_data(session, tables)
    return {
        "zonas": [plan.database_values() for plan in plans],
        "totales": plan_summary(plans),
    }


def plan_summary(plans: Sequence[ZonePlan]) -> dict[str, Any]:
    """Totales del plan: zonas por medida y críticos y personas, antes y después."""
    criticos_antes = sum(plan.criticos_antes for plan in plans)
    criticos_despues = sum(plan.criticos_despues for plan in plans)
    return {
        "total_zonas": len(plans),
        "por_medida": dict(Counter(plan.medida for plan in plans)),
        "criticos_antes": criticos_antes,
        "criticos_despues": criticos_despues,
        "criticos_que_bajan": criticos_antes - criticos_despues,
        "personas_antes": sum(plan.personas_antes for plan in plans),
        "personas_despues": sum(plan.personas_despues for plan in plans),
    }
