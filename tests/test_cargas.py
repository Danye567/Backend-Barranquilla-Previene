import csv
import io

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.schemas.inmuebles import InmuebleCreate
from app.services.cargas import (
    _apply_documented_property_cleaning,
    import_csv,
)


def test_property_upload_uses_the_documented_coordinate_and_neighborhood_fixes():
    property_data = InmuebleCreate(
        id_inmueble="INM-PRUEBA",
        direccion_aprox="Dirección de prueba",
        barrio="LA CHINITA",
        localidad="Suroriente",
        latitud=-74.82,
        longitud=10.97,
        id_zona="ZI-01",
        tipo_amenaza="inundacion",
        fuente_amenaza="Prueba",
        nivel_amenaza="media",
        uso="Residencial",
        tipo_ocupacion="Formal",
    )

    cleaned = _apply_documented_property_cleaning(property_data)

    assert cleaned.barrio == "La Chinita"
    assert cleaned.latitud == 10.97
    assert cleaned.longitud == -74.82


def test_upload_confirmation_requires_validation_before_write(api_client):
    from uuid import uuid4

    from app.core.dependencies import get_current_user

    household_id = "T" + uuid4().hex[:11]
    headers = [
        "id_hogar",
        "id_inmueble",
        "num_personas",
        "menores_5",
        "adultos_mayores",
        "personas_discapacidad",
        "jefe_hogar_sexo",
        "jefe_hogar_rango_edad",
        "grupo_sisben",
        "tenencia",
        "canal_contacto_preferido",
        "telefono_enmascarado",
        "acepta_notificaciones",
    ]
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(headers)
    writer.writerow(
        [
            household_id,
            "INM-NOEXIST",
            1,
            0,
            0,
            0,
            "",
            "",
            "Sin encuesta",
            "",
            "",
            "",
            "False",
        ]
    )
    csv_content = output.getvalue().encode("utf-8")

    app = api_client.app
    app.dependency_overrides[get_current_user] = lambda: {
        "id_usuario": 1,
        "nombre": "Oficina",
        "usuario": "oficina_test",
        "rol": "oficina",
        "activo": 1,
    }
    try:
        preview = api_client.post(
            "/api/cargas",
            data={"tipo_archivo": "hogares", "confirmar": "false"},
            files={"archivo": ("hogares.csv", csv_content, "text/csv")},
        )
        assert preview.status_code == 200
        report = preview.json()["data"]
        assert report["filas_leidas"] == 1
        assert report["filas_validas"] == 0
        assert report["guardado"] is False
        assert "id_inmueble no existe" in report["errores"][0]["error"]

        rejected = api_client.post(
            "/api/cargas",
            data={"tipo_archivo": "hogares", "confirmar": "true"},
            files={"archivo": ("hogares.csv", csv_content, "text/csv")},
        )
        assert rejected.status_code == 422
        assert "no existe" in rejected.json()["error"]["detail"]["errores"][0]["error"]
    finally:
        app.dependency_overrides.clear()


def test_confirmed_property_upload_commits_only_inside_caller_transaction():
    from uuid import uuid4

    import pytest

    from app.database.connection import engine
    from app.models import reflect_existing_schema

    property_id = "T" + uuid4().hex[:11]
    try:
        connection = engine.connect()
    except SQLAlchemyError as exc:
        pytest.skip(f"MariaDB de integración no disponible: {type(exc).__name__}")

    transaction = connection.begin()
    try:
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            tables = reflect_existing_schema(engine)
            zone_id = session.scalar(select(tables["zonas"].c.id_zona).limit(1))
            property_input = InmuebleCreate(
                id_inmueble=property_id,
                direccion_aprox="Prueba transaccional",
                barrio="Barrio de prueba",
                localidad="Localidad de prueba",
                latitud=10.95,
                longitud=-74.80,
                id_zona=zone_id,
                tipo_amenaza="inundacion",
                fuente_amenaza="Prueba",
                nivel_amenaza="media",
                uso="Residencial",
                tipo_ocupacion="Formal",
            )
            output = io.StringIO(newline="")
            writer = csv.DictWriter(
                output,
                fieldnames=list(InmuebleCreate.model_fields),
            )
            writer.writeheader()
            writer.writerow(property_input.model_dump(mode="json"))

            report = import_csv(
                session,
                tables,
                file_name="inmuebles.csv",
                raw=output.getvalue().encode("utf-8"),
                file_type="inmuebles",
                confirm=True,
            )

            assert report["guardado"] is True
            assert report["filas_validas"] == 1
            assert session.scalar(
                select(tables["inmuebles"].c.id_inmueble).where(
                    tables["inmuebles"].c.id_inmueble == property_id
                )
            ) == property_id
    finally:
        transaction.rollback()
        connection.close()

    with engine.connect() as verification_connection:
        assert verification_connection.scalar(
            select(tables["inmuebles"].c.id_inmueble).where(
                tables["inmuebles"].c.id_inmueble == property_id
            )
        ) is None
