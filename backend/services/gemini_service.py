import json
import os
from typing import Any

import httpx

from config import Settings
from schemas.explanation import ExplicacionAlerta


class GeminiService:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def api_key(self) -> str | None:
        return os.getenv("GEMINI_API_KEY") or self.settings.gemini_api_key

    def is_available(self) -> bool:
        return bool(self.api_key)

    def complete(self, contexto_hechos: dict[str, Any], idioma: str, strict: bool = False) -> ExplicacionAlerta:
        api_key = self.api_key
        if not api_key:
            raise RuntimeError("Gemini no está configurado")
        system = (
            "Eres un asistente agronómico. Usa únicamente los valores de contexto. "
            "No inventes cifras, fechas ni fuentes. No diagnostiques enfermedades y "
            "no recomiendes cantidades exactas de riego. Responde en el idioma solicitado."
        )
        if strict:
            system += " Responde exclusivamente con JSON válido conforme al esquema y referencias de hechos existentes."
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps({"contexto_hechos": contexto_hechos, "idioma": idioma}, ensure_ascii=False)}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": self.settings.mistral_max_output_tokens,
                "responseMimeType": "application/json",
                "responseSchema": ExplicacionAlerta.model_json_schema(),
            },
        }
        try:
            response = httpx.post(url, headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                                  json=payload, timeout=30.0)
            response.raise_for_status()
            body = response.json()
            text = body["candidates"][0]["content"]["parts"][0]["text"]
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError as error:
                raise ValueError("Gemini devolvió JSON malformado") from error
            try:
                return ExplicacionAlerta.model_validate(parsed)
            except Exception as error:
                raise ValueError("Gemini devolvió una explicación incompatible con el esquema") from error
        except httpx.HTTPStatusError as error:
            raise RuntimeError(f"Gemini HTTP {error.response.status_code}") from error
        except httpx.TimeoutException as error:
            raise RuntimeError("Gemini timeout") from error

