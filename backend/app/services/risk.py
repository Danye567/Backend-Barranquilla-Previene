from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from sqlalchemy import func, insert as sqlalchemy_insert, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


MODEL_APPROVED = True

LEVEL_RANGES = {
    "alta": (70.0, 100.0),
    "media": (40.0, 70.0),
    "baja": (10.0, 40.0),
}
DISTANCE_RANGES = {
    "inundacion": {
        "alta": (0.0, 90.0),
        "media": (91.0, 220.0),
        "baja": (221.0, 388.0),
    },
    "incendio_forestal": {
        "alta": (0.0, 68.0),
        "media": (42.0, 213.0),
        "baja": (133.0, 241.0),
    },
}
SLOPE_RANGES = {
    "alta": (18.8, 54.6),
    "media": (4.0, 49.1),
    "baja": (4.0, 38.7),
}
PHYSICAL_WEIGHTS = {
    "estado_estructural": 0.35,
    "material_predominante": 0.30,
    "eventos_previos": 0.20,
    "tiene_alcantarillado": 0.10,
    "tipo_ocupacion": 0.05,
}
STATE_SCORES = {"Bueno": 20.0, "Regular": 60.0, "Malo": 100.0}
MATERIAL_SCORES = {
    "Bloque/concreto": 20.0,
    "Mixto": 50.0,
    "Bahareque": 80.0,
    "Madera": 80.0,
    "Materiales recuperados": 100.0,
}
OCCUPATION_SCORES = {"Formal": 20.0, "Informal": 100.0}
SISBEN_SCORES = {"A": 100.0, "B": 75.0, "C": 50.0, "D": 20.0}
TENURE_SCORES = {
    "Propia": 20.0,
    "Arriendo": 60.0,
    "Familiar/cedida": 60.0,
    "Posesión sin título": 100.0,
}
SOCIAL_WEIGHTS = {
    "necesita_ayuda": 0.50,
    "grupo_sisben": 0.30,
    "tenencia": 0.20,
}
RISK_LEVELS = ("critico", "alto", "medio", "bajo")
MISSING_LABELS = {
    "estado_estructural": "estado estructural",
    "material_predominante": "material predominante",
    "eventos_previos": "eventos previos",
    "tiene_alcantarillado": "alcantarillado",
    "tipo_ocupacion": "tipo de ocupación",
    "necesita_ayuda": "datos de población vulnerable del hogar",
    "grupo_sisben": "grupo SISBÉN",
    "tenencia": "tenencia del hogar",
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
        field = "distancia_cauce_m" if hazard == "inundacion" else "distancia_vegetacion_m"
        distance = property_row[field]
        if distance is None:
            raise ValueError(
                f"{property_row['id_inmueble']}: falta {field}; no se puede evaluar la amenaza."
            )
        input_min, input_max = DISTANCE_RANGES[hazard][level]
        progress = (float(distance) - input_min) / (input_max - input_min)
        threat = level_max - min(1.0, max(0.0, progress)) * (level_max - level_min)
    elif hazard == "deslizamiento":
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
            threat *= 0.70
    else:
        raise ValueError(f"{property_row['id_inmueble']}: tipo de amenaza no válido.")
    return threat


def _physical_vulnerability(
    property_row: Mapping[str, Any],
    missing: list[str],
) -> float | None:
    values: dict[str, float | None] = {
        "estado_estructural": STATE_SCORES.get(property_row["estado_estructural"]),
        "material_predominante": MATERIAL_SCORES.get(property_row["material_predominante"]),
        "eventos_previos": (
            20.0 + min(4, int(property_row["eventos_previos"])) * 20.0
            if property_row["eventos_previos"] is not None
            else None
        ),
        "tipo_ocupacion": OCCUPATION_SCORES.get(property_row["tipo_ocupacion"]),
    }

    if property_row["tipo_amenaza"] != "incendio_forestal":
        sewage = property_row["tiene_alcantarillado"]
        values["tiene_alcantarillado"] = (
            20.0 if sewage == 1 else 100.0 if sewage == 0 else None
        )

    for field, score in values.items():
        if score is None:
            missing.append(field)
    return _weighted_average(
        [
            (score, PHYSICAL_WEIGHTS[field])
            for field, score in values.items()
            if score is not None
        ]
    )


def _social_vulnerability(
    households: Sequence[Mapping[str, Any]],
    missing: list[str],
) -> float | None:
    household_scores: list[float] = []
    for household in households:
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
                100.0,
                20.0 + 80.0 * sum(vulnerable_people) / people,
            )

        sisben = household["grupo_sisben"]
        sisben_score = SISBEN_SCORES.get(sisben)
        tenure_score = TENURE_SCORES.get(household["tenencia"])
        components = {
            "necesita_ayuda": need_score,
            "grupo_sisben": sisben_score,
            "tenencia": tenure_score,
        }
        missing.extend(field for field, score in components.items() if score is None)
        score = _weighted_average(
            [
                (value, SOCIAL_WEIGHTS[field])
                for field, value in components.items()
                if value is not None
            ]
        )
        if score is not None:
            household_scores.append(score)

    return max(household_scores) if household_scores else None


def calculate_property_risk(
    property_row: Mapping[str, Any],
    households: Sequence[Mapping[str, Any]],
) -> RiskResult:
    missing: list[str] = []
    threat = _threat(property_row)
    physical = _physical_vulnerability(property_row, missing)
    social = _social_vulnerability(households, missing)
    if physical is None and social is None:
        raise ValueError(
            f"{property_row['id_inmueble']}: no hay datos para calcular vulnerabilidad."
        )
    vulnerability = _weighted_average(
        [
            (value, 0.50)
            for value in (physical, social)
            if value is not None
        ]
    )
    if vulnerability is None:
        raise ValueError(
            f"{property_row['id_inmueble']}: no hay datos para calcular vulnerabilidad."
        )

    use = property_row["uso"]
    if use == "Comercial":
        exposure = 0.40
    elif use in {"Residencial", "Mixto"}:
        people = property_row["num_personas"]
        if people is None:
            raise ValueError(
                f"{property_row['id_inmueble']}: falta num_personas; "
                "no se puede calcular la exposición."
            )
        exposure = min(1.0, 0.50 + 0.50 * (int(people) - 1) / 9.0)
    else:
        raise ValueError(f"{property_row['id_inmueble']}: uso del inmueble no válido.")

    score = threat / 100.0 * vulnerability * exposure
    rounded_score = _rounded(score)
    if rounded_score >= 40:
        level = "critico"
    elif rounded_score >= 25:
        level = "alto"
    elif rounded_score >= 15:
        level = "medio"
    else:
        level = "bajo"

    missing_fields = tuple(dict.fromkeys(missing))
    physical_text = f"{physical:.2f}/100" if physical is not None else "sin datos"
    social_text = f"{social:.2f}/100" if social is not None else "no aplica (sin hogares)"
    explanation = (
        f"Amenaza {threat:.2f}/100; vulnerabilidad física "
        f"{physical_text}; vulnerabilidad social {social_text}; "
        f"vulnerabilidad global {vulnerability:.2f}/100; "
        f"exposición {exposure * 100:.2f}/100. "
        f"Riesgo = ({threat:.2f}/100) × {vulnerability:.2f} × "
        f"({exposure * 100:.2f}/100) = {score:.2f}/100."
    )
    if missing_fields:
        labels = ", ".join(MISSING_LABELS.get(field, field) for field in missing_fields)
        explanation += f" Incompleto: falta {labels}; requiere visita de verificación."

    return RiskResult(
        id_inmueble=str(property_row["id_inmueble"]),
        amenaza=_rounded(threat),
        vulnerabilidad_fisica=_rounded(physical) if physical is not None else None,
        vulnerabilidad_social=_rounded(social) if social is not None else None,
        exposicion=_rounded(exposure * 100.0),
        puntaje=rounded_score,
        nivel=level,
        incompleto=bool(missing_fields),
        explicacion=explanation,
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
