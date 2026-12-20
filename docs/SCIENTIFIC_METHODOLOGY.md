# Metodología científica de TerraVida / TerraVida scientific methodology

## Alcance / Scope

TerraVida calcula indicadores espectrales sobre reflectancias de Sentinel-2 L2A. Los indicadores son evidencia satelital para orientar una inspección; no son diagnósticos agronómicos.

TerraVida computes spectral indicators from Sentinel-2 L2A reflectance. They are satellite evidence to guide inspection, not agronomic diagnoses.

## Indicadores implementados / Implemented indicators

| Indicador | Fórmula implementada | Bandas | Estado |
| --- | --- | --- | --- |
| NDVI | `(B08 - B04) / (B08 + B04)` | NIR B08, rojo B04 | Implementado |
| GNDVI | `(B08 - B03) / (B08 + B03)` | NIR B08, verde B03 | Implementado |
| NDRE | `(B8A - B05) / (B8A + B05)` | NIR estrecho B8A, borde rojo B05 | Implementado |
| EVI | `2.5 * (B08 - B04) / (B08 + 6*B04 - 7.5*B02 + 1)` | NIR B08, rojo B04, azul B02 | Implementado |
| VCI | `100 * (NDVI - min_histórico) / (max_histórico - min_histórico)` | NDVI actual e histórico comparable | Implementado solo con histórico suficiente |
| SAVI | — | — | **No implementado** |

Para NDVI, GNDVI y NDRE, `[-1, 1]` es una consecuencia matemática solo cuando ambas reflectancias son no negativas y el denominador es positivo. Los valores negativos representan una respuesta relativa mayor de la segunda banda; los valores cercanos a cero representan respuestas similares y no prueban ausencia de vegetación. El intervalo 0–1 no es un umbral universal de salud.

EVI no tiene un rango universal `[-1, 1]` para la formulación implementada: su denominador `NIR + 6*Red - 7.5*Blue + 1` puede acercarse a cero, y pueden aparecer valores negativos o superiores a 1. Esos valores deben motivar una revisión de datos, escalado, máscara y denominador, no una clasificación agronómica automática. VCI puede estar entre 0 y 100 cuando el NDVI actual queda entre sus extremos históricos; puede salir de ese intervalo fuera del historial y queda como NoData si no hay al menos 12 observaciones válidas o el rango histórico es cero.

Las bandas Sentinel-2 se escalan dividiendo sus valores por 10 000. Las clases SCL excluidas son `0, 1, 3, 8, 9, 10, 11`; no se excluyen automáticamente las clases 4, 5, 6 y 7. Las divisiones por cero y los valores no finitos quedan como NoData.

Sentinel-2 bands are scaled by dividing their input values by 10,000. Excluded SCL classes are `0, 1, 3, 8, 9, 10, 11`; classes 4, 5, 6 and 7 are not automatically excluded. Zero denominators and non-finite values become NoData.

## Resolución y alineación / Resolution and alignment

La resolución efectiva se selecciona según el área y se registra en el resultado. B02/B03/B04/B08 son nativas de 10 m; B05/B8A/SCL son nativas de 20 m. Cuando se remuestrea para una cuadrícula de procesamiento, se conserva el método apropiado para el tipo de dato: vecino más cercano para SCL y remuestreo continuo para reflectancia. Remuestrear no crea información espacial nueva.

Effective resolution is selected from plot area and recorded in the result. B02/B03/B04/B08 are native 10 m; B05/B8A/SCL are native 20 m. When resampled to a processing grid, the method matches the data type: nearest neighbour for SCL and continuous resampling for reflectance. Resampling does not create new spatial information.

## VCI y datos faltantes / VCI and missing data

VCI requiere al menos 12 observaciones históricas válidas comparables por píxel. Si no se cumple, el píxel queda como NoData y el promedio puede ser `null`; TerraVida informa la limitación en lugar de fabricar un promedio histórico.

VCI requires at least 12 valid comparable historical observations per pixel. If this is not met, the pixel remains NoData and the mean may be `null`; TerraVida reports the limitation instead of fabricating a historical mean.

## Exportación / Export

PNG es una representación temática visual del ráster real conservado por el backend. Incluye una rampa de color, NoData en gris, metadatos de indicador, fecha, CRS, fuente y una geometría de parcela cuando el análisis está vinculado a una versión persistida. No es un archivo georreferenciado; para conservar CRS y transformación se debe usar GeoTIFF. El PDF incorpora el mapa NDVI disponible junto con los valores y limitaciones del análisis.

PNG is a visual thematic representation of the real raster retained by the backend. It includes a colour ramp, gray NoData, indicator/date/CRS/source metadata and a plot outline when the analysis is linked to a persisted version. It is not georeferenced; use GeoTIFF to preserve CRS and transform. PDF embeds the available NDVI map together with measured values and limitations.

For NDVI, GNDVI and NDRE, `[-1, 1]` follows mathematically only when both reflectances are non-negative and the denominator is positive. Negative values represent relatively stronger response from the second band; values near zero represent similar responses and do not prove absence of vegetation. The 0–1 interval is not a universal health threshold.

EVI has no universal `[-1, 1]` range for the implemented formula: its denominator `NIR + 6*Red - 7.5*Blue + 1` can approach zero, allowing negative or above-1 values. Such values require review of data, scaling, masking and denominator, not automatic agronomic classification. VCI can lie between 0 and 100 when current NDVI lies between historical extremes; it can leave that interval outside the history and becomes NoData without at least 12 valid observations or with zero historical range.

## Referencias / References

- Rouse et al. (1974), NASA CR-144661: https://ntrs.nasa.gov/citations/19750020419
- Tucker (1979), DOI: https://doi.org/10.1016/0034-4257(79)90013-0
- Huete (1988), DOI: https://doi.org/10.1016/0034-4257(88)90106-X
- Huete et al. (2002), DOI: https://doi.org/10.1016/S0034-4257(02)00096-2
- Copernicus Sentinel-2 mission: https://sentinel.esa.int/web/sentinel/missions/sentinel-2

## English summary

TerraVida uses Sentinel-2 L2A reflectance with explicit quality controls and two spatial grids. B02, B03, B04 and B08 support NDVI, GNDVI and EVI at 10 m; B05 and B8A support NDRE at native 20 m. SCL classes 0, 1, 3, 8, 9, 10 and 11 are excluded, while classes 4, 5, 6 and 7 are not automatically excluded. Parcel geometry is transformed to the raster CRS before window reads and rasterization. Statistics use only pixels inside the polygon that are finite, non-NoData and quality-valid. VCI and anomalies require comparable historical observations. Resampling is documented and does not create new spatial detail. The scientific result is evidence for field inspection, not an agronomic diagnosis.
