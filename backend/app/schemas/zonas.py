from typing import Literal

from pydantic import Field, model_validator

from app.schemas.common import InputModel


class ZonaCreate(InputModel):
    id_zona: str = Field(min_length=1, max_length=10)
    nombre_zona: str = Field(min_length=1, max_length=100)
    tipo_amenaza: Literal["inundacion", "deslizamiento", "incendio_forestal"]
    fuente: str = Field(min_length=1, max_length=60)
    localidad: str = Field(min_length=1, max_length=50)
    barrios: str = Field(min_length=1, max_length=150)
    umbral_lluvia_mm_h: int | None = Field(default=None, ge=0, le=32767)


class ZonaUpdate(InputModel):
    nombre_zona: str | None = Field(default=None, min_length=1, max_length=100)
    tipo_amenaza: Literal["inundacion", "deslizamiento", "incendio_forestal"] | None = None
    fuente: str | None = Field(default=None, min_length=1, max_length=60)
    localidad: str | None = Field(default=None, min_length=1, max_length=50)
    barrios: str | None = Field(default=None, min_length=1, max_length=150)
    umbral_lluvia_mm_h: int | None = Field(default=None, ge=0, le=32767)

    @model_validator(mode="after")
    def required_values_cannot_be_null(self):
        for field in self.model_fields_set - {"umbral_lluvia_mm_h"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} no admite null.")
        return self
