import re
from datetime import date
from typing import Any

from pydantic import ValidationError

from schemas.explanation import ExplicacionAlerta


NUMBER_RE = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:[.,]\d+)?")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
PROHIBITED = ("tiene una enfermedad", "está enfermo", "padece", "tiene hongo", "tiene plaga",
              "tiene virus", "la causa es", "esto se debe a", "va a morir", "se va a perder la cosecha",
              "aplique " , "necesita ")


def _numbers(value: Any) -> set[str]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return {str(value), f"{value:g}", f"{value:.2f}", f"{value:.1f}"}
    if isinstance(value, dict):
        output = set()
        for item in value.values():
            output |= _numbers(item)
        return output
    if isinstance(value, list):
        output = set()
        for item in value:
            output |= _numbers(item)
        return output
    return set()


def validate_explanation(payload: dict[str, Any], facts: dict[str, Any], priority: str, idioma: str) -> ExplicacionAlerta:
    try:
        explanation = ExplicacionAlerta.model_validate(payload)
    except ValidationError as error:
        raise ValueError("esquema inválido") from error
    text = " ".join([explanation.accion_recomendada, *explanation.factores_explicados]).lower()
    if any(phrase in text for phrase in PROHIBITED):
        raise ValueError("contiene una afirmación o recomendación prohibida")
    valid_facts = set(facts)
    if any(reference not in valid_facts for reference in explanation.referencias_hechos):
        raise ValueError("referencia de hecho inexistente")
    allowed_numbers = {number.replace(",", ".") for number in _numbers(facts)}
    for number in NUMBER_RE.findall(text):
        normalized = number.replace(",", ".")
        if normalized not in allowed_numbers:
            raise ValueError(f"cifra no respaldada: {number}")
    dates = DATE_RE.findall(text)
    known_dates = {str(value) for value in facts.values() if isinstance(value, (date, str))}
    if any(found not in known_dates for found in dates):
        raise ValueError("fecha no respaldada")
    no_optical_evidence = (facts.get("H11") == "insuficiente" or
                           (isinstance(facts.get("H5"), (int, float)) and facts["H5"] < 20) or
                           facts.get("H1") is None)
    if priority == "sin_datos" and no_optical_evidence and "no hay evidencia suficiente" not in text and "datos suficientes" not in text:
        raise ValueError("no comunica falta de evidencia con prioridad sin_datos")
    if priority == "baja" and "urgente" in text:
        raise ValueError("acción urgente incompatible con prioridad baja")
    if idioma == "en":
        if not any(word in text for word in ("the", "your", "data", "inspect", "enough")):
            raise ValueError("idioma no coincide")
    elif idioma == "es-CO":
        if not any(word in text for word in ("parcela", "datos", "revisa", "evidencia", "suficiente", "cultivo")):
            raise ValueError("idioma no coincide")
    return explanation
