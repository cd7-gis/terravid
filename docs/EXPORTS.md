# Exportaciones de TerraVida

## Flujo

Cada exportación se vincula a un `analysis_id` persistido por el backend. El frontend nunca envía indicadores científicos para construir un archivo: el backend recupera el resultado almacenado.

## Formatos

- `csv`: tabla UTF-8 de indicadores y metadatos disponibles.
- `pdf`: informe técnico determinista con análisis, indicadores, limitaciones y el mapa NDVI del artefacto cuando está disponible.
- `geotiff`: ráster derivado real, con CRS, transformación, NoData y metadatos de observación.
- `png`: representación visual RGB del ráster disponible. Es una visualización, no reemplaza el GeoTIFF.

PNG es una representación temática del indicador derivado; no es la escena satelital original. GeoTIFF conserva los valores numéricos y su referencia espacial para software SIG. TerraVida no anuncia la descarga de escenas originales porque este flujo no las expone.

GeoTIFF y PNG solo se ofrecen cuando el análisis conserva el artefacto raster de los índices. Los análisis antiguos o resultados recuperados sin artefacto pueden ofrecer únicamente CSV y PDF.

## Endpoints

```text
POST /exportaciones
GET  /exportaciones/{export_id}
GET  /exportaciones/{export_id}/descargar
GET  /analisis/{analysis_id}/exportaciones
```

Solicitud mínima:

```json
{"analysis_id":"ID_DEL_ANALISIS","format":"csv"}
```

Para GeoTIFF o PNG puede añadirse `indicator` con `NDVI`, `GNDVI`, `NDRE` o `EVI`.

## Almacenamiento y expiración

Los metadatos se guardan en SQLite y los archivos en `EXPORT_DIR` (por defecto `backend/exports`). El TTL se configura con `EXPORT_TTL_SECONDS` y es de 24 horas por defecto. Los nombres de archivo se generan en el servidor; no se aceptan rutas del cliente.

## Limitaciones

- El PNG no es un producto georreferenciado y no sustituye al GeoTIFF.
- El estiramiento de color del PNG no altera los valores almacenados en el artefacto ni los valores del CSV/GeoTIFF.
- El PDF contiene el mapa NDVI derivado cuando el artefacto está disponible; no es una captura del mapa web.
- La generación es síncrona porque los productos actuales son pequeños; una cola sería necesaria para archivos grandes o lotes.
- SQLite y el almacenamiento local son adecuados para una instancia de MVP, no para múltiples instancias sin almacenamiento compartido.

## English

TerraVida exports persisted evidence only: CSV indicator statistics, PNG thematic maps, GeoTIFF numeric rasters and PDF reports when the corresponding artifact exists. RGB uses stored B04/B03/B02 bands and is clipped to the persisted parcel geometry; it is not fabricated from averages. Index exports preserve the metadata of their own grid, including the native 20 m grid for NDRE. PNG colour stretching does not change stored values, and exports are not original satellite scenes or agronomic diagnoses. Local SQLite storage is suitable for an MVP instance, not for multi-instance production without shared storage.
