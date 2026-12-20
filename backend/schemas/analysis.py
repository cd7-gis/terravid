from datetime import date, timedelta
from typing import Any

from pydantic import BaseModel, Field, model_validator


class AnalysisRequest(BaseModel):
    parcela_id: str = Field(min_length=1, max_length=120)
    geometria: dict[str, Any]
    cultivo: str | None = Field(default=None, max_length=120)
    parcel_version_id: str | None = Field(default=None, min_length=16, max_length=128)
    fecha_inicio: date | None = None
    fecha_fin: date | None = None

    @model_validator(mode="after")
    def valid_period(self):
        if self.fecha_inicio and self.fecha_fin and self.fecha_inicio > self.fecha_fin:
            raise ValueError("fecha_inicio no puede ser posterior a fecha_fin")
        if self.fecha_fin is None:
            object.__setattr__(self, "fecha_fin", date.today())
        if self.fecha_inicio is None:
            object.__setattr__(self, "fecha_inicio", self.fecha_fin - timedelta(days=730))
        return self


class AnalysisResponse(BaseModel):
    parcela_id: str
    area_hectareas: float
    fecha_ultima_observacion: str | None
    porcentaje_pixeles_validos: float | None
    pixeles_validos_en_parcela: int | None = None
    resolucion_efectiva_m: int | dict[str, int] | None = None
    resolucion_adecuada: bool | None = None
    calidad_datos: str
    ndvi_medio: float | None = None
    gndvi_medio: float | None = None
    ndre_medio: float | None = None
    evi_medio: float | None = None
    vci_medio: float | None = None
    anomalia_ndvi_porcentaje: float | None = None
    precipitacion_30_dias: float | None = None
    precipitacion_60_dias: float | None = None
    precipitacion_90_dias: float | None = None
    respaldo_radar: bool = False
    indicadores_radar: dict[str, Any] | None = None
    fuentes: list[dict[str, Any]]
    limitaciones: list[str]
    parametros_analisis: dict[str, Any]
    territorial_context: dict[str, Any] | None = None
