# TerraVida — guion de demo de 3 minutos

## Preparación

Terminal 1:

```powershell
cd backend
\.venv\Scripts\Activate.ps1
uvicorn main:app --port 8000
```

Terminal 2:

```powershell
cd frontend
npm run dev
```

Abrir `http://localhost:5173`. Tener lista la parcela `naranjal_demo_02` y una clave Gemini local si se va a demostrar `origen=gemini`. Si Gemini no está disponible, mostrar explícitamente la etiqueta de fallback.

## Guion

### 0:00–0:20 — El problema

“Una familia campesina puede tener una parcela y observar cambios en el cultivo, pero no siempre puede pagar un análisis profesional ni interpretar un mapa técnico. TerraVida convierte información territorial compleja en una primera lectura comprensible y verificable. No reemplaza al técnico ni la visita de campo.”

### 0:20–1:00 — Analizar la parcela

1. Mostrar el mapa satelital.
2. Seleccionar o dibujar `naranjal_demo_02`.
3. Pulsar **Analizar parcela**.
4. Señalar que el sistema consulta Sentinel-2 L2A, NASA POWER y Copernicus DEM GLO-30.
5. Mostrar fecha, calidad, NDVI, cobertura válida y resolución por banda.

### 1:00–1:45 — Explicar con IA

1. Abrir el asistente.
2. Preguntar: “¿Qué significan estos resultados y qué debo revisar en campo?”
3. Mostrar que la pregunta está ligada al `analysis_id`.
4. Señalar `query_id`, proveedor real, validación y evidencias utilizadas.
5. Explicar: Python calcula y decide la prioridad; Gemini redacta; el validador comprueba que no invente cifras, fuentes, diagnósticos ni tratamientos.

### 1:45–2:30 — IA responsable y experiencia

Mostrar la explicación para productor. Cambiar a estudiante o profesional para enseñar que cambia el nivel del lenguaje, no la evidencia. Abrir la evidencia técnica y mostrar la fuente DANE cuando esté disponible. Si se demuestra un fallo del proveedor, enseñar **Alternativa determinista**, nunca presentarla como Gemini.

### 2:30–3:00 — Cierre

“TerraVida no promete un diagnóstico automático. Entrega una primera caracterización trazable: qué observó, qué datos la respaldan, qué no puede concluir y qué conviene revisar en campo. Así una familia, un estudiante o un técnico pueden comenzar la conversación desde evidencia común.”

## Evidencia que debe conservarse

Registrar sin exponer secretos: `analysis_id`, `query_id`, `origen`, `validacion`, estado final, auditoría y captura de la respuesta visible. Si una llamada no se ejecuta, marcarla como **NO VERIFICADA**.
