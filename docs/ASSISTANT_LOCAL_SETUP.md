# Asistente TerraVida: conectividad local y despliegue

## Desarrollo local

Ejecuta el backend en `127.0.0.1:8000` desde `backend/`:

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000
```

En `frontend/.env.local` usa solamente la URL pública del backend, sin claves:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Después de cambiar `VITE_API_URL`, reinicia Vite. El frontend no contiene ni debe
contener `GEMINI_API_KEY`, `MISTRAL_API_KEY` ni tokens.

Si el puerto 8000 está ocupado, detén únicamente el proceso anterior de TerraVida
o configura otro puerto de desarrollo en ambos lados. No dejes que el navegador
apunte silenciosamente a un servidor distinto.

## Despliegue

Configura `VITE_API_URL` en el entorno de compilación con el origen HTTPS del
backend, por ejemplo:

```env
VITE_API_URL=https://api.example.org
```

El backend debe permitir mediante CORS solamente los orígenes frontend reales.
Gemini se configura exclusivamente en el backend y sus errores deben conservar
el origen real de la respuesta: `gemini`, `mistral` o `plantilla`.

## English

### Local development

Run the backend on `127.0.0.1:8000` from `backend/` and set this in
`frontend/.env.local`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

The frontend must never contain `GEMINI_API_KEY`, `MISTRAL_API_KEY` or tokens.
Restart Vite after changing the variable. If port 8000 is occupied, stop only
the previous TerraVida process or configure the same alternative port on both
sides.

### Deployment

Set `VITE_API_URL` at build time to the backend HTTPS origin. Configure backend
CORS with only the real frontend origins. Keep Gemini credentials on the
backend and preserve the actual response origin: `gemini`, `mistral` or
`plantilla`.
