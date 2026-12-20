from typing import Annotated, Literal

from pydantic import BaseModel, Field


class ExplicacionAlerta(BaseModel):
    accion_recomendada: str = Field(max_length=280)
    factores_explicados: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=3)
    nivel_confianza: Literal["alta", "media", "baja"]
    necesita_inspeccion: bool
    referencias_hechos: list[str] = Field(default_factory=list)

    @classmethod
    def validate_factors(cls, values):
        return values
