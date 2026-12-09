from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.dependencies import get_current_user, get_tables
from app.core.security import create_access_token, verify_password
from app.database.connection import get_db
from app.schemas.auth import LoginInput
from app.schemas.common import success


router = APIRouter(tags=["autenticación"])


@router.post("/login")
def login(
    payload: LoginInput,
    response: Response,
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
) -> dict:
    users = tables["usuarios"]
    user = session.execute(
        select(users).where(users.c.usuario == payload.usuario)
    ).mappings().one_or_none()
    password = payload.contrasena.get_secret_value()
    if user is None or not user["activo"] or not verify_password(
        password, user["contrasena_hash"]
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user["id_usuario"], user["rol"])
    response.set_cookie(
        key="access_token",
        value=token,
        max_age=settings.jwt_expira_minutos * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/api",
    )
    return success(
        {
            "id_usuario": user["id_usuario"],
            "nombre": user["nombre"],
            "usuario": user["usuario"],
            "rol": user["rol"],
        }
    )


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(
        key="access_token",
        path="/api",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )
    return success({"sesion_cerrada": True})


@router.get("/sesion")
def session_info(user: dict = Depends(get_current_user)) -> dict:
    return success(
        {
            "id_usuario": user["id_usuario"],
            "nombre": user["nombre"],
            "usuario": user["usuario"],
            "rol": user["rol"],
        }
    )
