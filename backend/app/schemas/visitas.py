from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.common import InputModel
from app.schemas.inmuebles import EstadoEstructural, Material


class VisitaCreate(InputModel):
    id_inmueble: str = Field(min_length=1, max_length=12)
    id_usuario: int = Field(gt=0)
    id_alerta: int | None = Field(default=None, gt=0)
    motivo: str = Field(min_length=1, max_length=255)
    fecha_limite: date | None = None


class HogarVisitaUpdate(InputModel):
    id_hogar: str = Field(min_length=1, max_length=12)
    num_personas: int | None = Field(default=None, ge=0, le=255)
    menores_5: int | None = Field(default=None, ge=0, le=255)
    adultos_mayores: int | None = Field(default=None, ge=0, le=255)
    personas_discapacidad: int | None = Field(default=None, ge=0, le=255)
    acepta_notificaciones: bool | None = None

    @model_validator(mode="after")
    def required_values_cannot_be_null(self):
        for field in self.model_fields_set - {"acepta_notificaciones"}:
            if field != "id_hogar" and getattr(self, field) is None:
                raise ValueError(f"{field} no admite null.")
        return self


class VisitaUpdate(InputModel):
    estado_visita: Literal["en_proceso", "completada"]
    material_predominante: Material | None = None
    estado_estructural: EstadoEstructural | None = None
    tiene_alcantarillado: bool | None = None
    hogares: list[HogarVisitaUpdate] = Field(default_factory=list, max_length=255)
