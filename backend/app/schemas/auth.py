from pydantic import Field, SecretStr, model_validator

from app.schemas.common import InputModel


class LoginInput(InputModel):
    usuario: str = Field(min_length=1, max_length=50)
    contrasena: SecretStr = Field(min_length=1, max_length=72)

    @model_validator(mode="after")
    def password_fits_bcrypt(self):
        if len(self.contrasena.get_secret_value().encode("utf-8")) > 72:
            raise ValueError("La contraseña no puede superar 72 bytes en UTF-8.")
        return self
