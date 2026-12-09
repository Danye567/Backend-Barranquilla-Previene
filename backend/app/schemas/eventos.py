from datetime import date

from pydantic import Field, model_validator

from app.schemas.common import InputModel


class EventoCreate(InputModel):
    id_evento: str = Field(min_length=1, max_length=12)
    fecha: date
    tipo_evento: str = Field(min_length=1, max_length=60)
    id_zona: str = Field(min_length=1, max_length=10)
    barrio: str = Field(min_length=1, max_length=60)
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    lluvia_mm_24h: float | None = Field(default=None, ge=0, le=9999.99)
    viviendas_afectadas: int = Field(default=0, ge=0, le=32767)
    viviendas_destruidas: int = Field(default=0, ge=0, le=32767)
    personas_afectadas: int = Field(default=0, ge=0, le=32767)
    personas_heridas: int = Field(default=0, ge=0, le=32767)
    atendido_por: str | None = Field(default=None, max_length=60)


class EventoUpdate(InputModel):
    fecha: date | None = None
    tipo_evento: str | None = Field(default=None, min_length=1, max_length=60)
    id_zona: str | None = Field(default=None, min_length=1, max_length=10)
    barrio: str | None = Field(default=None, min_length=1, max_length=60)
    latitud: float | None = Field(default=None, ge=-90, le=90)
    longitud: float | None = Field(default=None, ge=-180, le=180)
    lluvia_mm_24h: float | None = Field(default=None, ge=0, le=9999.99)
    viviendas_afectadas: int | None = Field(default=None, ge=0, le=32767)
    viviendas_destruidas: int | None = Field(default=None, ge=0, le=32767)
    personas_afectadas: int | None = Field(default=None, ge=0, le=32767)
    personas_heridas: int | None = Field(default=None, ge=0, le=32767)
    atendido_por: str | None = Field(default=None, max_length=60)

    @model_validator(mode="after")
    def required_values_cannot_be_null(self):
        for field in self.model_fields_set - {"lluvia_mm_24h", "atendido_por"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} no admite null.")
        return self
