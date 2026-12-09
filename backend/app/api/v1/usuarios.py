from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.core.security import hash_password
from app.database.connection import get_db
from app.repositories.base import TableRepository
from app.schemas.common import success
from app.schemas.usuarios import UsuarioCreate, UsuarioUpdate


router = APIRouter(prefix="/usuarios", tags=["usuarios"])
office_user = require_roles("oficina")


@router.get("")
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    q: str | None = Query(default=None, max_length=50),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    users = tables["usuarios"]
    repo = TableRepository(users)
    rows = repo.list(
        session,
        search=q,
        search_fields=("usuario", "nombre"),
        limit=page_size,
        offset=(page - 1) * page_size,
        order_by="id_usuario",
    )
    data = [
        {
            "id_usuario": row["id_usuario"],
            "nombre": row["nombre"],
            "usuario": row["usuario"],
            "rol": row["rol"],
            "activo": bool(row["activo"]),
            "creado_en": row["creado_en"],
        }
        for row in rows
    ]
    return success(
        data,
        meta={"page": page, "page_size": page_size, "total": repo.count(session)},
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UsuarioCreate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    users = tables["usuarios"]
    existing = session.execute(
        select(users.c.id_usuario).where(users.c.usuario == payload.usuario)
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Ese nombre de usuario ya existe.")
    result = session.execute(
        insert(users).values(
            nombre=payload.nombre,
            usuario=payload.usuario,
            contrasena_hash=hash_password(payload.contrasena.get_secret_value()),
            rol=payload.rol,
        )
    )
    session.commit()
    return success({"id_usuario": result.inserted_primary_key[0]})


@router.patch("/{user_id}")
def update_user(
    user_id: int,
    payload: UsuarioUpdate,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    current_user: dict = Depends(office_user),
) -> dict:
    users = tables["usuarios"]
    current = session.execute(
        select(users).where(users.c.id_usuario == user_id)
    ).mappings().one_or_none()
    if current is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Debes enviar al menos un campo.")
    if "contrasena" in changes:
        changes["contrasena_hash"] = hash_password(
            changes.pop("contrasena").get_secret_value()
        )
    if user_id == current_user["id_usuario"] and (
        changes.get("activo") is False or changes.get("rol") == "campo"
    ):
        raise HTTPException(status_code=409, detail="No puedes desactivar ni quitarte tu propio rol de oficina.")

    removes_office = (
        current["rol"] == "oficina"
        and current["activo"]
        and (changes.get("rol", current["rol"]) != "oficina" or changes.get("activo") is False)
    )
    if removes_office:
        active_office = session.scalar(
            select(func.count()).select_from(users).where(
                users.c.rol == "oficina", users.c.activo.is_(True)
            )
        )
        if active_office <= 1:
            raise HTTPException(status_code=409, detail="Debe quedar al menos un usuario de oficina activo.")

    session.execute(
        users.update().where(users.c.id_usuario == user_id).values(**changes)
    )
    session.commit()
    return success({"id_usuario": user_id, "actualizado": True})
