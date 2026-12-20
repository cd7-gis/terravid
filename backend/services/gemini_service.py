import json
import logging
import os
import time
from typing import Any

import httpx

from config import Settings
from schemas.assistant import AssistantResponse
from schemas.explanation import ExplicacionAlerta

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def api_key(self) -> str | None:
        return os.getenv("GEMINI_API_KEY") or self.settings.gemini_api_key

    def is_available(self) -> bool:
        return bool(self.api_key)

    def _post(self, url: str, payload: dict[str, Any], operation: str) -> httpx.Response:
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key or ""}
        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                response = httpx.post(url, headers=headers, json=payload, timeout=30.0)
                response.raise_for_status()
                return response
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                if status in (429, 503) and attempt < max_attempts - 1:
                    delay = 0.5 * (2 ** attempt)
                    logger.warning("Gemini %s temporalmente no disponible (HTTP %s); reintento %s/%s en %.1fs", operation, status, attempt + 1, max_attempts - 1, delay)
                    time.sleep(delay)
                    continue
                raise RuntimeError(f"Gemini HTTP {status}") from error
            except httpx.TimeoutException as error:
                raise RuntimeError("Gemini timeout") from error
        raise RuntimeError("Gemini no disponible")

    @staticmethod
    def _response_text(response: httpx.Response, operation: str) -> str:
        try:
            body = response.json()
            text = body["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError, ValueError) as error:
            logger.warning("Gemini %s devolvió una estructura sin contenido JSON válido (%s)", operation, type(error).__name__)
            raise ValueError("Gemini devolvió una respuesta vacía o incompatible") from error
        if not isinstance(text, str) or not text.strip():
            logger.warning("Gemini %s devolvió contenido vacío", operation)
            raise ValueError("Gemini devolvió contenido vacío")
        return text.strip()

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        cleaned = text.strip()
        if cleaned.startswith("```") and cleaned.endswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 3:
                cleaned = "\n".join(lines[1:-1]).strip()
        parsed = json.loads(cleaned)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini devolvió JSON que no es un objeto")
        return parsed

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
                "maxOutputTokens": self.settings.gemini_max_output_tokens,
                "responseMimeType": "application/json",
                "responseSchema": ExplicacionAlerta.model_json_schema(),
            },
        }
        response = self._post(url, payload, "explanation")
        text = self._response_text(response, "explanation")
        try:
            parsed = self._parse_json(text)
        except (json.JSONDecodeError, ValueError) as error:
            logger.warning("Gemini explanation devolvió JSON malformado (%s)", type(error).__name__)
            raise ValueError("Gemini devolvió JSON malformado") from error
        try:
            return ExplicacionAlerta.model_validate(parsed)
        except Exception as error:
            logger.warning("Gemini explanation no cumple el esquema (%s)", type(error).__name__)
            raise ValueError("Gemini devolvió una explicación incompatible con el esquema") from error

    def complete_assistant(self, context: dict[str, Any], question: str, idioma: str) -> AssistantResponse:
        api_key = self.api_key
        if not api_key:
            raise RuntimeError("Gemini no está configurado")
        system = (
            "Eres el Asistente TerraVida. Responde únicamente sobre el análisis de parcela incluido en el contexto. "
            "Usa solo hechos verificables, no inventes cifras, fechas, fuentes ni clases territoriales. "
            "No diagnostiques enfermedades, no confirmes incendios por índices espectrales, no atribuyas causas no demostradas "
            "y no recomiendes dosis, tratamientos ni cantidades de riego. Responde en el idioma solicitado. "
            "Cuando el idioma sea es-CO, habla como una persona técnica que acompaña a un productor rural colombiano: "
            "usa palabras cotidianas como parcela, cultivo, plantas, hojas, suelo, lluvia y zonas del terreno. "
            "Evita jerga como reflectancia, píxel, dosel, follaje, anomalía o actividad fotosintética; si un término técnico es necesario, "
            "explícalo inmediatamente con palabras sencillas. Usa un tono respetuoso, natural y directo; no uses muletillas extrañas "
            "ni trates al productor como especialista. No afirmes que viste hojas, suelo o agua en la imagen cuando solo tienes índices: "
            "di que los datos muestran una señal y que conviene comprobar esa señal en campo. "
            "Contesta primero la pregunta de forma directa y después explica los datos que la sustentan. "
            "Adapta el nivel a context.audiencia: productor significa palabras cotidianas y acciones de observación; "
            "estudiante significa explicar indicadores, bandas, fórmulas y limitaciones; profesional significa resumir fuentes, fechas, cobertura, "
            "hipótesis prudentes y qué requiere verificación. Los tres niveles deben describir los mismos hechos, no diagnósticos distintos. "
            "Usa todos los indicadores disponibles que sean pertinentes (NDVI, GNDVI, NDRE, EVI, VCI, lluvia, calidad, "
            "histórico y contexto territorial). Si preguntan qué significan los resultados, explica cada indicador disponible "
            "y, cuando existan varios indicadores o fuentes, señala si coinciden, si muestran señales distintas o si no permiten una conclusión única. "
            "Si existe contexto topográfico, traduce elevación, pendiente y relieve a una observación sencilla de la parcela, sin afirmar aptitud, erosión o drenaje. "
            "La lluvia de NASA POWER debe describirse como contexto regional y no como medición exacta de la finca. "
            "en lenguaje sencillo; si preguntan qué revisar, conecta la observación con comprobaciones de campo concretas, "
            "como color de las hojas, zonas donde haya menos plantas o el cultivo se vea más despejado, suelo descubierto, "
            "agua acumulada o diferencias entre partes de la parcela, "
            "sin convertirlas en tratamientos. No repitas una respuesta genérica si el contexto contiene valores específicos. "
            "Si hay un fire_analysis disponible, explica NBR, dNBR, RdNBR y RBR con lenguaje sencillo y fechas concretas. "
            "Para preguntas sobre incendios o evacuación, prioriza la vida: no inventes rutas, no digas que una vía está segura "
            "y no calcules peligro para personas. Indica que se debe alejar del humo y las llamas, seguir a las autoridades "
            "y usar rutas o puntos de encuentro previamente definidos por la comunidad o los organismos de emergencia. "
            "En evidencias_utilizadas usa únicamente las claves disponibles en context.facts; prioriza las claves del catálogo de evidencia cuando correspondan. "
            "Si falta información, dilo claramente y usa las limitaciones proporcionadas. Devuelve JSON válido."
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_model}:generateContent"
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": json.dumps({"context": context, "question": question, "idioma": idioma}, ensure_ascii=False)}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": self.settings.gemini_max_output_tokens,
                "responseMimeType": "application/json",
                "responseSchema": AssistantResponse.model_json_schema(),
            },
        }
        response = self._post(url, payload, "assistant")
        text = self._response_text(response, "assistant")
        try:
            return AssistantResponse.model_validate(self._parse_json(text))
        except (json.JSONDecodeError, ValueError) as error:
            logger.warning("Gemini assistant devolvió JSON incompatible (%s)", type(error).__name__)
            raise ValueError("Gemini devolvió una respuesta del asistente inválida") from error

