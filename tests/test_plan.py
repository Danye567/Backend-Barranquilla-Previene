from app.services.plan import (
    JUSTIFICATION_MAX,
    build_zone_plans,
    evaluate_critical_property,
    mitigated_property,
)
from app.services.risk import calculate_property_risk


def property_data(**overrides):
    """Inundación junto al cauce, casa en mal estado: crítica y solo se puede reubicar."""
    values = {
        "id_inmueble": "INM-T1",
        "id_zona": "ZI-T",
        "tipo_amenaza": "inundacion",
        "nivel_amenaza": "alta",
        "distancia_cauce_m": 0,
        "distancia_vegetacion_m": None,
        "pendiente_terreno_pct": None,
        "tiene_muro_contencion": 0,
        "estado_estructural": "Malo",
        "material_predominante": "Madera",
        "eventos_previos": 2,
        "tiene_alcantarillado": 0,
        "tipo_ocupacion": "Informal",
        "uso": "Residencial",
        "num_personas": 4,
        "menores_5": 1,
        "adultos_mayores": 1,
        "personas_discapacidad": 0,
    }
    return {**values, **overrides}


def landslide_data(**overrides):
    """Deslizamiento con pendiente máxima: crítico y baja con muro y mejoramiento."""
    values = {
        "id_inmueble": "INM-T2",
        "id_zona": "ZD-T",
        "tipo_amenaza": "deslizamiento",
        "distancia_cauce_m": None,
        "pendiente_terreno_pct": 54.6,
    }
    return property_data(**{**values, **overrides})


def household_data(id_inmueble, **overrides):
    values = {
        "id_inmueble": id_inmueble,
        "num_personas": 4,
        "menores_5": 1,
        "adultos_mayores": 1,
        "personas_discapacidad": 0,
        "grupo_sisben": "A",
        "tenencia": "Posesión sin título",
        "acepta_notificaciones": 1,
    }
    return {**values, **overrides}


def zone(id_zona, tipo_amenaza):
    return {"id_zona": id_zona, "tipo_amenaza": tipo_amenaza}


def evaluate(property_row):
    households = [household_data(property_row["id_inmueble"])]
    antes = calculate_property_risk(property_row, households)
    assert antes.nivel == "critico"
    return evaluate_critical_property(property_row, households, antes)


def test_mitigation_changes_only_the_work_and_one_state_step():
    landslide = mitigated_property(landslide_data())
    assert landslide["tiene_muro_contencion"] == 1
    assert landslide["estado_estructural"] == "Regular"

    flood = mitigated_property(property_data(estado_estructural="Regular"))
    assert flood["tiene_alcantarillado"] == 1
    assert flood["estado_estructural"] == "Bueno"

    fire = mitigated_property(
        property_data(tipo_amenaza="incendio_forestal", estado_estructural=None)
    )
    # En incendio no hay dato de obra, y un estado vacío sigue vacío: no se inventa.
    assert fire["tiene_alcantarillado"] == 0
    assert fire["estado_estructural"] is None


def test_each_critical_property_gets_the_measure_that_lowers_it():
    mitigable = evaluate(landslide_data())
    assert mitigable.medida_posible == "mitigar"
    assert mitigable.despues.nivel != "critico"

    relocatable = evaluate(property_data())
    assert relocatable.medida_posible == "reubicar"
    assert relocatable.despues.exposicion == 0
    assert relocatable.despues.puntaje == 0

    # Regular no cumple "casa en mal estado" y mitigar no basta: no hay medida.
    without_measure = evaluate(property_data(estado_estructural="Regular"))
    assert without_measure.medida_posible is None


def test_zone_plan_counts_before_and_after_and_orders_zones():
    properties = [
        landslide_data(),
        property_data(),
        property_data(id_inmueble="INM-T3", estado_estructural="Regular"),
        property_data(id_inmueble="INM-T4", estado_estructural="Regular", num_personas=6),
    ]
    households = [household_data(row["id_inmueble"]) for row in properties]
    zones = [zone("ZD-T", "deslizamiento"), zone("ZI-T", "inundacion"), zone("ZF-T", "incendio_forestal")]

    plans = {plan.id_zona: plan for plan in build_zone_plans(zones, properties, households)}

    flood = plans["ZI-T"]
    assert flood.medida == "reubicar"
    assert (flood.criticos_antes, flood.criticos_despues) == (3, 2)
    assert (flood.personas_antes, flood.personas_despues) == (14, 10)
    assert flood.orden == 1  # más personas en críticos

    landslide = plans["ZD-T"]
    assert landslide.medida == "mitigar"
    assert (landslide.criticos_antes, landslide.criticos_despues) == (1, 0)
    assert landslide.orden == 2

    empty = plans["ZF-T"]
    assert empty.medida == "comunicar"
    assert (empty.criticos_antes, empty.criticos_despues) == (0, 0)
    assert empty.orden == 3

    for plan in plans.values():
        assert plan.justificacion
        assert len(plan.justificacion) <= JUSTIFICATION_MAX


def test_tie_between_measures_prefers_mitigation():
    # Una casa que se mitiga y otra que se reubica, con las mismas personas.
    mitigable = landslide_data(id_inmueble="INM-M", id_zona="ZI-T")
    relocatable = property_data(id_inmueble="INM-R")
    properties = [mitigable, relocatable]
    households = [household_data(row["id_inmueble"]) for row in properties]

    [plan] = build_zone_plans([zone("ZI-T", "inundacion")], properties, households)

    assert plan.medida == "mitigar"
    assert (plan.criticos_antes, plan.criticos_despues) == (2, 1)


def test_zone_without_any_effective_measure_is_watched():
    properties = [property_data(estado_estructural="Regular")]
    households = [household_data("INM-T1")]

    [plan] = build_zone_plans([zone("ZI-T", "inundacion")], properties, households)

    assert plan.medida == "vigilar"
    assert plan.criticos_despues == plan.criticos_antes == 1
    assert "su único inmueble crítico" in plan.justificacion
