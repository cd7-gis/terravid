from typing import Literal

from pydantic import BaseModel, Field


class AssistantQuestionRequest(BaseModel):
    pregunta: str = Field(min_length=1, max_length=500)
    idioma: Literal["es-CO", "en"] = "es-CO"
    audiencia: Literal["productor", "estudiante", "profesional"] = "productor"
    fire_analysis_id: str | None = Field(default=None, min_length=16, max_length=128)


class AssistantResponse(BaseModel):
    respuesta: str = Field(min_length=1, max_length=1200)
    evidencias_utilizadas: list[str] = Field(default_factory=list, max_length=8)
    que_observar_en_campo: list[str] = Field(default_factory=list, max_length=5)
    limitaciones: list[str] = Field(default_factory=list, max_length=6)
    que_no_puede_concluir: list[str] = Field(default_factory=list, max_length=6)
