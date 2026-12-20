# Parcelas y versiones geométricas / Plots and geometry versions

## Español

TerraVida almacena las parcelas en SQLite, separadas de los análisis. Cada geometría confirmada crea una versión inmutable en `parcel_versions`. Los análisis nuevos guardan `parcel_version_id` y `geometry_hash`, de modo que una edición posterior no cambia la geometría histórica usada.

El contrato GeoJSON es EPSG:4326 con coordenadas `[longitud, latitud]`. El backend valida estructura, cierre, rangos, topología y límites de área antes de guardar. El GeoJSON persistido se descarga con `GET /parcelas/{parcel_id}/geojson`, incluso sin análisis.

La edición del mapa se realiza sobre un borrador. Insertar, eliminar, mover vértices o desplazar la parcela no crea una versión hasta confirmar. Cancelar restaura la geometría anterior y las versiones existentes no se modifican.

## English

TerraVida stores plots in SQLite independently from analyses. Every confirmed geometry creates an immutable version in `parcel_versions`. New analyses store `parcel_version_id` and `geometry_hash`, so later edits cannot change the historical geometry used by an analysis.

The GeoJSON contract is EPSG:4326 with `[longitude, latitude]` coordinates. The backend validates structure, closure, ranges, topology and area limits before storage. Persisted GeoJSON is downloadable through `GET /parcelas/{parcel_id}/geojson`, even without an analysis.

Map editing uses a draft. Inserting, deleting or moving vertices does not create a version until confirmation. Cancel restores the previous geometry and existing versions are never edited.

## Endpoints / Endpoints

```text
POST /parcelas
GET  /parcelas
GET  /parcelas/{parcel_id}
GET  /parcelas/{parcel_id}/versiones
GET  /parcelas/{parcel_id}/versiones/{version_id}
POST /parcelas/{parcel_id}/versiones
GET  /parcelas/{parcel_id}/geojson
```

No se implementa autenticación por usuario en esta fase; los identificadores impredecibles no sustituyen autorización. / This phase has no user authentication; unpredictable identifiers are not authorization.
