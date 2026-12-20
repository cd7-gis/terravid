# Fuentes de datos

## AWS Earth Search STAC

Endpoint predeterminado: `https://earth-search.aws.element84.com/v1`.

Se utilizan las colecciones `sentinel-2-l2a` y `sentinel-1-rtc`. Los assets de Earth Search usan nombres `blue`, `green`, `red`, `rededge1`, `nir`, `nir08` y `scl`, mapeados internamente a B02/B03/B04/B05/B08/B8A/SCL. La búsqueda es pública y no requiere firma SAS por activo. Planetary Computer sigue siendo configurable mediante `STAC_API_URL`.

Los recortes se leen por ventana sobre COG, no se descargan tiles completos. Se guardan localmente en `backend/cache/` por escena, banda, hash de la geometría completa normalizada, resolución, grilla del activo, remuestreo, parámetros y versión de caché. Una segunda consulta idéntica reutiliza el caché; dos parcelas con el mismo bounding box no comparten máscaras.

Para una parcela cafetera de Chinchiná se esperan aproximadamente 30–60 escenas candidatas en 24 meses, aunque la nubosidad, disponibilidad y cobertura pueden reducirlas. El análisis usa un margen de búsqueda de 100 m, `eo:cloud_cover < 80` configurable y hasta 100 candidatos (`ANALYSIS_MAX_ITEMS`). La métrica `escenas_candidatas` es el resultado del catálogo; `observaciones_validas` solo cuenta escenas descargadas cuya máscara SCL supera el 20% de píxeles válidos; `observaciones_utilizadas` cuenta las observaciones históricas empleadas por VCI/anomalía.

El polígono de prueba de la Estación Naranjal (Chinchiná, Caldas) es aproximado y no representa los límites oficiales de la estación.

## Límites administrativos

Para identificar la ubicación administrativa de una parcela se consulta, cuando está disponible, la capa **Municipio del Marco Geoestadístico Nacional (MGN 2024) del DANE**: [FeatureServer Municipio 317](https://geoportal.dane.gov.co/mparcgis/rest/services/MGN2024/Serv_CapasMGN_2024/FeatureServer/317). La consulta usa EPSG:4326 y la geometría completa de la parcela; no usa el nombre de la parcela ni asigna un municipio por aproximación del centroide. Si la parcela cruza o toca más de un municipio, el resultado se marca como ambiguo. La fuente administrativa no determina aptitud agrícola ni condiciones ambientales.

## NASA POWER

Endpoint diario de punto: `https://power.larc.nasa.gov/api/temporal/daily/point`. Se consultará `PRECTOTCORR` (mm/día) y, cuando corresponda, `T2M` (°C). NASA POWER ofrece datos desde 1981 hasta pocos días antes de la fecha actual, con una resolución aproximada de 0.5° × 0.625° (del orden de 50 km, no una cuadrícula uniforme de 55 km). Es contexto meteorológico regional, no una medición de una parcela pequeña. Su latencia natural puede dejar 3–4 días recientes faltantes: si hay al menos 80% de los días esperados, se calcula la suma sobre días disponibles y se informa la cobertura; por debajo de 80%, el acumulado es `null`. Un valor faltante será `null`; precipitación cero seguirá siendo `0.0`.

## Mistral

Es un servicio opcional de explicación, no de cálculo científico. El backend deberá enviar solo hechos estructurados ya calculados. La clave se configura manualmente y no se imprime.

## English

AWS Earth Search STAC provides the public Sentinel-2 L2A optical catalog and Sentinel-1 RTC collection. Earth Search asset names are mapped to B02/B03/B04/B05/B08/B8A/SCL; assets are read by window and quality is evaluated over the real parcel geometry. NASA POWER provides regional daily rainfall context, not a parcel measurement or local forecast. Copernicus DEM GLO-30 is integrated for parcel-scoped elevation statistics, slope, orientation, relief and variability, with geometry-isolated local cache and provenance. MapBiomas, roads, rivers, soils, geology and hydrogeology remain catalogued or candidate sources and must not be presented as active analysis inputs until a validated connector and parcel statistics exist. Mistral is an optional explanation service, never a scientific calculation source.

The administrative location uses the official **DANE National Geostatistical Framework (MGN 2024), Municipality layer**: [Municipality FeatureServer 317](https://geoportal.dane.gov.co/mparcgis/rest/services/MGN2024/Serv_CapasMGN_2024/FeatureServer/317). The backend queries EPSG:4326 using the complete parcel geometry, not the parcel name or an approximate centroid assignment. Parcels crossing or touching more than one municipality are reported as ambiguous. Administrative boundaries identify jurisdiction only; they do not establish agricultural suitability or environmental conditions.

