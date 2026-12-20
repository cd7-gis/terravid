# Fase 2 — Incremento 1: DEM por parcela

## Integrado realmente

TerraVida consulta el tile COG público correspondiente de **Copernicus DEM
GLO-30** para la geometría activa y calcula dentro de la parcela:

- elevación mínima, máxima y media en metros;
- pendiente mínima, máxima y media en grados;
- píxeles de la parcela, píxeles válidos y cobertura válida;
- CRS, transformación, tile y fecha del producto.

El resultado queda dentro de `territorial_context` del análisis persistido y se
mantiene separado de los indicadores Sentinel-2. La pendiente es derivada del
DEM y no se interpreta automáticamente como erosión, drenaje o aptitud agrícola.

## No integrado todavía

- MapBiomas: la descarga programática requiere utilizar su plataforma o Google
  Earth Engine; no se simuló una API que no está disponible.
- IDEAM hidrografía: el dataset público consultado es un asset cartográfico de
  zonificación y debe resolverse su mecanismo de descarga/consulta espacial
  antes de calcular intersecciones.
- Suelos IGAC, geología SGC, hidrogeología y vías: permanecen catalogados, no
  participan aún en análisis.

## English

This increment integrates the public Copernicus DEM GLO-30 COG tile for the
active parcel and calculates parcel-scoped elevation, slope, valid coverage,
CRS and transform. MapBiomas, IDEAM hydrography, soils, geology,
hydrogeology and roads remain explicitly not integrated until their real
programmatic access and spatial processing are verified.
