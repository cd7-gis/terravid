# Arquitectura del Módulo 1

FastAPI es el único backend. Las integraciones externas están aisladas en `services/`.

| Necesidad | Implementación | Credencial | Control de consumo |
|---|---|---|---|
| Catálogo Sentinel-1/2 | Planetary Computer STAC | No requerida para búsqueda pública | timeout, máximo de resultados y consultas por parcela |
| Meteorología | NASA POWER Daily API | No requerida | timeout y ventanas solicitadas |
| Explicaciones | Mistral | `MISTRAL_API_KEY` opcional | no se llama al arranque, `MISTRAL_MAX_OUTPUT_TOKENS` |
| Persistencia | SQLite local | No requerida | archivo local, excluido de Git |

`/ready` es barato por defecto: reporta configuración y almacenamiento local, sin lanzar llamadas externas. `probe=true` permite una comprobación explícita del STAC y NASA POWER. Mistral nunca se sondea automáticamente porque un health check puede consumir tokens.

Las comprobaciones reales se ejecutan únicamente mediante `POST /admin/check/{dependency}` con `X-Admin-Token` y `ADMIN_CHECK_TOKEN` configurados. El resultado se conserva en memoria del proceso con estado, timestamp y detalle seguro; después de reiniciar vuelve a `not_checked`. La consulta de catálogo STAC no certifica la firma, lectura o descarga de activos: esa es una verificación independiente pendiente.

SQLite permite lectores concurrentes, pero solo un escritor a la vez. Es suficiente para el MVP de una instancia; no es una solución adecuada para múltiples instancias sin coordinación.

Cada respuesta exitosa de `/analizar` recibe un `analysis_id` criptográficamente impredecible y se guarda en `analysis_results` antes de responder. `/explicar` acepta únicamente `analysis_id`; recupera el resultado desde SQLite, valida su esquema y caducidad, y construye los hechos en el backend. El TTL se configura con `ANALYSIS_RESULT_TTL_SECONDS` (24 horas por defecto). Los registros expirados pueden limpiarse sin eliminar la auditoría LLM.

La auditoría `auditoria_llm` conserva la vinculación mediante `analysis_id`. Los datos científicos enviados por el navegador no son una fuente válida para `/explicar`; un campo adicional como `resultado_analisis` se rechaza.

Los recortes de activos usan una clave compuesta por `scene_id`, banda, hash de la geometría completa normalizada, resolución de salida, CRS de destino (`EPSG:9377`), método de remuestreo, versión del algoritmo (`m2.2.0`), firma de la grilla del activo, hash de parámetros científicos y versión de esquema de caché (`3`). Cambiar cualquiera de esos valores evita reutilizar un recorte incompatible. Cada `.npy` tiene un sidecar de metadatos que valida la clave, forma y tipo; un archivo corrupto o incompatible se regenera. El caché está en `backend/cache/` y puede purgarse manualmente.

## English

The frontend uses React/Vite and Leaflet; the API uses FastAPI, SQLite, NumPy, Rasterio, Shapely and PyProj. The backend separates parcel geometry/version, analysis persistence, deterministic scientific calculations, AI explanation/validation and exports. The assistant can only retrieve a persisted `analysis_id`; it cannot accept free scientific facts from the browser. Sentinel-2 assets use a 10 m grid for NDVI/GNDVI/EVI and a native 20 m grid for NDRE, with SCL nearest-neighbour alignment where needed. Raster cache keys include the complete normalized geometry, scene, band, output resolution, destination CRS, resampling method, algorithm version, asset grid signature, scientific parameter hash and cache schema version. Sidecar metadata rejects incompatible or corrupt arrays. Fire, export and assistant records retain analysis and geometry identifiers.

