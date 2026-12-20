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

Los recortes de activos usan una clave compuesta por `scene_id`, banda, hash del bounding box, resolución de salida, CRS de destino (`EPSG:9377`), método de remuestreo, versión del algoritmo (`m2.1.0`), hash de parámetros científicos y versión de esquema de caché (`2`). Cambiar cualquiera de esos valores evita reutilizar un recorte incompatible. Cada `.npy` tiene un sidecar de metadatos que valida la clave, forma y tipo; un archivo corrupto o incompatible se regenera. El caché está en `backend/cache/` y puede purgarse manualmente.

