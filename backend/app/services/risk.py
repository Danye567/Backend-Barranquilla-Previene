"""Cálculo del riesgo de cada inmueble (PLAN.md, sección 9).

Este es el único archivo con la lógica del modelo; la simulación del plan debe usar
estas mismas funciones. Los valores y pesos viven en app/core/parametros_riesgo.py.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import func, insert as sqlalchemy_insert, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.parametros_riesgo import (
    COMMERCIAL_EXPOSURE,
    COMMERCIAL_USE,
    DISTANCE_FIELDS,
    DISTANCE_RANGES,
    EVENT_SCORES,
    EVENTS_CAP,
    EXPLAIN_HAZARD_LEVEL,
    EXPLAIN_MIN_SCORE,
    EXPOSURE_BASE,
    EXPOSURE_FULL_AT_PEOPLE,
    EXPOSURE_MAX,
    EXPOSURE_SPAN,
    LEVEL_RANGES,
    LOWEST_RISK_LEVEL,
    MATERIAL_SCORES,
    MODEL_APPROVED,
    NEED_HELP_BASE,
    NEED_HELP_SPAN,
    OCCUPATION_SCORES,
    PHYSICAL_WEIGHTS,
    RESIDENTIAL_USES,
    RETAINING_WALL_FACTOR,
    RETAINING_WALL_HAZARD,
    RISK_LEVELS,
    RISK_THRESHOLDS,
    SCORE_MAX,
    SEWER_NOT_APPLICABLE,
    SEWER_SCORES,
    SISBEN_SCORES,
    SLOPE_RANGES,
    SOCIAL_WEIGHTS,
    STATE_SCORES,
    TENURE_SCORES,
    VULNERABILITY_WEIGHTS,
)

__all__ = [
    "MODEL_APPROVED",
    "RISK_LEVELS",
    "RiskResult",
    "calculate_and_persist_risks",
    "calculate_property_risk",
]

# Textos para las alertas y la explicación. Son palabras, no valores del modelo.
MISSING_LABELS = {
    "estado_estructural": "el estado estructural",
    "material_predominante": "el material predominante",
    "eventos_previos": "los eventos previos",
    "tiene_alcantarillado": "el dato de alcantarillado",
    "tipo_ocupacion": "el tipo de ocupación",
    "necesita_ayuda": "los datos de población vulnerable del hogar",
    "grupo_sisben": "el grupo SISBÉN de algún hogar",
    "tenencia": "la tenencia del hogar",
}
STATE_TEXT = {"Bueno": "buen estado", "Regular": "estado regular", "Malo": "mal estado"}
SISBEN_TEXT = {
    "A": "pobreza extrema",
    "B": "pobreza moderada",
    "C": "vulnerable",
    "D": "no pobre ni vulnerable",
}


@dataclass(frozen=True)
class RiskResult:
    id_inmueble: str
    amenaza: Decimal
    vulnerabilidad_fisica: Decimal | None
    vulnerabilidad_social: Decimal | None
    exposicion: Decimal
    puntaje: Decimal
    nivel: str
    incompleto: bool
    explicacion: str
    personas: int
    campos_faltantes: tuple[str, ...]

    def database_values(self, position: int) -> dict[str, Any]:
        return {
            "id_inmueble": self.id_inmueble,
            "amenaza": self.amenaza,
            "vulnerabilidad_fisica": self.vulnerabilidad_fisica,
            "vulnerabilidad_social": self.vulnerabilidad_social,
            "exposicion": self.exposicion,
            "puntaje": self.puntaje,
            "nivel": self.nivel,
            "posicion": position,
            "incompleto": self.incompleto,
            "explicacion": self.explicacion,
        }


def _rounded(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _weighted_average(values: Sequence[tuple[float, float]]) -> float | None:
    """Promedio ponderado con los datos que existen: el peso de lo que falta se reparte."""
    available = [(value, weight) for value, weight in values if value is not None]
    weight_total = sum(weight for _, weight in available)
    if weight_total == 0:
        return None
    return sum(value * weight for value, weight in available) / weight_total


def _threat(property_row: Mapping[str, Any]) -> float:
    hazard = property_row["tipo_amenaza"]
    level = property_row["nivel_amenaza"]
    if level not in LEVEL_RANGES:
        raise ValueError(f"{property_row['id_inmueble']}: nivel de amenaza no válido.")

    level_min, level_max = LEVEL_RANGES[level]
    if hazard in DISTANCE_RANGES:
        # Inundación e incendio: más lejos, menos peligro. Se parte del máximo del rango.
        field = DISTANCE_FIELDS[hazard]
        distance = property_row[field]
        if distance is None:
            raise ValueError(
                f"{property_row['id_inmueble']}: falta {field}; no se puede evaluar la amenaza."
            )
        input_min, input_max = DISTANCE_RANGES[hazard][level]
        progress = (float(distance) - input_min) / (input_max - input_min)
        threat = level_max - min(1.0, max(0.0, progress)) * (level_max - level_min)
    elif hazard == RETAINING_WALL_HAZARD:
        # Deslizamiento: más pendiente, más peligro. Se parte del mínimo del rango.
        slope = property_row["pendiente_terreno_pct"]
        if slope is None:
            raise ValueError(
                f"{property_row['id_inmueble']}: falta pendiente_terreno_pct; "
                "no se puede evaluar la amenaza."
            )
        input_min, input_max = SLOPE_RANGES[level]
        progress = (float(slope) - input_min) / (input_max - input_min)
        threat = level_min + min(1.0, max(0.0, progress)) * (level_max - level_min)
        if property_row["tiene_muro_contencion"] == 1:
            threat *= RETAINING_WALL_FACTOR
    else:
        raise ValueError(f"{property_row['id_inmueble']}: tipo de amenaza no válido.")
    return threat


def _physical_scores(property_row: Mapping[str, Any]) -> dict[str, float | None]:
    """Valor de 20 a 100 de cada dato de la casa. None si falta."""
    events = property_row["eventos_previos"]
    scores: dict[str, float | None] = {
        "estado_estructural": STATE_SCORES.get(property_row["estado_estructural"]),
        "material_predominante": MATERIAL_SCORES.get(property_row["material_predominante"]),
        "eventos_previos": (
            EVENT_SCORES[min(EVENTS_CAP, int(events))] if events is not None else None
        ),
        "tipo_ocupacion": OCCUPATION_SCORES.get(property_row["tipo_ocupacion"]),
    }
    # En incendio el alcantarillado no aplica: no se incluye y no cuenta como faltante.
    if property_row["tipo_amenaza"] not in SEWER_NOT_APPLICABLE:
        sewage = property_row["tiene_alcantarillado"]
        scores["tiene_alcantarillado"] = (
            SEWER_SCORES[bool(sewage)] if sewage is not None else None
        )
    return scores


def _physical_vulnerability(
    property_row: Mapping[str, Any],
    missing: list[str],
) -> tuple[float | None, dict[str, float | None]]:
    scores = _physical_scores(property_row)
    missing.extend(field for field, score in scores.items() if score is None)
    value = _weighted_average(
        [(score, PHYSICAL_WEIGHTS[field]) for field, score in scores.items()]
    )
    return value, scores


def _household_scores(household: Mapping[str, Any]) -> dict[str, float | None]:
    """Valor de 20 a 100 de cada dato de un hogar. None si falta."""
    people = household["num_personas"]
    vulnerable_people = (
        household["menores_5"],
        household["adultos_mayores"],
        household["personas_discapacidad"],
    )
    if people is None or people <= 0 or any(value is None for value in vulnerable_people):
        need_score = None
    else:
        need_score = min(
            SCORE_MAX,
            NEED_HELP_BASE + NEED_HELP_SPAN * sum(vulnerable_people) / people,
        )
    return {
        "necesita_ayuda": need_score,
        # "Sin encuesta" no está en SISBEN_SCORES, así que queda como faltante.
        "grupo_sisben": SISBEN_SCORES.get(household["grupo_sisben"]),
        "tenencia": TENURE_SCORES.get(household["tenencia"]),
    }


def _social_vulnerability(
    households: Sequence[Mapping[str, Any]],
    missing: list[str],
) -> tuple[float | None, Mapping[str, Any] | None, dict[str, float | None]]:
    """Devuelve la vulnerabilidad del hogar más frágil, ese hogar y sus valores."""
    fragile_score: float | None = None
    fragile_household: Mapping[str, Any] | None = None
    fragile_scores: dict[str, float | None] = {}
    for household in households:
        scores = _household_scores(household)
        missing.extend(field for field, score in scores.items() if score is None)
        score = _weighted_average(
            [(value, SOCIAL_WEIGHTS[field]) for field, value in scores.items()]
        )
        if score is not None and (fragile_score is None or score > fragile_score):
            fragile_score, fragile_household, fragile_scores = score, household, scores
    return fragile_score, fragile_household, fragile_scores


def _exposure(property_row: Mapping[str, Any]) -> float:
    use = property_row["uso"]
    if use == COMMERCIAL_USE:
        return COMMERCIAL_EXPOSURE
    if use in RESIDENTIAL_USES:
        people = property_row["num_personas"]
        if people is None:
            raise ValueError(
                f"{property_row['id_inmueble']}: falta num_personas; "
                "no se puede calcular la exposición."
            )
        return min(
            EXPOSURE_MAX,
            EXPOSURE_BASE
            + EXPOSURE_SPAN * (int(people) - 1) / (EXPOSURE_FULL_AT_PEOPLE - 1),
        )
    raise ValueError(f"{property_row['id_inmueble']}: uso del inmueble no válido.")


def _risk_level(score: Decimal) -> str:
    for level, threshold in RISK_THRESHOLDS:
        if score >= Decimal(str(threshold)):
            return level
    return LOWEST_RISK_LEVEL


def _number(value: Any) -> str:
    """52.0 -> "52"; 52.3 -> "52,3"."""
    return f"{float(value):.1f}".rstrip("0").rstrip(".").replace(".", ",")


def _join(items: Sequence[str]) -> str:
    """["a", "b", "c"] -> "a, b y c"."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " y " + items[-1]


def _hazard_text(property_row: Mapping[str, Any]) -> str | None:
    level = property_row["nivel_amenaza"]
    if level != EXPLAIN_HAZARD_LEVEL:
        return None
    hazard = property_row["tipo_amenaza"]
    if hazard == "inundacion":
        return f"Está a {_number(property_row['distancia_cauce_m'])} m del cauce, en amenaza {level}"
    if hazard == "incendio_forestal":
        return (
            f"Está a {_number(property_row['distancia_vegetacion_m'])} m de la vegetación, "
            f"en amenaza {level}"
        )
    text = f"Tiene una pendiente de {_number(property_row['pendiente_terreno_pct'])} %, en amenaza {level}"
    if property_row["tiene_muro_contencion"] == 1:
        text += ", aunque tiene muro de contención"
    return text


def _factor_texts(
    property_row: Mapping[str, Any],
    physical_scores: Mapping[str, float | None],
    household: Mapping[str, Any] | None,
    household_scores: Mapping[str, float | None],
) -> list[str]:
    """Datos de la casa y del hogar más frágil con valor alto, del de mayor peso al menor."""
    high_state = (physical_scores.get("estado_estructural") or 0) >= EXPLAIN_MIN_SCORE
    # Si ya se dijo "la casa está en mal estado", sigue "y es de madera" sin repetir "la casa".
    material_subject = "es de" if high_state else "la casa es de"
    house_texts = {
        "estado_estructural": lambda: f"la casa está en {STATE_TEXT.get(property_row['estado_estructural'], 'mal estado')}",
        "material_predominante": lambda: f"{material_subject} {str(property_row['material_predominante']).lower()}",
        "eventos_previos": lambda: f"ha sufrido {property_row['eventos_previos']} emergencias",
        "tiene_alcantarillado": lambda: "no tiene alcantarillado",
        "tipo_ocupacion": lambda: f"la ocupación es {str(property_row['tipo_ocupacion']).lower()}",
    }
    factors: list[tuple[float, str]] = [
        (VULNERABILITY_WEIGHTS["fisica"] * PHYSICAL_WEIGHTS[field], house_texts[field]())
        for field, score in physical_scores.items()
        if score is not None and score >= EXPLAIN_MIN_SCORE
    ]
    if household is not None:
        people = int(household["num_personas"] or 0)
        need = (
            int(household["menores_5"] or 0)
            + int(household["adultos_mayores"] or 0)
            + int(household["personas_discapacidad"] or 0)
        )
        family_texts = {
            "necesita_ayuda": lambda: (
                f"{min(need, people)} de {people} personas del hogar necesitan ayuda para salir"
            ),
            "grupo_sisben": lambda: (
                f"el hogar está en SISBÉN {household['grupo_sisben']} "
                f"({SISBEN_TEXT.get(household['grupo_sisben'], '')})"
            ),
            "tenencia": lambda: f"la tenencia es {str(household['tenencia']).lower()}",
        }
        factors += [
            (VULNERABILITY_WEIGHTS["social"] * SOCIAL_WEIGHTS[field], family_texts[field]())
            for field, score in household_scores.items()
            if score is not None and score >= EXPLAIN_MIN_SCORE
        ]
    # sorted() es estable: con el mismo peso se respeta el orden de la tabla del plan.
    return [text for _, text in sorted(factors, key=lambda factor: -factor[0])]


def _explanation(
    property_row: Mapping[str, Any],
    physical_scores: Mapping[str, float | None],
    household: Mapping[str, Any] | None,
    household_scores: Mapping[str, float | None],
    missing_fields: Sequence[str],
) -> str:
    """Qué subió el puntaje (PLAN.md, sección 9, "Explicación del puntaje")."""
    sentences = []
    hazard_text = _hazard_text(property_row)
    if hazard_text:
        sentences.append(hazard_text + ".")
    factors = _factor_texts(property_row, physical_scores, household, household_scores)
    if factors:
        text = _join(factors)
        sentences.append(text[0].upper() + text[1:] + ".")
    if not sentences:
        sentences.append(
            "Ningún dato llega a un valor alto: el puntaje sale de la suma de "
            "factores moderados."
        )
    if missing_fields:
        labels = [MISSING_LABELS.get(field, field) for field in missing_fields]
        sentences.append(f"Falta {_join(labels)}; requiere visita de verificación.")
    return " ".join(sentences)


def calculate_property_risk(
    property_row: Mapping[str, Any],
    households: Sequence[Mapping[str, Any]],
    exposicion_simulada: float | None = None,
) -> RiskResult:
    """Calcula el riesgo de un inmueble.

    exposicion_simulada solo la usa la simulación del plan (reubicar deja la exposición en
    0). Si no se pasa, la exposición sale de los datos, como siempre.
    """
    missing: list[str] = []
    threat = _threat(property_row)
    physical, physical_scores = _physical_vulnerability(property_row, missing)
    social, household, household_scores = _social_vulnerability(households, missing)
    if physical is None and social is None:
        raise ValueError(
            f"{property_row['id_inmueble']}: no hay datos para calcular vulnerabilidad."
        )
    # Si la social no aplica (sin hogares), la vulnerabilidad es solo la física.
    vulnerability = _weighted_average(
        [
            (physical, VULNERABILITY_WEIGHTS["fisica"]),
            (social, VULNERABILITY_WEIGHTS["social"]),
        ]
    )
    exposure = (
        _exposure(property_row) if exposicion_simulada is None else exposicion_simulada
    )

    score = threat / 100.0 * vulnerability * exposure
    rounded_score = _rounded(score)
    missing_fields = tuple(dict.fromkeys(missing))

    return RiskResult(
        id_inmueble=str(property_row["id_inmueble"]),
        amenaza=_rounded(threat),
        vulnerabilidad_fisica=_rounded(physical) if physical is not None else None,
        vulnerabilidad_social=_rounded(social) if social is not None else None,
        exposicion=_rounded(exposure),
        puntaje=rounded_score,
        nivel=_risk_level(rounded_score),
        incompleto=bool(missing_fields),
        explicacion=_explanation(
            property_row, physical_scores, household, household_scores, missing_fields
        ),
        personas=int(property_row["num_personas"] or 0),
        campos_faltantes=missing_fields,
    )




def calculate_and_persist_risks(
    session: Session,
    tables: dict[str, Any],
) -> dict[str, Any]:
    properties = tables["inmuebles"]
    households_table = tables["hogares"]
    risk_table = tables["resultados_riesgo"]
    alerts_table = tables["alertas_calidad"]
    visits_table = tables["visitas"]
    users_table = tables["usuarios"]
    properties_rows = session.execute(select(properties)).mappings().all()
    household_rows = session.execute(select(households_table)).mappings().all()

    households_by_property: dict[str, list[Mapping[str, Any]]] = {}
    for household in household_rows:
        households_by_property.setdefault(household["id_inmueble"], []).append(household)

    results = [
        calculate_property_risk(
            property_row,
            households_by_property.get(property_row["id_inmueble"], ()),
        )
        for property_row in properties_rows
    ]
    results.sort(
        key=lambda result: (
            -result.puntaje,
            -result.personas,
            result.id_inmueble,
        )
    )
    values = [
        result.database_values(position)
        for position, result in enumerate(results, start=1)
    ]
    pending_alerts = set(
        session.execute(
            select(alerts_table.c.id_inmueble)
            .where(
                alerts_table.c.tipo_alerta == "dato_faltante",
                alerts_table.c.estado_alerta == "pendiente",
            )
            .with_for_update()
        ).scalars()
    )
    open_visits = set(
        session.execute(
            select(visits_table.c.id_inmueble).where(
                visits_table.c.estado_visita != "completada"
            )
        ).scalars()
    )
    active_field_users = session.scalar(
        select(func.count())
        .select_from(users_table)
        .where(users_table.c.rol == "campo", users_table.c.activo.is_(True))
    )
    alerts_to_create = [
        {
            "id_inmueble": result.id_inmueble,
            "tipo_alerta": "dato_faltante",
            "descripcion": "Datos faltantes para evaluar el riesgo: "
            + ", ".join(
                MISSING_LABELS.get(field, field)
                for field in result.campos_faltantes
            ),
            "accion": "Asignar visita de verificación",
            "estado_alerta": "pendiente",
        }
        for result in results
        if result.incompleto and result.id_inmueble not in pending_alerts
    ]

    try:
        if alerts_to_create:
            session.execute(sqlalchemy_insert(alerts_table), alerts_to_create)
        if values:
            for start in range(0, len(values), 200):
                statement = mysql_insert(risk_table).values(values[start : start + 200])
                statement = statement.on_duplicate_key_update(
                    amenaza=statement.inserted.amenaza,
                    vulnerabilidad_fisica=statement.inserted.vulnerabilidad_fisica,
                    vulnerabilidad_social=statement.inserted.vulnerabilidad_social,
                    exposicion=statement.inserted.exposicion,
                    puntaje=statement.inserted.puntaje,
                    nivel=statement.inserted.nivel,
                    posicion=statement.inserted.posicion,
                    incompleto=statement.inserted.incompleto,
                    explicacion=statement.inserted.explicacion,
                    calculado_en=func.current_timestamp(),
                )
                session.execute(statement)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise

    counts = {level: 0 for level in RISK_LEVELS}
    for result in results:
        counts[result.nivel] += 1
    return {
        "total_inmuebles": len(results),
        "por_nivel": counts,
        "incompletos": sum(result.incompleto for result in results),
        "alertas_creadas": len(alerts_to_create),
        "usuarios_campo_activos": int(active_field_users or 0),
        "visitas_por_asignar": sum(
            result.incompleto and result.id_inmueble not in open_visits
            for result in results
        ),
    }
