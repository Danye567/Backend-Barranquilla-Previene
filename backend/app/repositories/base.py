from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, func, or_, select, update
from sqlalchemy.orm import Session
from sqlalchemy.sql import ColumnElement
from sqlalchemy.sql.schema import Table


class TableRepository:
    def __init__(self, table: Table):
        self.table = table

    def get(self, session: Session, key: str, value: Any) -> Mapping[str, Any] | None:
        row = session.execute(
            select(self.table).where(self.table.c[key] == value)
        ).mappings().one_or_none()
        return row

    def count(
        self,
        session: Session,
        filters: Mapping[str, Any] | None = None,
    ) -> int:
        conditions = self._conditions(filters or {})
        return int(session.scalar(select(func.count()).select_from(self.table).where(*conditions)) or 0)

    def list(
        self,
        session: Session,
        *,
        filters: Mapping[str, Any] | None = None,
        search: str | None = None,
        search_fields: Sequence[str] = (),
        limit: int = 50,
        offset: int = 0,
        order_by: str | None = None,
        descending: bool = False,
    ) -> list[Mapping[str, Any]]:
        conditions = self._conditions(filters or {})
        if search and search_fields:
            conditions.append(
                or_(
                    *(self.table.c[name].like(f"%{search}%") for name in search_fields)
                )
            )
        statement: Select[Any] = select(self.table).where(*conditions)
        if order_by is not None:
            column = self.table.c[order_by]
            statement = statement.order_by(column.desc() if descending else column.asc())
        statement = statement.limit(limit).offset(offset)
        return list(session.execute(statement).mappings().all())

    def update(
        self,
        session: Session,
        key: str,
        value: Any,
        values: Mapping[str, Any],
    ) -> bool:
        if not values:
            return self.get(session, key, value) is not None
        result = session.execute(
            update(self.table)
            .where(self.table.c[key] == value)
            .values(**dict(values))
        )
        return result.rowcount > 0

    def _conditions(self, filters: Mapping[str, Any]) -> list[ColumnElement[bool]]:
        conditions = []
        for name, value in filters.items():
            if name not in self.table.c:
                raise ValueError(f"El campo de filtro '{name}' no existe.")
            if isinstance(value, tuple) and len(value) == 2:
                conditions.append(self.table.c[name].between(value[0], value[1]))
            elif isinstance(value, (list, set, frozenset)):
                conditions.append(self.table.c[name].in_(value))
            else:
                conditions.append(self.table.c[name] == value)
        return conditions
