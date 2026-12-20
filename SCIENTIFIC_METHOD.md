# Método científico

El Módulo 2 analiza únicamente la parcela y el periodo solicitados. El catálogo STAC produce escenas candidatas; una observación solo cuenta después de leer sus bandas, aplicar la máscara SCL y superar el umbral de píxeles válidos. No se cuentan escenas por existir solamente en el catálogo.

Para el Módulo 2, la prueba de NDVI debe verificar el intervalo matemático [-1, 1], píxeles válidos y trazabilidad de escena; no debe confundir cambios de NDVI publicados con valores absolutos. NDVI/GNDVI/EVI usan bandas nativas de 10 m, NDRE usa B8A/B05 a 20 m y SCL es de 20 m; adaptar SCL por vecino más cercano no crea resolución adicional. VCI y anomalías requerirán observaciones comparables por época, histórico operativo mínimo de 12 observaciones y un deseable de 24 meses. Sentinel-1 se expresará en dB y será evidencia complementaria. La corrección técnica no constituye validación agronómica de estrés.

El VCI se calcula por píxel como `100 * (actual - mínimo histórico) / (máximo histórico - mínimo histórico)` y solo con al menos 12 observaciones históricas válidas comparables. Los píxeles sin histórico suficiente o con denominador cero quedan en `null` y no se fuerzan a un promedio. La anomalía NDVI compara la observación actual con la media histórica comparable; si el histórico no alcanza el mínimo, devuelve `null`.

NASA POWER puede tener una latencia natural de aproximadamente 3–4 días. Para cada ventana de 30, 60 y 90 días se reportan fecha inicial/final, días esperados, disponibles y faltantes. Se calcula el acumulado sobre los días disponibles cuando la cobertura es al menos 80%; una cobertura inferior devuelve `null` para no presentar una suma parcial como completa.

### Rendimiento y resolución efectiva

La búsqueda STAC usa `limit=250` para evitar páginas pequeñas, `ANALYSIS_MAX_ITEMS` como límite efectivo y reintentos HTTP para respuestas transitorias. Earth Search se consulta sin firma SAS por activo. En ese catálogo, el mapeo explícito es B02→`blue`, B03→`green`, B04→`red`, B05→`rededge1`, B08→`nir`, B8A→`nir08` y SCL→`scl`; el `href` STAC se usa sin convertirlo a `s3://` ni añadir prefijos. Cada tarea paralela crea su propio `rasterio.Env` porque la configuración GDAL es local al hilo. Para Earth Search no se fuerza `overview_level`: la resolución se controla con `window` y `out_shape`; el overview opcional queda reservado para Planetary Computer. Los assets se leen por ventana y las escenas se procesan en paralelo con `ANALYSIS_DOWNLOAD_WORKERS`; cada recorte se guarda en caché local por escena, banda y bounding box.

La ventana analítica se alinea a la grilla de referencia de 10 m de B04. Las bandas de 10 m conservan su resolución nativa; B05/B8A se remuestrean con bilinear y SCL con vecino más cercano para producir exactamente la misma forma. La resolución efectiva informada corresponde a esta grilla de salida y no debe interpretarse como recuperación de detalle espacial de las bandas nativas de 20 m. Los datasets sin CRS o transform válidos se rechazan antes de aplicar la ventana, evitando máscaras no georreferenciadas.

Los índices se calculan sobre una grilla de referencia única de 10 m, tomada de B04. B02/B03/B04/B08 se leen en su resolución nativa; B05/B8A se remuestrean a esa grilla con `Resampling.bilinear` y SCL con `Resampling.nearest`. Así NDVI, GNDVI, NDRE y EVI reciben arrays compatibles antes de cualquier operación. La máscara geométrica se rasteriza sobre la grilla resultante con `all_touched=False`; se valida que las siete bandas tengan exactamente la misma forma antes del cálculo. Esta alineación hace que NDRE tenga una resolución efectiva de 10 m, aunque su información original sea de 20 m, y no debe interpretarse como recuperación de detalle espacial inexistente.

El JSON informa `resolucion_efectiva_m` por banda, `pixeles_validos_en_parcela` y `resolucion_adecuada`. Esta última es una heurística geométrica que compara la resolución más gruesa usada con la mitad del lado equivalente de la parcela; no es garantía de precisión científica. El conteo de píxeles ocurre después del recorte rasterizado de la geometría real, máscara SCL, nodata y validación del índice. Cada activo tiene timeout de 90 s (`ANALYSIS_DOWNLOAD_TIMEOUT_SECONDS`) y cada escena timeout global de 180 s (`ANALYSIS_SCENE_TIMEOUT_SECONDS`). Las tareas pendientes se cancelan; las tareas activas se registran como expiradas, sin afirmar que el hilo fue terminado.

### Ubicación administrativa

Cuando la fuente está disponible, TerraVida consulta la capa Municipio del MGN 2024 del DANE con la geometría completa de la parcela. Una parcela completamente contenida recibe municipio, departamento y país; una parcela que cruza o toca límites se marca como ambigua y enumera los municipios intersectados. Si la fuente no responde, se conserva el resto del análisis y se informa que la ubicación administrativa no está disponible. Esta identificación describe jurisdicción territorial y no demuestra condiciones de suelo, clima, aptitud o manejo agrícola.

## Módulo 3: prioridad experimental

La prioridad es determinista y se calcula en Python. Mistral recibe la prioridad y hechos identificados; no puede modificarla. Las reglas iniciales son experimentales: prioridad alta requiere VCI < 40, anomalía NDVI < -20% y déficit de precipitación o cambio VV inferior a -1.5 dB. Prioridad media se activa con una señal óptica o radar; prioridad baja requiere evidencia suficiente sin señales activas; sin datos se devuelve cuando la calidad es insuficiente o no hay evidencia interpretable. Estos umbrales son hipótesis de trabajo y deben calibrarse con evidencia de campo.

## English

TerraVida scales Sentinel-2 reflectance by 10,000 and keeps two spatial grids: B02/B03/B04/B08 and NDVI/GNDVI/EVI use the 10 m grid; B05/B8A, SCL and NDRE remain at native 20 m. SCL is categorical and is aligned to 10 m only with nearest-neighbour resampling. Excluded classes are 0, 1, 3, 8, 9, 10 and 11; classes 4, 5, 6 and 7 are not automatically discarded. Parcel masks are rasterized after CRS transformation and statistics exclude outside-polygon, NoData, non-finite and excluded-class pixels. Resampling does not create new spatial information. The priority engine is deterministic and experimental; AI explains supported facts but cannot change the priority or invent a diagnosis. VCI and anomalies require sufficient comparable history.

### Administrative location

When available, TerraVida queries the DANE MGN 2024 Municipality layer using the complete parcel geometry. A parcel fully contained in one municipality receives municipality, department and country; a parcel crossing or touching boundaries is marked ambiguous and lists intersected municipalities. If the source is unavailable, the rest of the analysis is preserved and the administrative location is reported as unavailable. This identifies jurisdiction only; it does not prove soil conditions, climate, suitability or agricultural management.

