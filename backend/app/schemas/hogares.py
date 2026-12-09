from typing import Literal

from pydantic import Field, model_validator

from app.schemas.common import InputModel


class HogarCreate(InputModel):
    id_hogar: str = Field(min_length=1, max_length=12)
    id_inmueble: str = Field(min_length=1, max_length=12)
    num_personas: int = Field(ge=0, le=255)
    menores_5: int = Field(default=0, ge=0, le=255)
    adultos_mayores: int = Field(default=0, ge=0, le=255)
    personas_discapacidad: int = Field(default=0, ge=0, le=255)
    jefe_hogar_sexo: Literal["F", "M"] | None = None
    jefe_hogar_rango_edad: Literal["18-28", "29-45", "46-60", "60+"] | None = None
    grupo_sisben: Literal["A", "B", "C", "D", "Sin encuesta"] = "Sin encuesta"
    tenencia: Literal["Propia", "Arriendo", "Posesión sin título", "Familiar/cedida"] | None = None
    canal_contacto_preferido: Literal["WhatsApp", "Llamada", "SMS", "Visita presencial"] | None = None
    telefono_enmascarado: str | None = Field(default=None, max_length=20)
    acepta_notificaciones: bool = False

    @model_validator(mode="after")
    def household_counts_fit(self):
        for field in ("menores_5", "adultos_mayores", "personas_discapacidad"):
            if getattr(self, field) > self.num_personas:
                raise ValueError(f"{field} no puede superar num_personas.")
        return self


class HogarUpdate(InputModel):
    id_inmueble: str | None = Field(default=None, min_length=1, max_length=12)
    num_personas: int | None = Field(default=None, ge=0, le=255)
    menores_5: int | None = Field(default=None, ge=0, le=255)
    adultos_mayores: int | None = Field(default=None, ge=0, le=255)
    personas_discapacidad: int | None = Field(default=None, ge=0, le=255)
    jefe_hogar_sexo: Literal["F", "M"] | None = None
    jefe_hogar_rango_edad: Literal["18-28", "29-45", "46-60", "60+"] | None = None
    grupo_sisben: Literal["A", "B", "C", "D", "Sin encuesta"] | None = None
    tenencia: Literal["Propia", "Arriendo", "Posesión sin título", "Familiar/cedida"] | None = None
    canal_contacto_preferido: Literal["WhatsApp", "Llamada", "SMS", "Visita presencial"] | None = None
    telefono_enmascarado: str | None = Field(default=None, max_length=20)
    acepta_notificaciones: bool | None = None

    @model_validator(mode="after")
    def required_values_cannot_be_null(self):
        nullable = {
            "jefe_hogar_sexo",
            "jefe_hogar_rango_edad",
            "tenencia",
            "canal_contacto_preferido",
            "telefono_enmascarado",
        }
        for field in self.model_fields_set - nullable:
            if getattr(self, field) is None:
                raise ValueError(f"{field} no admite null.")
        if self.num_personas is not None:
            for field in ("menores_5", "adultos_mayores", "personas_discapacidad"):
                value = getattr(self, field)
                if value is not None and value > self.num_personas:
                    raise ValueError(f"{field} no puede superar num_personas.")
        return self
