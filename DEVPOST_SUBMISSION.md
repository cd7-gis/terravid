# TerraVida

## Tagline

Vigilancia agroambiental explicable para café colombiano

## Track sugerido

Climate / AI for Social Good

## Descripción

Las familias campesinas pueden enfrentar cambios en sus cultivos sin contar con recursos para pagar un análisis profesional, contratar un levantamiento cartográfico o interpretar imágenes satelitales. TerraVida acerca una primera lectura territorial a productores, estudiantes y equipos técnicos.

El usuario delimita una parcela y TerraVida consulta observaciones Sentinel-2 L2A, contexto regional de NASA POWER, relieve de Copernicus DEM GLO-30 y ubicación administrativa DANE cuando está disponible. Python calcula los índices, controla la calidad de los datos y asigna una prioridad de inspección. Después, Gemini traduce los resultados a lenguaje comprensible para la audiencia elegida: productor, estudiante o profesional.

La IA no tiene libertad para inventar información. El backend le entrega hechos persistidos y limitaciones; un validador estricto comprueba el esquema, las evidencias, las cifras, las unidades y las afirmaciones prohibidas. No se permiten diagnósticos de enfermedades, causas no demostradas, confirmaciones de incendio ni tratamientos sin sustento. Si Gemini no está disponible o falla la validación, TerraVida devuelve una alternativa determinista identificada como tal. Cada consulta conserva `analysis_id`, `query_id`, versión geométrica, proveedor, validación, latencia y auditoría.

El resultado no reemplaza una visita de campo ni la asistencia agronómica. Su valor es reducir la barrera inicial: ayudar a entender qué se observó, qué falta por saber y qué conviene revisar o preguntar a un técnico.

## Tecnologías

- React, Vite, React Leaflet y Leaflet.
- FastAPI y Python.
- SQLite para persistencia y auditoría.
- Sentinel-2 L2A mediante AWS Earth Search STAC.
- NASA POWER para contexto meteorológico regional.
- Copernicus DEM GLO-30 para elevación y relieve.
- DANE MGN 2024 para municipio y departamento.
- Gemini para redacción contextual validada.
- NumPy, Rasterio, Shapely y PyProj para procesamiento geoespacial.

## Uso de IA

OpenAI Codex se utilizó únicamente como asistencia supervisada de programación para explorar el repositorio, implementar cambios acotados, preparar pruebas y revisar documentación. El desarrollador definió los objetivos y conservó la responsabilidad sobre el código y las decisiones científicas.

Gemini 2.5 Flash-Lite es diferente: forma parte del producto y redacta explicaciones contextualizadas en el Módulo 3. Sus respuestas no se muestran directamente. TerraVida valida el esquema, las cifras, las evidencias, las unidades y las afirmaciones permitidas; si Gemini falla, se utiliza un fallback determinista identificado como tal.

## Links

- Repositorio: `https://github.com/cd7-gis/terravid`
- Video de demo: `[PEGAR AQUÍ EL VIDEO PÚBLICO DE MÁXIMO 3 MINUTOS]`
- Demo desplegada: `[PEGAR AQUÍ LA URL DE LA DEMO]`

## Limitaciones conocidas

NASA POWER es contexto regional; el histórico puede ser insuficiente; los índices no son diagnósticos; el DEM no demuestra fertilidad ni disponibilidad de agua; y las capas MapBiomas, vías, ríos, suelos, geología e hidrogeología no están integradas en el resultado actual. La validación con productores y la validación agronómica de campo siguen pendientes.
