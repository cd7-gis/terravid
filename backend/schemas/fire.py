from datetime import date
from typing import Any

from pydantic import BaseModel, Field, model_validator


class FireAnalysisRequest(BaseModel):
    parcela_id: str = Field(min_length=1, max_length=120)
    geometria: dict[str, Any]
    parcel_version_id: str | None = Field(default=None, min_length=16, max_length=128)
    fecha_pre_inicio: date
    fecha_pre_fin: date
    fecha_post_inicio: date
    fecha_post_fin: date

    @model_validator(mode="after")
    def validate_periods(self):
        if self.fecha_pre_inicio > self.fecha_pre_fin or self.fecha_post_inicio > self.fecha_post_fin:
            raise ValueError("Cada periodo debe tener fecha inicial anterior o igual a la fecha final.")
        if self.fecha_pre_fin >= self.fecha_post_inicio:
            raise ValueError("El periodo pre debe terminar antes del periodo post.")
        return self
