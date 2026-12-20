# TerraVida

## Understand your land. Adapt to a changing climate.

TerraVida brings satellite observations and climate context closer to smallholder farmers, helping them understand changes in their land and prioritize field inspections. It does not replace farmers, technical assistance or local knowledge.

## Problem and approach

Vegetation indices, cloud cover and rainfall can be difficult to interpret without geospatial tools. TerraVida turns those data into understandable indicators, an explained inspection priority and preventive guidance. Its purpose is to support responsible observation of Colombian agricultural territory, initially focusing on coffee growers and smallholder farmers.

## How it works

1. The user draws a plot on the map, enters coordinates or provides GeoJSON.
2. Module 2 queries Sentinel imagery and precipitation context with quality controls.
3. It calculates deterministic indicators such as NDVI, GNDVI, NDRE and EVI; historical comparisons are calculated only when enough history exists.
4. Module 3 assigns an inspection priority and generates a structured explanation. The response is validated and has a deterministic fallback.
5. The result explains what to inspect in the field and shows its limitations.

## Architecture and AI

React/Vite + Leaflet frontend · FastAPI backend · Earth Search STAC · NASA POWER · SQLite.

Indices and quality controls are deterministic. When enabled, AI receives structured results only to write an understandable explanation; it does not diagnose disease, forecast weather, assert unproven causes or prescribe water quantities or treatments. If the provider fails, the deterministic explanation preserves traceability.

Each successful analysis receives an unpredictable `analysis_id` and is stored in SQLite before the response is returned. `POST /explicar` accepts only that identifier; it retrieves the stored result, checks its schema and expiration, and builds facts on the backend. The lifetime is configured with `ANALYSIS_RESULT_TTL_SECONDS` and defaults to 24 hours. Results sent by the browser are not a valid scientific source and are rejected.

## AgroTIPs and action routes

The interface includes a small bilingual catalogue covering living soil, water, biodiversity, consumption and territory. Each tip avoids universal claims and distinguishes an action from its expected benefit.

Available routes include **inspect my plot**, **prepare for rain**, **improve soil and conserve water** and **plan a planting**. Planning does not automatically recommend a crop: it helps gather location, climate, water, soil, slope, season, market and technical-assistance information.

## Limitations and responsible use

- Scene availability, cloud cover and data quality can limit a result.
- Vegetation indices are not disease diagnoses.
- A detected change does not prove its cause.
- NASA POWER provides meteorological context, not exact plot measurements or local forecasts.
- History may be insufficient for VCI or anomalies.
- Resolution limits analysis of very small plots.
- Guidance is not an agronomic prescription.
- TerraVida does not replace technical assistance or a field visit.
- The pilot has limited territorial coverage and field validation.

## Data sources and verifiable references

- [Copernicus Sentinel-2](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2) — institutional mission for vegetation, soil and water observation.
- [NASA POWER documentation](https://power.larc.nasa.gov/docs/) — meteorological and solar data for analysis and agroclimatology.
- [Earth Search STAC](https://earth-search.aws.element84.com/v1) — public STAC catalogue used by the project adapter.
- [Colombian Law 99 of 1993](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php/norma.php?i=297) — Colombian environmental framework.
- [Decree 1076 of 2015](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=78153) — environmental-sector regulatory decree.
- [IGAC cartographic specifications](https://www.igac.gov.co/el-igac/areas-estrategicas/direccion-de-gestion-de-informacion-geografica/especificaciones-tecnicas-para-la-generacion-de-cartografia-basica) — institutional cartographic reference.

These references do not make TerraVida official, certified or endorsed cartography. Colombian regulations are not presented as automatically applicable to other countries.

## Current status

Implemented: map and GeoJSON plot delimitation, Module 2 analysis, Module 3 priority and explanation, validations, fallback, bilingual interface, indicators panel, AgroTIPs, sources and information routes.

Experimental or pending: farmer validation, field-science validation, fuller historical series, inspection history, higher-resolution weather sources and integration with agricultural organizations.

## Run locally

```powershell
cd frontend
npm install
npm run dev
```

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload
```

Do not commit keys. External checks and integration tests must be run explicitly; they are not part of the frontend build.

The `POST /analizar` response keeps its existing fields and adds `analysis_id`. To request an explanation:

```json
{"analysis_id":"ID_RETURNED_BY_ANALIZAR","idioma":"es-CO"}
```

SQLite auditing links every explanation to its `analysis_id`. A missing analysis returns `404`, an expired one returns `410`, and an invalid identifier returns `422`.

## Export results

Analyses with raster artifacts can be exported as PNG or GeoTIFF; every persisted result can generate CSV and PDF. Exports are requested with `analysis_id` and downloaded from the backend. See the [export documentation](docs/EXPORTS.md) for endpoints and limitations.
