from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.common import InputModel


Amenaza = Literal["inundacion", "deslizamiento", "incendio_forestal"]
NivelAmenaza = Literal["alta", "media", "baja"]
Uso = Literal["Residencial", "Mixto", "Comercial"]
Ocupacion = Literal["Formal", "Informal"]
Material = Literal[
    "Bloque/concreto",
    "Bahareque",
    "Madera",
    "Materiales recuperados",
    "Mixto",
]
EstadoEstructural = Literal["Bueno", "Regular", "Malo"]


class InmuebleCreate(InputModel):
    id_inmueble: str = Field(min_length=1, max_length=12)
    codigo_predial: str | None = Field(default=None, max_length=30)
    direccion_aprox: str = Field(min_length=1, max_length=100)
    barrio: str = Field(min_length=1, max_length=60)
    localidad: str = Field(min_length=1, max_length=50)
    latitud: float = Field(ge=-90, le=90)
    longitud: float = Field(ge=-180, le=180)
    id_zona: str = Field(min_length=1, max_length=10)
    tipo_amenaza: Amenaza
    fuente_amenaza: str = Field(min_length=1, max_length=60)
    nivel_amenaza: NivelAmenaza
    uso: Uso
    tipo_ocupacion: Ocupacion
    distancia_cauce_m: int | None = Field(default=None, ge=0, le=32767)
    distancia_vegetacion_m: int | None = Field(default=None, ge=0, le=32767)
    pendiente_terreno_pct: float | None = Field(default=None, ge=0, le=999.99)
    estrato: int | None = Field(default=None, ge=0, le=255)
    material_predominante: Material | None = None
    num_pisos: int | None = Field(default=None, ge=0, le=255)
    anio_construccion_aprox: int | None = Field(default=None, ge=0, le=32767)
    estado_estructural: EstadoEstructural | None = None
    area_construida_m2: int | None = Field(default=None, ge=0, le=32767)
    tiene_alcantarillado: bool | None = None
    tiene_muro_contencion: bool | None = None
    eventos_previos: int = Field(default=0, ge=0, le=255)
    fecha_ultimo_evento: date | None = None
    num_hogares: int = Field(default=0, ge=0, le=255)
    num_personas: int = Field(default=0, ge=0, le=65535)
    menores_5: int = Field(default=0, ge=0, le=65535)
    adultos_mayores: int = Field(default=0, ge=0, le=65535)
    personas_discapacidad: int = Field(default=0, ge=0, le=65535)
    avaluo_catastral_cop: int | None = Field(default=None, ge=0)
    fecha_ultima_visita: date | None = None

    @model_validator(mode="after")
    def household_counts_fit(self):
        for field in ("menores_5", "adultos_mayores", "personas_discapacidad"):
            if getattr(self, field) > self.num_personas:
                raise ValueError(f"{field} no puede superar num_personas.")
        return self


class InmuebleUpdate(InputModel):
    codigo_predial: str | None = Field(default=None, max_length=30)
    direccion_aprox: str | None = Field(default=None, min_length=1, max_length=100)
    barrio: str | None = Field(default=None, min_length=1, max_length=60)
    localidad: str | None = Field(default=None, min_length=1, max_length=50)
    latitud: float | None = Field(default=None, ge=-90, le=90)
    longitud: float | None = Field(default=None, ge=-180, le=180)
    id_zona: str | None = Field(default=None, min_length=1, max_length=10)
    tipo_amenaza: Amenaza | None = None
    fuente_amenaza: str | None = Field(default=None, min_length=1, max_length=60)
    nivel_amenaza: NivelAmenaza | None = None
    uso: Uso | None = None
    tipo_ocupacion: Ocupacion | None = None
    distancia_cauce_m: int | None = Field(default=None, ge=0, le=32767)
    distancia_vegetacion_m: int | None = Field(default=None, ge=0, le=32767)
    pendiente_terreno_pct: float | None = Field(default=None, ge=0, le=999.99)
    estrato: int | None = Field(default=None, ge=0, le=255)
    material_predominante: Material | None = None
    num_pisos: int | None = Field(default=None, ge=0, le=255)
    anio_construccion_aprox: int | None = Field(default=None, ge=0, le=32767)
    estado_estructural: EstadoEstructural | None = None
    area_construida_m2: int | None = Field(default=None, ge=0, le=32767)
    tiene_alcantarillado: bool | None = None
    tiene_muro_contencion: bool | None = None
    eventos_previos: int | None = Field(default=None, ge=0, le=255)
    fecha_ultimo_evento: date | None = None
    num_hogares: int | None = Field(default=None, ge=0, le=255)
    num_personas: int | None = Field(default=None, ge=0, le=65535)
    menores_5: int | None = Field(default=None, ge=0, le=65535)
    adultos_mayores: int | None = Field(default=None, ge=0, le=65535)
    personas_discapacidad: int | None = Field(default=None, ge=0, le=65535)
    avaluo_catastral_cop: int | None = Field(default=None, ge=0)
    fecha_ultima_visita: date | None = None

    @model_validator(mode="after")
    def required_values_cannot_be_null(self):
        nullable = {
            "codigo_predial",
            "distancia_cauce_m",
            "distancia_vegetacion_m",
            "pendiente_terreno_pct",
            "estrato",
            "material_predominante",
            "num_pisos",
            "anio_construccion_aprox",
            "estado_estructural",
            "area_construida_m2",
            "tiene_alcantarillado",
            "tiene_muro_contencion",
            "fecha_ultimo_evento",
            "avaluo_catastral_cop",
            "fecha_ultima_visita",
        }
        for field in self.model_fields_set - nullable:
            if getattr(self, field) is None:
                raise ValueError(f"{field} no admite null.")
        counts = [
            getattr(self, field)
            for field in ("num_personas", "menores_5", "adultos_mayores", "personas_discapacidad")
        ]
        if all(value is not None for value in counts):
            people, *groups = counts
            if any(group > people for group in groups):
                raise ValueError("Los conteos de población vulnerable no pueden superar num_personas.")
        return self
