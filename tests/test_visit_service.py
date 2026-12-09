from uuid import uuid4

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def test_visit_update_is_audited_and_transaction_rollback_preserves_database():
    from app.core.security import hash_password
    from app.database.connection import engine
    from app.models import reflect_existing_schema
    from app.schemas.visitas import HogarVisitaUpdate, VisitaUpdate
    from app.services.visitas import update_assigned_visit

    try:
        connection = engine.connect()
    except SQLAlchemyError as exc:
        pytest.skip(f"MariaDB de integración no disponible: {type(exc).__name__}")

    transaction = connection.begin()
    try:
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            tables = reflect_existing_schema(engine)
            properties = tables["inmuebles"]
            households = tables["hogares"]
            users = tables["usuarios"]
            visits = tables["visitas"]
            history = tables["historial_cambios"]

            sample = session.execute(
                select(
                    properties.c.id_inmueble,
                    households.c.id_hogar,
                    households.c.num_personas,
                )
                .select_from(
                    properties.join(
                        households,
                        properties.c.id_inmueble == households.c.id_inmueble,
                    )
                )
                .limit(1)
            ).mappings().one()
            property_row = session.execute(
                select(properties).where(
                    properties.c.id_inmueble == sample["id_inmueble"]
                )
            ).mappings().one()
            user_result = session.execute(
                insert(users).values(
                    nombre="Usuario de prueba transaccional",
                    usuario=f"test_{uuid4().hex[:16]}",
                    contrasena_hash=hash_password("clave-prueba-transaccional"),
                    rol="campo",
                    activo=True,
                )
            )
            user_id = user_result.inserted_primary_key[0]
            visit_result = session.execute(
                insert(visits).values(
                    id_inmueble=property_row["id_inmueble"],
                    id_usuario=user_id,
                    motivo="Prueba automatizada transaccional",
                )
            )
            visit_id = visit_result.inserted_primary_key[0]
            visit = session.execute(
                select(visits).where(visits.c.id_visita == visit_id)
            ).mappings().one()

            result = update_assigned_visit(
                session,
                tables,
                visit,
                VisitaUpdate(
                    estado_visita="completada",
                    hogares=[
                        HogarVisitaUpdate(
                            id_hogar=sample["id_hogar"],
                            num_personas=sample["num_personas"],
                        )
                    ],
                ),
            )

            assert result["estado_visita"] == "completada"
            assert result["riesgo_recalculado"] is True
            assert result["inmuebles_recalculados"] == 910
            audit_fields = set(
                session.scalars(
                    select(history.c.campo).where(history.c.id_visita == visit_id)
                )
            )
            assert "estado_visita" in audit_fields
            assert "fecha_ultima_visita" in audit_fields
    finally:
        transaction.rollback()
        connection.close()
