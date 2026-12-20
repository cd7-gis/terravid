# Seguridad y privacidad

- No se incluye ninguna credencial real.
- `backend/.env`, `frontend/.env.local`, bases SQLite y claves privadas están excluidos de Git.
- La clave de Mistral compartida anteriormente se considera comprometida y debe revocarse/rotarse.
- No se registran headers de autorización, prompts completos ni respuestas privadas.
- Los timeouts y límites de elementos/tokens se configuran en entorno.
- Las sondas externas son opt-in; el arranque no genera consumo de Mistral.

## English

Secrets stay in local environment files and are excluded by `.gitignore`. API keys, authorization headers, complete prompts and private responses are not logged. Stored analysis and assistant records use identifiers and validated evidence, while external probes are opt-in and startup does not consume Mistral. Timeouts, item limits and token limits are configurable.

