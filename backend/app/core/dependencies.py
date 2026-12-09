from collections.abc import Callable, Mapping
from typing import Any

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.connection import get_db


def get_tables(request: Request) -> dict[str, Any]:
    tables = getattr(request.app.state, "tables", None)
    if tables is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El esquema de la base de datos no está disponible.",
        )
    return tables


def get_current_user(
    request: Request,
    session: Session = Depends(get_db),
    tables: dict[str, Any] = Depends(get_tables),
) -> Mapping[str, Any]:
    token = request.cookies.get("access_token")
    authorization = request.headers.get("Authorization", "")
    if authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticación requerida.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(token)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    users = tables["usuarios"]
    user = session.execute(
        select(
            users.c.id_usuario,
            users.c.nombre,
            users.c.usuario,
            users.c.rol,
            users.c.activo,
        ).where(users.c.id_usuario == int(payload["sub"]))
    ).mappings().one_or_none()
    if user is None or not user["activo"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La cuenta no existe o está inactiva.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_roles(*roles: str) -> Callable[..., Mapping[str, Any]]:
    def role_dependency(
        user: Mapping[str, Any] = Depends(get_current_user),
    ) -> Mapping[str, Any]:
        if user["rol"] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para esta operación.",
            )
        return user

    return role_dependency
