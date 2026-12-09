from typing import Literal

from pydantic import Field, SecretStr, model_validator

from app.schemas.common import InputModel


class UsuarioCreate(InputModel):
    nombre: str = Field(min_length=1, max_length=100)
    usuario: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9._-]+$")
    contrasena: SecretStr = Field(min_length=12, max_length=72)
    rol: Literal["oficina", "campo"]

    @model_validator(mode="after")
    def password_fits_bcrypt(self):
        if len(self.contrasena.get_secret_value().encode("utf-8")) > 72:
            raise ValueError("La contraseña no puede superar 72 bytes en UTF-8.")
        return self


class UsuarioUpdate(InputModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    rol: Literal["oficina", "campo"] | None = None
    activo: bool | None = None
    contrasena: SecretStr | None = Field(default=None, min_length=12, max_length=72)

    @model_validator(mode="after")
    def required_values_cannot_be_null(self):
        for field in self.model_fields_set - {"contrasena"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} no admite null.")
        if self.contrasena is not None and len(
            self.contrasena.get_secret_value().encode("utf-8")
        ) > 72:
            raise ValueError("La contraseña no puede superar 72 bytes en UTF-8.")
        return self
