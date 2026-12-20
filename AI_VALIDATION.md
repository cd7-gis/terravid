# Validación de IA

Gemini Flash-Lite (`gemini-flash-lite-latest`) es el proveedor principal de explicaciones, mediante `httpx` y el endpoint REST nativo `v1beta/...:generateContent` de Google. La clave de Google AI Studio puede tener formato `AQ.` y se envía mediante el header `x-goog-api-key`, no en la URL ni en el endpoint compatible con OpenAI. Gemini recibe únicamente los hechos calculados y una respuesta JSON restringida por el esquema de `ExplicacionAlerta`.

Mistral es un fallback opcional (`MISTRAL_ENABLED=true`). Si Gemini falla, se intenta Mistral una vez; si no está habilitado, falla o la respuesta no supera la validación, se usa la plantilla determinista. `LLM_PROVIDER=gemini` selecciona este orden. Las cuotas y límites del nivel gratuito de Gemini pueden producir respuestas 429 o errores de disponibilidad; esos errores no interrumpen el endpoint.

La respuesta `ExplicacionAlerta` valida esquema, máximo de factores, longitud, referencias de hechos, cifras y fechas respaldadas, idioma, consistencia con prioridad y frases prohibidas. Una respuesta rechazada se reintenta una vez con un prompt más restrictivo; si vuelve a fallar, se usa una plantilla determinista.

La prioridad se calcula antes mediante reglas Python experimentales. Cada intento y su validación se registra en `auditoria_llm` sin claves ni prompts con secretos.

Para rotar la clave, reemplaza `GEMINI_API_KEY` únicamente en `backend/.env`, reinicia el backend y no la incluyas en Git. La clave no se imprime ni se copia a los mensajes de error.

## English

Gemini Flash-Lite (`gemini-flash-lite-latest`) is the configured explanation provider through the native `v1beta` REST API. The key is sent in `x-goog-api-key`, and Gemini receives only calculated facts constrained by the `ExplicacionAlerta` schema. Mistral is optional; when a provider is unavailable or fails validation, the deterministic template is labelled as such. The validator checks schema, supported figures and dates, language, priority consistency and prohibited claims. Audit records keep the real provider and validation state without keys or secrets. Rotate `GEMINI_API_KEY` only in `backend/.env`, restart the backend and never commit it.

