from getpass import getpass

from sqlalchemy import func, insert, select

from app.core.security import hash_password
from app.database.connection import SessionLocal, engine
from app.models import reflect_existing_schema


def main() -> None:
    tables = reflect_existing_schema(engine)
    users = tables["usuarios"]
    with SessionLocal() as session:
        existing = session.scalar(select(func.count()).select_from(users))
        if existing:
            raise SystemExit(
                "Ya existe al menos un usuario. Usa POST /api/usuarios con un usuario de oficina."
            )
        nombre = input("Nombre del usuario de oficina: ").strip()
        usuario = input("Nombre de usuario (letras, números, punto, guion o guion bajo): ").strip()
        password = getpass("Contraseña (mínimo 12 caracteres): ")
        confirmation = getpass("Confirma la contraseña: ")
        if password != confirmation:
            raise SystemExit("Las contraseñas no coinciden.")
        password_hash = hash_password(password)
        result = session.execute(
            insert(users).values(
                nombre=nombre,
                usuario=usuario,
                contrasena_hash=password_hash,
                rol="oficina",
                activo=True,
            )
        )
        session.commit()
        print(f"Usuario de oficina creado con id {result.inserted_primary_key[0]}.")


if __name__ == "__main__":
    main()
