import pytest

from app.services.risk import calculate_property_risk


def property_data(**overrides):
    values = {
        "id_inmueble": "INM-TEST",
        "tipo_amenaza": "inundacion",
        "nivel_amenaza": "alta",
        "distancia_cauce_m": 52,
        "distancia_vegetacion_m": None,
        "pendiente_terreno_pct": None,
        "tiene_muro_contencion": None,
        "estado_estructural": "Malo",
        "material_predominante": "Madera",
        "eventos_previos": 2,
        "tiene_alcantarillado": 1,
        "tipo_ocupacion": "Formal",
        "uso": "Residencial",
        "num_personas": 4,
    }
    return {**values, **overrides}


def household_data(**overrides):
    values = {
        "num_personas": 4,
        "menores_5": 0,
        "adultos_mayores": 0,
        "personas_discapacidad": 0,
        "grupo_sisben": "B",
        "tenencia": "Arriendo",
    }
    return {**values, **overrides}


def test_manual_examples_match_approved_model():
    cases = (
        (
            property_data(),
            [household_data()],
            32.7,
            "alto",
        ),
        (
            property_data(
                id_inmueble="INM-00829",
                tipo_amenaza="incendio_forestal",
                nivel_amenaza="alta",
                distancia_cauce_m=None,
                distancia_vegetacion_m=0,
                pendiente_terreno_pct=8.2,
                tiene_alcantarillado=0,
                estado_estructural="Regular",
                eventos_previos=1,
                tipo_ocupacion="Informal",
            ),
            [
                household_data(
                    menores_5=1,
                    grupo_sisben="B",
                    tenencia="Posesión sin título",
                )
            ],
            42.3,
            "critico",
        ),
        (
            property_data(
                id_inmueble="INM-00504",
                tipo_amenaza="deslizamiento",
                nivel_amenaza="alta",
                distancia_cauce_m=None,
                pendiente_terreno_pct=52.3,
                tiene_muro_contencion=1,
                estado_estructural="Bueno",
                material_predominante="Bloque/concreto",
                eventos_previos=0,
            ),
            [
                household_data(
                    menores_5=1,
                    grupo_sisben="D",
                    tenencia="Arriendo",
                )
            ],
            13.3,
            "bajo",
        ),
    )

    for property_row, households, expected_score, expected_level in cases:
        result = calculate_property_risk(property_row, households)
        assert float(result.puntaje) == pytest.approx(expected_score, abs=0.1)
        assert result.nivel == expected_level
        assert result.incompleto is False


def test_exposure_is_between_zero_and_one():
    # Cuatro personas: 0,5 + 0,5 × 3 ÷ 9 = 0,67 (tabla de referencia del plan).
    result = calculate_property_risk(property_data(), [household_data()])

    assert float(result.exposicion) == pytest.approx(0.67, abs=0.005)


def test_explanation_names_what_raises_the_score():
    # INM-00002: inundación alta a 52 m, casa en mal estado y de madera (PDF, sección 7).
    result = calculate_property_risk(property_data(), [household_data()])

    assert result.explicacion.startswith("Está a 52 m del cauce, en amenaza alta.")
    assert "La casa está en mal estado y es de madera." in result.explicacion
    assert "Falta" not in result.explicacion


def test_explanation_says_what_is_missing():
    result = calculate_property_risk(
        property_data(estado_estructural=None),
        [household_data(grupo_sisben="Sin encuesta")],
    )

    assert result.incompleto is True
    assert result.explicacion.endswith(
        "Falta el estado estructural y el grupo SISBÉN de algún hogar; "
        "requiere visita de verificación."
    )


def test_missing_physical_inputs_are_reweighted_and_marked_incomplete():
    result = calculate_property_risk(
        property_data(
            estado_estructural=None,
            material_predominante=None,
            eventos_previos=0,
            tiene_alcantarillado=1,
        ),
        [],
    )

    assert result.vulnerabilidad_fisica == 20
    assert result.vulnerabilidad_social is None
    assert result.incompleto is True
    assert "requiere visita de verificación" in result.explicacion


def test_fire_excludes_sewer_and_uses_most_vulnerable_household():
    result = calculate_property_risk(
        property_data(
            tipo_amenaza="incendio_forestal",
            distancia_cauce_m=None,
            distancia_vegetacion_m=0,
            tiene_alcantarillado=None,
            uso="Comercial",
            num_personas=0,
        ),
        [
            household_data(
                grupo_sisben="D",
                tenencia="Propia",
            ),
            household_data(
                menores_5=4,
                grupo_sisben="A",
                tenencia="Posesión sin título",
            ),
        ],
    )

    # La exposición va de 0 a 1 (PLAN.md, sección 9); un local comercial vale 0,4.
    assert float(result.exposicion) == 0.4
    assert result.vulnerabilidad_social == 100
    assert result.incompleto is False
