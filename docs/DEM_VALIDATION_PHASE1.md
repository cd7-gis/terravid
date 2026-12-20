# Fase 1 — Auditoría del DEM Copernicus GLO-30 / Phase 1 — Copernicus GLO-30 DEM audit

## Estado de la auditoría / Audit status

La fuente está catalogada como Copernicus DEM GLO-30 en el bucket público de AWS. La convención de tiles usada por TerraVida (`Copernicus_DSM_COG_10_<N|S>yy_00_<E|W>xxx_00_DEM`) coincide con la organización pública documentada. La verificación de apertura de un tile real desde este entorno quedó **NO VERIFICADA** porque la resolución DNS del entorno no pudo resolver el host S3; no se presenta como descarga real exitosa.

The source is catalogued as Copernicus DEM GLO-30 in the public AWS bucket. TerraVida's tile convention matches the documented public organization. Opening a real tile from this environment is **NOT VERIFIED** because DNS could not resolve the S3 host; this is not reported as a successful real download.

## Método implementado / Implemented method

- La parcela se conserva como geometría completa y se usa una ventana de contexto de 0.01° para reducir artefactos de borde en los derivados.
- El DEM se reproyecta a una cuadrícula UTM métrica local antes de calcular pendiente y orientación. La resolución de salida se fija aproximadamente en 30 m; es una resolución efectiva de procesamiento, no información nueva.
- Los NoData no se rellenan con la mediana para calcular gradientes. Los píxeles sin valores finitos y sus derivados no entran en las estadísticas.
- La orientación se resume solo para píxeles con pendiente de al menos 0.5°. En una superficie casi plana, una orientación media no es estable ni útil.
- El DEM se trata como DSM: puede incluir vegetación y construcciones; no se presenta como DTM local ni demuestra erosión, drenaje, agua subterránea o aptitud agrícola.

- The full parcel geometry is preserved and a 0.01° context window is used to reduce edge artefacts in derivatives.
- The DEM is reprojected to a local metric UTM grid before slope and aspect are calculated. The output resolution is approximately 30 m; it is an effective processing resolution, not new information.
- NoData values are not replaced by the sample median for gradient calculations. Non-finite pixels and their derivatives are excluded from statistics.
- Aspect is summarized only for pixels with slope of at least 0.5°. On nearly flat terrain, mean aspect is unstable and not useful.
- The DEM is treated as a DSM: vegetation and buildings may be represented. It is not presented as a local bare-earth DTM and does not prove erosion, drainage, groundwater or crop suitability.

## Trazabilidad y caché / Traceability and cache

La caché incluye la geometría normalizada, los tiles, la ventana de contexto, el CRS derivado, la versión del algoritmo y la versión del esquema. Los metadatos se validan al leer y los archivos temporales usan nombres únicos antes de un reemplazo atómico. Un cambio de método invalida los resultados de la caché anterior.

The cache includes normalized geometry, tiles, context window, derivative CRS, algorithm version and cache schema version. Metadata is validated on read and temporary files use unique names before an atomic replacement. A method change invalidates previous cache results.

## Lo que falta para validación científica completa / Remaining validation

1. Ejecutar una apertura real de tile en una máquina con DNS y red disponibles.
2. Comparar los mismos datos y geometría contra QGIS/GDAL; esta comparación aún no se ha ejecutado.
3. Incorporar pruebas explícitas de terreno plano, pendiente conocida, orientaciones conocidas, NoData, multipolígonos, bordes de tile, cobertura parcial y fallos de red.
4. Validar con productores reales si las explicaciones de elevación, pendiente y orientación son comprensibles y útiles.

La mesa campesina de esta fase es simulada: no representa participación real. La guía de validación debe preguntar si el resultado se entiende, si coincide con el conocimiento del terreno y qué observación de campo ayuda a decidir.

The farmer advisory board for this phase is simulated and does not represent real participation. Field validation should ask whether the result is understandable, whether it matches local knowledge and what field observation it helps prioritize.

