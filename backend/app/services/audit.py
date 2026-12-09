from datetime import date, datetime
from typing import Any

from sqlalchemy import insert
from sqlalchemy.orm import Session
from sqlalchemy.sql.schema import Table


def record_change(
    session: Session,
    history_table: Table,
    *,
    visit_id: int,
    field: str,
    old_value: Any,
    new_value: Any,
    household_id: str | None = None,
) -> None:
    if old_value == new_value:
        return
    session.execute(
        insert(history_table).values(
            id_visita=visit_id,
            id_hogar=household_id,
            campo=field,
            valor_anterior=_string_value(old_value),
            valor_nuevo=_string_value(new_value),
        )
    )


def _string_value(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)
