from datetime import datetime, timezone
import json
import uuid
import re
import secrets
import hashlib
import logging
import base64
import time
import numpy as np
import zipfile
from datetime import timedelta
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict

from config import get_settings
from services.mistral_service import MistralService
from services.gemini_service import GeminiService
from services.analysis_service import ALGORITHM_VERSION, AnalysisContext, analyze_context, resolution_metadata
from services.geospatial_service import canonical_parameters, validate_parcel
from services.planetary_service import PlanetaryComputerProvider
from schemas.analysis import AnalysisRequest, AnalysisResponse
from services.stac_service import StacService
from services.storage_service import StorageService
from services.parcel_service import ParcelService
from services.export_service import ArtifactStore, ExportService, EXPORT_FORMATS
from schemas.fire import FireAnalysisRequest
from schemas.assistant import AssistantQuestionRequest, AssistantResponse
from analysis.fires import calculate_fire_indices, summarize_fire_pair, render_spectral_preview
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from rasterio.warp import transform_geom, transform_bounds
from shapely.geometry import mapping
from services.weather_service import WeatherService
from services.geodata_service import GeoDataError, GeoDataService
from services.source_catalog import list_sources
from services.territorial_service import TerritorialService
from services.administrative_service import AdministrativeService
from analysis.priority import calculate_priority
from analysis.validator import validate_explanation
from schemas.explanation import ExplicacionAlerta

settings = get_settings()
storage = StorageService(settings.sqlite_file)
artifact_store = ArtifactStore(settings)
stac = StacService(settings)
weather = WeatherService(settings)
mistral = MistralService(settings)
gemini = GeminiService(settings)
planetary = PlanetaryComputerProvider(settings)
territorial = TerritorialService(administrative_service=AdministrativeService(
    url=settings.administrative_boundaries_url,
    timeout_seconds=settings.administrative_timeout_seconds,
) if settings.administrative_enabled else None)

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "https://terravid.vercel.app"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "X-Filename"],
)
logger = logging.getLogger(__name__)
ANALYSIS_SCHEMA_VERSION = "1"
ANALYSIS_ID_RE = re.compile(r"^[A-Za-z0-9_-]{32,128}$")
ASSISTANT_NUMBER_RE = re.compile(r"(?<![A-Za-z])[-+]?\d+(?:[.,]\d+)?")
ASSISTANT_NUMERIC_TOLERANCES = {
    "H1": 0.001, "H12": 0.001, "H13": 0.001, "H14": 0.001, "H2": 0.01, "H3": 0.01,
    "H5": 0.05, "H6": 0.05, "H15": 0.05, "H16": 0.05, "H8": 0.01, "H9": 0.01,
    "H17": 0.5, "H18": 0.5, "H19": 0.5,
    "area_hectareas": 0.01, "perimeter_m": 0.5,
    "T1_elevation_mean_m": 1.0, "T1_elevation_min_m": 1.0, "T1_elevation_max_m": 1.0,
    "T1_slope_mean_deg": 0.1, "T1_slope_min_deg": 0.1, "T1_slope_max_deg": 0.1,
    "T1_relief_range_m": 1.0, "T1_coverage_percent": 0.05, "T1_resolution_m": 1.0,
}
ASSISTANT_FACT_LABELS = {
    "H1": ("ndvi",), "H12": ("gndvi",), "H13": ("ndre",), "H14": ("evi",),
    "H2": ("vci",), "H3": ("anomalia ndvi", "anomalía ndvi"),
    "H5": ("píxeles válidos", "pixeles validos", "valid pixels"),
    "H6": ("lluvia", "precipitación", "precipitacion", "rainfall"),
    "H15": ("lluvia", "precipitación", "precipitacion", "rainfall"),
    "H16": ("lluvia", "precipitación", "precipitacion", "rainfall"),
    "T1_elevation_mean_m": ("elevación", "elevacion", "elevation"),
    "T1_elevation_min_m": ("elevación mínima", "elevacion minima", "minimum elevation"),
    "T1_elevation_max_m": ("elevación máxima", "elevacion maxima", "maximum elevation"),
    "T1_slope_mean_deg": ("pendiente", "slope"),
    "T1_slope_min_deg": ("pendiente mínima", "pendiente minima", "minimum slope"),
    "T1_slope_max_deg": ("pendiente máxima", "pendiente maxima", "maximum slope"),
    "T1_relief_range_m": ("rango de relieve", "relief range"),
    "T1_coverage_percent": ("cobertura válida", "cobertura valida", "valid coverage"),
    "T1_resolution_m": ("resolución", "resolucion", "resolution"),
    "area_hectareas": ("área", "area", "hectáreas", "hectareas"),
    "perimeter_m": ("perímetro", "perimetro", "perimeter"),
    "H17": ("escenas candidatas", "candidate scenes"), "H18": ("observaciones válidas", "observaciones validas", "valid observations"),
    "H19": ("observaciones utilizadas", "observaciones usadas", "observations used"),
}

CHECKS: dict[str, dict[str, str | None]] = {
    "planetary_computer_catalog": {"status": "not_checked", "last_checked": None, "detail": "Sin comprobación explícita."},
    "planetary_computer_asset": {"status": "not_checked", "last_checked": None, "detail": "Sin comprobación explícita."},
    "nasa_power": {"status": "not_checked", "last_checked": None, "detail": "Sin comprobación explícita."},
    "mistral": {"status": "not_configured", "last_checked": None, "detail": "No hay una clave válida configurada."},
}
STORAGE_CHECK: dict[str, str | None] = {"status": "not_checked", "last_checked": None, "detail": "Sin comprobación explícita."}

verification_file = Path(__file__).with_name("verification_state.json")
if verification_file.exists():
    try:
        reported_checks = json.loads(verification_file.read_text(encoding="utf-8"))
        for name, result in reported_checks.items():
            if name in CHECKS and isinstance(result, dict):
                CHECKS[name].update(result)
    except (OSError, ValueError):
        pass


def mistral_is_configured() -> bool:
    value = settings.mistral_api_key
    if not value:
        return False
    return not any(marker in value.upper() for marker in ("PEGAR", "TU_", "PLACEHOLDER", "CAMBIAR"))


def classify_error(error: Exception) -> tuple[str, str]:
    if isinstance(error, httpx.TimeoutException):
        return "timeout", "La comprobación agotó el tiempo de espera."
    if isinstance(error, httpx.HTTPStatusError):
        return "error", f"El servicio respondió HTTP {error.response.status_code}."
    if isinstance(error, httpx.RequestError):
        return "error", "No se pudo alcanzar el servicio externo."
    if isinstance(error, ValueError):
        return "error", "La respuesta del servicio no tiene el formato esperado."
    return "error", "La comprobación falló sin exponer detalles internos."


def record_check(name: str, status: str, detail: str) -> dict[str, str | None]:
    entry = CHECKS[name]
    entry.update(status=status, last_checked=datetime.now(timezone.utc).isoformat(), detail=detail)
    return entry


def persist_analysis_result(parcela_id: str, result: dict[str, Any], parcel_version_id: str | None = None,
                           geometry_hash: str | None = None) -> str:
    analysis_id = secrets.token_urlsafe(32)
    created_at = datetime.now(timezone.utc)
    expires_at = created_at + timedelta(seconds=settings.analysis_result_ttl_seconds)
    storage.put_analysis_result(analysis_id, parcela_id, result, created_at, expires_at, ANALYSIS_SCHEMA_VERSION,
                                parcel_version_id, geometry_hash)
    return analysis_id


def dependency_state(configured: bool, probe: bool, probe_fn: Any) -> dict[str, str]:
    if not configured:
        return {"status": "not_configured"}
    if not probe:
        return {"status": "configured_not_checked"}
    try:
        probe_fn()
        return {"status": "available"}
    except Exception:
        return {"status": "temporarily_unavailable"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, Any]:
    storage_ok = storage.is_available()
    STORAGE_CHECK.update(
        status="ok" if storage_ok else "error",
        last_checked=datetime.now(timezone.utc).isoformat(),
        detail="Almacenamiento local disponible." if storage_ok else "No se pudo abrir SQLite.",
    )
    mistral_state = CHECKS["mistral"].copy()
    if mistral_is_configured() and mistral_state["last_checked"] is None:
        mistral_state.update(status="not_checked", detail="Clave presente; falta una comprobación explícita.")
    return {
        "status": "ready" if storage_ok else "not_ready",
        "dependencies": {
            "storage": STORAGE_CHECK.copy(),
            "planetary_computer_catalog": CHECKS["planetary_computer_catalog"].copy(),
            "planetary_computer_asset": CHECKS["planetary_computer_asset"].copy(),
            "nasa_power": CHECKS["nasa_power"].copy(),
            "mistral": mistral_state,
        },
        "limits": {"stac_max_items": settings.stac_max_items, **mistral.budget()},
    }


@app.post("/analizar")
def analyze(request: AnalysisRequest) -> dict[str, Any]:
    logger.info("ANALIZAR %s: max_items=%s workers=%s overview=%s cloud_filter=%s",
                request.parcela_id, settings.analysis_max_items, settings.analysis_download_workers,
                settings.analysis_use_overview, settings.analysis_cloud_cover_max)
    parcel_service = ParcelService(storage)
    try:
        if request.parcel_version_id:
            version = storage.get_parcel_version_by_id(request.parcel_version_id)
            if version is None or version["parcel_id"] != request.parcela_id:
                raise ValueError("La versión geométrica no existe o no pertenece a la parcela indicada.")
            requested_geometry = validate_parcel(request.geometria)
            if requested_geometry.geometry_hash != version["geometry_hash"]:
                raise ValueError("La geometría visible no coincide con la versión geométrica indicada; vuelve a guardar o selecciona la parcela actualizada.")
            geometry = json.loads(version["geometry_json"])
        else:
            geometry = request.geometria
            version = parcel_service.ensure_current(request.parcela_id, geometry, request.parcela_id)
        parcel = validate_parcel(geometry)
    except (ValueError, json.JSONDecodeError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    resolution_info = resolution_metadata(parcel.area_hectares)
    params = {
        "version_algoritmo": ALGORITHM_VERSION,
        "coleccion_optica": "sentinel-2-l2a",
        "mascara_scl_excluida": [0, 1, 3, 8, 9, 10, 11],
        "umbral_pixeles_validos": 20.0,
        "valid_pixel_threshold": 20.0,
        "criterio_nubosidad": f"eo:cloud_cover < {settings.analysis_cloud_cover_max:g}",
        "max_items_historico": settings.analysis_max_items,
        "cloud_cover_max": settings.analysis_cloud_cover_max,
        "indices": ["NDVI", "GNDVI", "NDRE", "EVI"],
        **resolution_info,
        "crs_destino": "EPSG:9377",
        "metodo_remuestreo_10m": "average",
        "metodo_remuestreo_scl": "nearest",
    }
    cache_key = "|".join((request.parcela_id, parcel.geometry_hash, request.fecha_inicio.isoformat(),
                           request.fecha_fin.isoformat(), canonical_parameters(params)))
    params["artifact_key"] = hashlib.sha256(cache_key.encode()).hexdigest()[:32]
    cached = storage.get_cached_analysis(cache_key)
    if cached:
        result = json.loads(cached)
        if settings.territorial_dem_enabled and not result.get("territorial_context"):
            result["territorial_context"] = territorial.analyze(geometry)
        elif settings.administrative_enabled and territorial.administrative_service and isinstance(result.get("territorial_context"), dict) and not result["territorial_context"].get("administrative"):
            # Enrich old cached analyses without recalculating Sentinel-2 or DEM.
            result["territorial_context"]["administrative"] = territorial.administrative_service.resolve(geometry)
        result["parametros_analisis"] = {**result["parametros_analisis"], "cache": "hit"}
        try:
            analysis_id = persist_analysis_result(request.parcela_id, result, version["version_id"], version["geometry_hash"])
        except Exception as error:
            logger.exception("No se pudo persistir el análisis recuperado de caché: %s", type(error).__name__)
            raise HTTPException(status_code=503, detail="No fue posible guardar el resultado del análisis.") from error
        return {**result, "analysis_id": analysis_id}
    context = AnalysisContext(parcel, request.parcela_id, request.fecha_inicio, request.fecha_fin, request.cultivo, params, artifact_store.save_indices)
    try:
        result = analyze_context(context, planetary)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=503, detail="No fue posible consultar las fuentes geoespaciales.") from error
    if settings.territorial_dem_enabled:
        result["territorial_context"] = territorial.analyze(geometry)
    result["parametros_analisis"]["cache"] = "miss"
    storage.put_cached_analysis(cache_key, json.dumps(result, ensure_ascii=False))
    try:
        analysis_id = persist_analysis_result(request.parcela_id, result, version["version_id"], version["geometry_hash"])
    except Exception as error:
        logger.exception("No se pudo persistir el análisis: %s", type(error).__name__)
        raise HTTPException(status_code=503, detail="No fue posible guardar el resultado del análisis.") from error
    return {**result, "analysis_id": analysis_id}


class ExplanationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_id: str
    idioma: str = "es-CO"


class ExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analysis_id: str
    format: str
    indicator: str | None = "NDVI"


class ParcelCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parcel_id: str | None = None
    name: str = "Parcela"
    geometry: dict[str, Any]


class ParcelVersionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    geometry: dict[str, Any]
    name: str | None = None
    expected_geometry_hash: str | None = None


def _parcel_or_404(parcel_id: str) -> dict:
    parcel = storage.get_parcel(parcel_id)
    if parcel is None:
        raise HTTPException(status_code=404, detail="La parcela solicitada no existe.")
    return parcel


def _version_or_404(parcel_id: str, version_id: str) -> dict:
    version = storage.get_parcel_version_by_id(version_id)
    if version is None or version["parcel_id"] != parcel_id:
        raise HTTPException(status_code=404, detail="La versión geométrica solicitada no existe.")
    return version


@app.post("/parcelas")
def create_parcel(request: ParcelCreateRequest) -> dict[str, Any]:
    service = ParcelService(storage)
    parcel_id = request.parcel_id or service.create_id()
    try:
        version = service.save_version(parcel_id, request.geometry, request.name)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    parcel = _parcel_or_404(parcel_id)
    return service.response(parcel, version)


@app.get("/parcelas")
def list_parcels() -> list[dict]:
    return storage.list_parcels()


@app.get("/parcelas/{parcel_id}")
def get_parcel(parcel_id: str) -> dict[str, Any]:
    parcel = _parcel_or_404(parcel_id)
    version = storage.get_parcel_version(parcel_id, parcel["current_version_number"])
    return ParcelService(storage).response(parcel, version)


@app.get("/parcelas/{parcel_id}/versiones")
def list_parcel_versions(parcel_id: str) -> list[dict]:
    _parcel_or_404(parcel_id)
    return storage.list_parcel_versions(parcel_id)


@app.get("/parcelas/{parcel_id}/versiones/{version_id}")
def get_parcel_version(parcel_id: str, version_id: str) -> dict[str, Any]:
    version = _version_or_404(parcel_id, version_id)
    return version


@app.post("/parcelas/{parcel_id}/versiones")
def create_parcel_version(parcel_id: str, request: ParcelVersionRequest) -> dict[str, Any]:
    parcel = _parcel_or_404(parcel_id)
    try:
        version = ParcelService(storage).save_version(parcel_id, request.geometry, request.name or parcel["name"], request.expected_geometry_hash)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return version


@app.get("/parcelas/{parcel_id}/geojson")
def download_parcel_geojson(parcel_id: str, version_id: str | None = None):
    parcel = _parcel_or_404(parcel_id)
    version = storage.get_parcel_version_by_id(version_id) if version_id else storage.get_parcel_version(parcel_id, parcel["current_version_number"])
    if version is None or version["parcel_id"] != parcel_id:
        raise HTTPException(status_code=404, detail="La versión geométrica solicitada no existe.")
    payload = json.dumps(ParcelService(storage).as_geojson(version), ensure_ascii=False, indent=2).encode("utf-8")
    from fastapi.responses import Response
    return Response(content=payload, media_type="application/geo+json",
                    headers={"Content-Disposition": f'attachment; filename="{parcel_id}-v{version["version_number"]}.geojson"'})


SYSTEM_EXPLANATION_PROMPT = ("Eres un asistente agronómico para pequeños productores. Explica los resultados del análisis "
    "satelital en lenguaje sencillo. NO inventes cifras, fechas ni fuentes. Usa únicamente los valores del contexto. "
    "NO diagnostiques enfermedades. NO recomiendes cantidades exactas de riego. NO afirmes causalidad no demostrada. "
    "Si falta un dato, di que no hay evidencia suficiente. Cada factor debe estar respaldado por un identificador de hecho del contexto.")


def _facts(result: dict[str, Any], conditions: list[str]) -> dict[str, Any]:
    facts = {
        "H1": result.get("ndvi_medio"), "H2": result.get("vci_medio"),
        "H3": result.get("anomalia_ndvi_porcentaje"), "H4": result.get("fecha_ultima_observacion"),
        "H5": result.get("porcentaje_pixeles_validos"), "H6": result.get("precipitacion_30_dias"),
        "H7": result.get("anomalia_precipitacion"), "H10": conditions,
        "H11": result.get("calidad_datos"),
        "H12": result.get("gndvi_medio"), "H13": result.get("ndre_medio"),
        "H14": result.get("evi_medio"), "H15": result.get("precipitacion_60_dias"),
        "H16": result.get("precipitacion_90_dias"),
    }
    sources = result.get("fuentes") or []
    optical_source = next((source for source in sources if isinstance(source, dict) and source.get("coleccion")), {})
    facts.update({
        "H17": optical_source.get("escenas_candidatas"),
        "H18": optical_source.get("observaciones_validas"),
        "H19": optical_source.get("observaciones_utilizadas"),
        "H20": optical_source.get("periodo_historico"),
    })
    radar = result.get("indicadores_radar") or {}
    vv = radar.get("vv", {}) if isinstance(radar, dict) else {}
    vh = radar.get("vh", {}) if isinstance(radar, dict) else {}
    if result.get("respaldo_radar") and vv.get("cambio_db") is not None:
        facts["H8"] = vv.get("cambio_db")
    if result.get("respaldo_radar") and vh.get("cambio_db") is not None:
        facts["H9"] = vh.get("cambio_db")
    return {key: value for key, value in facts.items() if value is not None}


def _assistant_context(stored: dict[str, Any], result: dict[str, Any], fire_result: dict[str, Any] | None = None, audiencia: str = "productor") -> dict[str, Any]:
    calculated = calculate_priority(result)
    facts = _facts(result, calculated["condiciones_activadas"])
    facts.update({"area_hectareas": result.get("area_hectareas"), "parcel_version_id": stored.get("parcel_version_id"),
                  "geometry_hash": stored.get("geometry_hash")})
    territorial = result.get("territorial_context") or {}
    territory_layers = territorial.get("layers") if isinstance(territorial, dict) else []
    territory_layers = territory_layers if isinstance(territory_layers, list) else []
    integrated_layers = [layer for layer in territory_layers if isinstance(layer, dict) and layer.get("status") == "integrada"]
    administrative = territorial.get("administrative") if isinstance(territorial, dict) else None
    if isinstance(administrative, dict) and administrative.get("administrative_status") == "identificada":
        facts["T0_municipality"] = administrative.get("municipality")
        facts["T0_department"] = administrative.get("department")
        facts["T0_country"] = administrative.get("country")
    for layer_index, layer in enumerate(integrated_layers, start=1):
        indicators = layer.get("indicators") or {}
        for key, value in indicators.items():
            if value is not None:
                facts[f"T{layer_index}_{key}"] = value
        # Layer-level metadata is evidence too. In particular, the DEM
        # resolution and valid coverage can be cited by Gemini and must be
        # available to the numeric validator under stable fact keys.
        for key, value in (("resolution_m", layer.get("resolution_m")),
                           ("coverage_percent", layer.get("valid_coverage_percent"))):
            if value is not None:
                facts[f"T{layer_index}_{key}"] = value
        producer_context = layer.get("producer_context") or []
        if producer_context:
            facts[f"T{layer_index}_producer_context"] = producer_context
    facts = {key: value for key, value in facts.items() if value is not None}
    facts.update({
        "M1_ndvi_formula": "NDVI = (B08 - B04) / (B08 + B04)",
        "M2_gndvi_formula": "GNDVI = (B08 - B03) / (B08 + B03)",
        "M3_ndre_formula": "NDRE = (B8A - B05) / (B8A + B05)",
        "M4_evi_formula": "EVI = 2.5 * (B08 - B04) / (B08 + 6*B04 - 7.5*B02 + 1)",
    })
    evidence_catalog = {
        "H1": {"nombre": "NDVI medio", "unidad": "adimensional", "fuente": "Sentinel-2 L2A", "periodo": result.get("fecha_ultima_observacion")},
        "H5": {"nombre": "píxeles válidos", "unidad": "% de la parcela", "fuente": "Sentinel-2 L2A + máscara SCL", "periodo": result.get("fecha_ultima_observacion")},
        "H6": {"nombre": "lluvia acumulada", "unidad": "mm regionales", "fuente": "NASA POWER", "periodo": "ventana disponible"},
        "H11": {"nombre": "calidad de datos", "unidad": "categoría", "fuente": "controles de TerraVida", "periodo": result.get("fecha_ultima_observacion")},
        "T1_elevation_mean_m": {"nombre": "elevación media", "unidad": "m", "fuente": "Copernicus DEM GLO-30", "periodo": "cobertura del DEM"},
        "T1_slope_mean_deg": {"nombre": "pendiente media", "unidad": "grados", "fuente": "Copernicus DEM GLO-30", "periodo": "cobertura del DEM"},
        "T0_municipality": {"nombre": "municipio", "unidad": "nombre administrativo", "fuente": "DANE MGN 2024", "periodo": "versión de la fuente"},
        "T0_department": {"nombre": "departamento", "unidad": "nombre administrativo", "fuente": "DANE MGN 2024", "periodo": "versión de la fuente"},
        "M1_ndvi_formula": {"nombre": "fórmula NDVI", "unidad": "metodológica", "fuente": "metodología TerraVida", "periodo": "versión del algoritmo"},
        "M2_gndvi_formula": {"nombre": "fórmula GNDVI", "unidad": "metodológica", "fuente": "metodología TerraVida", "periodo": "versión del algoritmo"},
        "M3_ndre_formula": {"nombre": "fórmula NDRE", "unidad": "metodológica", "fuente": "metodología TerraVida", "periodo": "versión del algoritmo"},
        "M4_evi_formula": {"nombre": "fórmula EVI", "unidad": "metodológica", "fuente": "metodología TerraVida", "periodo": "versión del algoritmo"},
    }
    source_names = [source.get("fuente") for source in result.get("fuentes", []) if isinstance(source, dict) and source.get("fuente")]
    fire_context: dict[str, Any] = {"available": False, "analysis_id": None, "indicators": {}, "limitations": []}
    if isinstance(fire_result, dict):
        fire_indices = fire_result.get("indices") if isinstance(fire_result.get("indices"), dict) else {}
        fire_facts = {"F1": fire_result.get("fecha_pre"), "F2": fire_result.get("fecha_post"),
                      "F3": fire_result.get("coverage_valid_percent"), "F4": fire_result.get("pixels_inside"),
                      "F5": fire_result.get("pixels_valid"), "F6": fire_result.get("cloud_cover_pre"),
                      "F7": fire_result.get("cloud_cover_post")}
        for key, index_name in (("F8", "nbr_pre"), ("F9", "nbr_post"), ("F10", "dnbr"), ("F11", "rdnbr"), ("F12", "rbr")):
            value = fire_indices.get(index_name, {}).get("mean") if isinstance(fire_indices.get(index_name), dict) else None
            fire_facts[key] = value
        facts.update({key: value for key, value in fire_facts.items() if value is not None})
        fire_context = {"available": True, "analysis_id": fire_result.get("fire_analysis_id"),
                        "dates": {"before": fire_result.get("fecha_pre"), "after": fire_result.get("fecha_post")},
                        "indicators": fire_indices, "valid_coverage": fire_result.get("coverage_valid_percent"),
                        "sources": fire_result.get("sources", []), "limitations": fire_result.get("limitations", [])}
        source_names.extend(fire_result.get("sources", []))
    territorial_source = integrated_layers[0] if integrated_layers else None
    return {
        "analysis_id": stored.get("analysis_id"),
        "audiencia": audiencia,
        "parcel": {"id": stored["parcela_id"], "geometry_version": stored.get("parcel_version_id"), "geometry_hash": stored.get("geometry_hash")},
        "observation": {"date": result.get("fecha_ultima_observacion"), "sensor": "Sentinel-2 L2A" if source_names else None,
                        "indices": {key: result.get(key) for key in ("ndvi_medio", "gndvi_medio", "ndre_medio", "evi_medio", "vci_medio", "anomalia_ndvi_porcentaje")},
                        "quality": {"calidad_datos": result.get("calidad_datos"), "porcentaje_pixeles_validos": result.get("porcentaje_pixeles_validos")}},
        "temporal_change": {"available": False, "indicators": {}},
        "fire_analysis": fire_context,
        "territorial_context": {
            "available": bool(integrated_layers),
            "administrative": territorial.get("administrative") if isinstance(territorial, dict) else None,
            "source": territorial_source.get("name") if territorial_source else None,
            "resolution_m": territorial_source.get("resolution_m") if territorial_source else None,
            "layers": integrated_layers,
            "limitations": territorial.get("limitations", []) if isinstance(territorial, dict) else [],
        },
        "facts": facts,
        "evidence_catalog": {key: value for key, value in evidence_catalog.items() if key in facts},
        "limitations": [*result.get("limitaciones", []), *fire_context.get("limitations", []),
                        *(territorial.get("limitations", []) if isinstance(territorial, dict) else [])],
        "sources": source_names,
    }


def _assistant_numbers(value: Any) -> set[str]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        # Gemini may present the same stored measurement with a different
        # number of decimal places. Keep the evidence check strict while
        # accepting ordinary display rounding of the verified value.
        return {
            str(value), f"{value:g}", f"{value:.8f}", f"{value:.7f}",
            f"{value:.6f}", f"{value:.5f}", f"{value:.4f}", f"{value:.3f}",
            f"{value:.2f}", f"{value:.1f}",
        }
    if isinstance(value, str):
        return {number.replace(",", ".") for number in ASSISTANT_NUMBER_RE.findall(value)}
    if isinstance(value, dict):
        output: set[str] = set()
        for item in value.values():
            output |= _assistant_numbers(item)
        return output
    if isinstance(value, list):
        output: set[str] = set()
        for item in value:
            output |= _assistant_numbers(item)
        return output
    return set()


def _assistant_numeric_claims(text: str) -> list[tuple[str, float, int, int]]:
    claims = []
    for match in ASSISTANT_NUMBER_RE.finditer(text):
        token = match.group(0).replace(",", ".")
        try:
            claims.append((token, float(token), match.start(), match.end()))
        except ValueError:
            continue
    return claims


def _assistant_claim_labels(text: str, start: int, end: int) -> set[str]:
    window = text[max(0, start - 20):min(len(text), end + 20)].lower()
    return {
        key for key, labels in ASSISTANT_FACT_LABELS.items()
        if any(re.search(rf"(?<![a-záéíóúü]){re.escape(label)}(?![a-záéíóúü])", window) for label in labels)
    }


def _assistant_is_temporal_quantity(text: str, start: int, end: int) -> bool:
    """Return whether a number is being used as a time-window length.

    Limitations can contain phrases such as "30 días disponibles" next to
    rainfall terms. Those numbers describe the observation window, not the
    measured rainfall amount, so they must not be matched to H6/H15/H16.
    """
    window = text[max(0, start - 12):min(len(text), end + 16)].lower()
    return bool(re.search(r"\b(?:d[ií]as?|days?)\b", window))


def _assistant_numeric_fact_matches(number: float, facts: dict[str, Any], labels: set[str]) -> list[str]:
    candidates = labels or set(ASSISTANT_NUMERIC_TOLERANCES)
    matches = []
    for key in candidates:
        value = facts.get(key)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        tolerance = ASSISTANT_NUMERIC_TOLERANCES.get(key)
        if tolerance is None:
            if any(part in key for part in ("elevation", "relief")):
                tolerance = 1.0
            elif "slope" in key:
                tolerance = 0.1
            elif any(part in key for part in ("precipitacion", "rain", "coverage", "percent")):
                tolerance = 0.05
        if tolerance is not None and abs(number - float(value)) <= tolerance:
            matches.append(key)
    return matches


def _validate_assistant_response(candidate: AssistantResponse, context: dict[str, Any]) -> AssistantResponse:
    allowed = set(context["facts"])
    if any(reference not in allowed for reference in candidate.evidencias_utilizadas):
        raise ValueError("referencia de evidencia inexistente")
    text = " ".join([candidate.respuesta, *candidate.que_observar_en_campo, *candidate.limitaciones, *candidate.que_no_puede_concluir]).lower()
    prohibited = ("tiene una enfermedad", "está enfermo", "tiene hongo", "tiene plaga", "la causa es", "has a disease", "has fungus", "has a pest", "the cause is")
    if any(phrase in text for phrase in prohibited):
        raise ValueError("contiene una afirmación o recomendación no permitida")
    regional_rain_claims = (
        "la parcela recibió", "lluvia de la parcela", "precipitación de la parcela", "llovió en la parcela",
        "rainfall on the plot", "the plot received", "rain on the plot",
    )
    if "H6" in allowed and any(phrase in text for phrase in regional_rain_claims):
        raise ValueError("NASA POWER es contexto regional, no lluvia medida en la parcela")
    future_sources = ("landsat", "mapbiomas", "openstreetmap", "vías", "vias", "ríos", "rios", "geología", "geologia", "hidrogeología", "hidrogeologia")
    source_denial = ("no está integrado", "no esta integrado", "no se usa", "no está disponible", "no esta disponible", "fuente futura", "future source", "not integrated", "not available")
    if any(source in text for source in future_sources) and not any(denial in text for denial in source_denial):
        raise ValueError("usa una fuente que TerraVida no tiene integrada")
    unsupported_actions = ("fertilizante", "fungicida", "herbicida", "insecticida", "tratamiento", "dosis de riego", "cantidad de riego")
    action_verbs = ("aplica", "aplicar", "aplique", "fumiga", "fumigar", "fertiliza", "fertilizar", "riega", "regar")
    if any(verb in text and action in text for verb in action_verbs for action in unsupported_actions):
        if not any(denial in text for denial in ("no recomiendo", "no recomienda", "no se recomienda", "no puede", "no puedo", "sin recomendar", "do not recommend", "cannot recommend")):
            raise ValueError("contiene una recomendación agronómica no respaldada")
    trusted_values = [context["facts"], context.get("observation", {}), context.get("parcel", {}).get("id", "")]
    trusted_values.extend(context.get("limitations", []))
    allowed_numbers: set[str] = set()
    for trusted_value in trusted_values:
        for number in _assistant_numbers(trusted_value):
            normalized = number.replace(",", ".")
            allowed_numbers.add(normalized)
            allowed_numbers.add(normalized.lstrip("+-"))
    for token, number, start, end in _assistant_numeric_claims(text):
        labels = _assistant_claim_labels(text, start, end)
        label_numbers = set()
        for label in labels:
            label_numbers |= _assistant_numbers(context["facts"].get(label))
        if token.startswith("-") and token in allowed_numbers:
            continue
        if labels and (token in label_numbers or token.lstrip("+-") in label_numbers):
            continue
        if (token in allowed_numbers or token.lstrip("+-") in allowed_numbers) and _assistant_is_temporal_quantity(text, start, end):
            continue
        if not labels and (token in allowed_numbers or token.lstrip("+-") in allowed_numbers):
            continue
        matches = _assistant_numeric_fact_matches(number, context["facts"], labels)
        if len(matches) != 1:
            raise ValueError(f"cifra no respaldada: {token}")
    unit_claims = ((("ndvi", "gndvi", "ndre", "evi", "vci"), ("mm", "milímetros", "milimetros", "grados", "degrees")), (("pendiente", "slope"), ("mm", "milímetros", "milimetros")), (("elevación", "elevacion", "elevation"), ("mm", "porcentaje", "%")))
    for labels, units in unit_claims:
        for label in labels:
            for match in re.finditer(re.escape(label), text):
                local_context = text[max(0, match.start() - 32):match.end() + 32]
                if any(unit in local_context for unit in units):
                    raise ValueError("unidad incompatible con el indicador citado")
    return candidate


def _assistant_fallback(context: dict[str, Any], idioma: str) -> AssistantResponse:
    facts = context["facts"]
    fire = context.get("fire_analysis") or {}
    if fire.get("available"):
        dnbr = facts.get("F10")
        if idioma == "en":
            response = "TerraVida compared the same plot before and after the selected dates. "
            response += f"The calculated mean dNBR is {dnbr:.3f}" if isinstance(dnbr, (int, float)) else "A mean dNBR value is not available"
            response += ". This is a spectral change signal, not proof of a fire."
            observe = ["Do not enter smoke or flames. Follow local authorities and use a previously identified safe route away from the fire.", "Compare both dates with the ground and report an active fire to the local emergency service."]
            limitations = ["TerraVida does not calculate an evacuation route or confirm that a road is safe.", *context["limitations"]]
            cannot = ["It cannot confirm a fire, estimate danger to people, or replace instructions from emergency authorities."]
        else:
            response = "TerraVida comparó la misma parcela antes y después de las fechas elegidas. "
            response += f"El dNBR medio calculado es {dnbr:.3f}" if isinstance(dnbr, (int, float)) else "No hay un valor medio de dNBR disponible"
            response += ". Es una señal de cambio en la imagen, no una prueba de incendio."
            observe = ["No entres al humo ni al fuego. Sigue a las autoridades y usa una ruta segura previamente identificada, alejándote del incendio.", "Compara las dos fechas con el terreno y reporta un incendio activo al servicio local de emergencias."]
            limitations = ["TerraVida no calcula una ruta de evacuación ni confirma que una vía esté segura.", *context["limitations"]]
            cannot = ["No puede confirmar un incendio, calcular el peligro para las personas ni reemplazar las instrucciones de las autoridades."]
        evidence = [key for key in ("F1", "F2", "F3", "F10") if key in facts]
        return AssistantResponse(respuesta=response, evidencias_utilizadas=evidence, que_observar_en_campo=observe, limitaciones=limitations[:6], que_no_puede_concluir=cannot)
    labels = [("NDVI", "H1"), ("GNDVI", "H12"), ("NDRE", "H13"), ("EVI", "H14")]
    available_indices = [f"{label}={facts[key]:.3f}" for label, key in labels if isinstance(facts.get(key), (int, float))]
    date = facts.get("H4") or "fecha no disponible"
    quality = facts.get("H11") or "no disponible"
    coverage = facts.get("H5")
    summary = ", ".join(available_indices) if available_indices else "no hay índices ópticos disponibles"
    slope = facts.get("T1_slope_mean_deg")
    elevation = facts.get("T1_elevation_mean_m")
    rain = facts.get("H6")
    if idioma == "en":
        response = f"For the observation on {date}, TerraVida has {summary}. The image quality for the plot is {quality}"
        if isinstance(coverage, (int, float)):
            response += f" and covers {coverage:.1f}% of the plot"
        if isinstance(slope, (int, float)):
            response += f". The available terrain context reports a mean slope of {slope:.3f} degrees"
            if isinstance(elevation, (int, float)):
                response += f" and mean elevation of {elevation:.3f} metres"
            response += "; these values describe relief and should be checked in the field"
        if isinstance(rain, (int, float)):
            response += f". NASA POWER provides regional rainfall context of {rain:.3f} mm, not a direct plot measurement"
        response += ". These are satellite observations, not an agronomic diagnosis."
        observe = ["Compare the observation date and the marked area with the plants you see in the field.", "Record differences between zones and ask a technical adviser for help if they persist."]
        limitations = ["The temporal reference is not available in this analysis.", *context["limitations"]]
        cannot = ["It cannot confirm a disease, a fire, or the cause of a spectral change."]
    else:
        response = f"Para la observación del {date}, TerraVida encontró {summary}. La calidad de la imagen para tu parcela es {quality}"
        if isinstance(coverage, (int, float)):
            response += f" y cubre el {coverage:.1f}% del terreno marcado"
        if isinstance(slope, (int, float)):
            response += f". El contexto del terreno reporta una pendiente media de {slope:.3f} grados"
            if isinstance(elevation, (int, float)):
                response += f" y una elevación media de {elevation:.3f} metros"
            response += "; estos valores describen el relieve y conviene compararlos con lo que ves en campo"
        if isinstance(rain, (int, float)):
            response += f". NASA POWER aporta un contexto regional de lluvia de {rain:.3f} mm, no una medición directa de la parcela"
        response += ". Son observaciones satelitales, no un diagnóstico agronómico."
        observe = ["Compara la fecha y el área señalada con las plantas que ves en campo.", "Anota diferencias entre zonas, como hojas con distinto color, lugares donde haya menos plantas o el cultivo se vea más despejado, y pide apoyo técnico si persisten."]
        limitations = ["Este análisis no tiene una referencia temporal suficiente para comparar.", *context["limitations"]]
        cannot = ["No puede confirmar una enfermedad, un incendio ni la causa de un cambio espectral."]
    evidence = [key for key in ("H1", "H4", "H5", "H11", "H6", "T1_slope_mean_deg", "T1_elevation_mean_m") if key in facts]
    return AssistantResponse(respuesta=response, evidencias_utilizadas=evidence, que_observar_en_campo=observe, limitaciones=limitations[:6], que_no_puede_concluir=cannot)


@app.post("/analisis/{analysis_id}/preguntar")
def ask_analysis(analysis_id: str, request: AssistantQuestionRequest) -> dict[str, Any]:
    if not ANALYSIS_ID_RE.fullmatch(analysis_id):
        raise HTTPException(status_code=422, detail="analysis_id no tiene un formato válido.")
    retrieval_status, stored = storage.get_analysis_result(analysis_id)
    if retrieval_status == "not_found":
        raise HTTPException(status_code=404, detail="El análisis solicitado no existe.")
    if retrieval_status == "expired":
        raise HTTPException(status_code=410, detail="El análisis solicitado expiró; ejecuta un nuevo análisis.")
    if retrieval_status != "ok" or stored is None:
        raise HTTPException(status_code=500, detail="El resultado del análisis no está disponible.")
    try:
        result = AnalysisResponse.model_validate(stored["result"]).model_dump()
    except Exception as error:
        raise HTTPException(status_code=500, detail="El resultado del análisis no es compatible.") from error
    stored["analysis_id"] = analysis_id
    fire_result = None
    if request.fire_analysis_id:
        fire_result = storage.get_fire_analysis(request.fire_analysis_id)
        if fire_result is None or fire_result.get("parcela_id") != stored.get("parcela_id") or fire_result.get("parcel_version_id") != stored.get("parcel_version_id"):
            raise HTTPException(status_code=404, detail="El análisis de incendio no existe o no pertenece a esta parcela.")
        fire_result = {**fire_result.get("result", {}), "fire_analysis_id": request.fire_analysis_id}
    context = _assistant_context(stored, result, fire_result, request.audiencia)
    requested = settings.llm_provider
    started = time.perf_counter()
    response = None
    provider_used = "plantilla"
    call_status = "not_configured"
    validation_status = "fallback"
    failure_detail = None
    if requested == "gemini" and settings.gemini_enabled and gemini.is_available():
        try:
            response = _validate_assistant_response(gemini.complete_assistant(context, request.pregunta, request.idioma), context)
            provider_used, call_status, validation_status = "gemini", "accepted", "accepted"
        except Exception as error:
            call_status, failure_detail = "failed", f"{type(error).__name__}: {error}"
            logger.warning("Asistente Gemini rechazado para %s: %s", analysis_id, failure_detail)
    elif requested == "mistral" and settings.mistral_enabled and mistral.configured:
        try:
            schema = {"type": "json_schema", "json_schema": {"name": "AssistantResponse", "schema": AssistantResponse.model_json_schema(), "strict": True}}
            raw = mistral.complete("Responde solo con JSON. Usa únicamente el contexto y no diagnostiques ni inventes datos.", json.dumps({"context": context, "question": request.pregunta, "idioma": request.idioma}, ensure_ascii=False), response_format=schema)
            content = raw.get("choices", [{}])[0].get("message", {}).get("content")
            response = _validate_assistant_response(AssistantResponse.model_validate(json.loads(content) if isinstance(content, str) else content), context)
            provider_used, call_status, validation_status = "mistral", "accepted", "accepted"
        except Exception as error:
            call_status, failure_detail = "failed", f"{type(error).__name__}: {error}"
            logger.warning("Asistente Mistral rechazado para %s: %s", analysis_id, failure_detail)
    if response is None:
        response = _validate_assistant_response(_assistant_fallback(context, request.idioma), context)
    query_id = str(uuid.uuid4())
    latency_ms = int((time.perf_counter() - started) * 1000)
    storage.put_assistant_query({"query_id": query_id, "analysis_id": analysis_id, "parcela_id": stored["parcela_id"],
        "parcel_version_id": stored.get("parcel_version_id"), "question": request.pregunta, "provider_requested": requested,
        "provider_used": provider_used, "call_status": call_status, "validation_status": validation_status,
        "evidence_json": json.dumps(response.evidencias_utilizadas, ensure_ascii=False), "result_json": json.dumps(response.model_dump(), ensure_ascii=False),
        "created_at": datetime.now(timezone.utc).isoformat(), "latency_ms": latency_ms, "provider_error": failure_detail})
    return {"query_id": query_id, "analysis_id": analysis_id, "respuesta": response.model_dump(), "origen": provider_used,
            "validacion": validation_status, "estado": "respuesta_disponible" if provider_used != "plantilla" else "alternativa_determinista",
            "capacidades": {"observacion": True, "comparacion_temporal": context["temporal_change"]["available"],
                            "incendios": context["fire_analysis"]["available"], "territorio": context["territorial_context"]["available"]},
            "datos_utilizados": {"analysis_id": analysis_id, "parcela_id": stored["parcela_id"], "parcel_version_id": stored.get("parcel_version_id"),
                                 "geometry_hash": stored.get("geometry_hash"), "audiencia": request.audiencia, "facts": context["facts"],
                                 "evidence_catalog": context["evidence_catalog"], "sources": context["sources"], "limitations": context["limitations"]},
            "provider_error": failure_detail}


def _fallback(priority: str) -> ExplicacionAlerta:
    if priority == "alta":
        return ExplicacionAlerta(accion_recomendada="Revisa tu parcela esta semana. Los datos muestran cambios que pueden afectar el cultivo.", factores_explicados=["El vigor del cultivo fue más bajo que el habitual en esta época.", "Las lluvias recientes fueron menores a lo normal para la zona."], nivel_confianza="media", necesita_inspeccion=True, referencias_hechos=[])
    if priority == "media":
        return ExplicacionAlerta(accion_recomendada="Conviene revisar tu parcela durante las próximas dos semanas.", factores_explicados=["Hay una señal que merece observación en campo."], nivel_confianza="baja", necesita_inspeccion=True, referencias_hechos=[])
    if priority == "baja":
        return ExplicacionAlerta(accion_recomendada="Sigue observando tu parcela con normalidad.", factores_explicados=["No se activaron las reglas experimentales de alerta."], nivel_confianza="media", necesita_inspeccion=False, referencias_hechos=[])
    return ExplicacionAlerta(accion_recomendada="No tenemos datos suficientes para evaluar tu parcela en este momento. Vuelve a intentar en unos días.", factores_explicados=[], nivel_confianza="baja", necesita_inspeccion=False, referencias_hechos=[])


@app.post("/explicar")
def explain(request: ExplanationRequest) -> dict[str, Any]:
    if not ANALYSIS_ID_RE.fullmatch(request.analysis_id):
        raise HTTPException(status_code=422, detail="analysis_id no tiene un formato válido.")
    retrieval_status, stored = storage.get_analysis_result(request.analysis_id)
    if retrieval_status == "not_found":
        raise HTTPException(status_code=404, detail="El análisis solicitado no existe.")
    if retrieval_status == "expired":
        raise HTTPException(status_code=410, detail="El análisis solicitado expiró; ejecuta un nuevo análisis.")
    if retrieval_status in {"corrupt", "incompatible", "unavailable"} or stored is None:
        raise HTTPException(status_code=500, detail="El resultado del análisis no está disponible.")
    try:
        result = AnalysisResponse.model_validate(stored["result"]).model_dump()
    except Exception as error:
        logger.error("Resultado %s incompatible: %s", request.analysis_id, type(error).__name__)
        raise HTTPException(status_code=500, detail="El resultado del análisis no es compatible.") from error
    parcela_id = stored["parcela_id"]
    calculated = calculate_priority(result)
    facts = _facts(result, calculated["condiciones_activadas"])
    prompt_data = {"contexto_hechos": facts, "prioridad_calculada": calculated["prioridad"],
                   "condiciones_activadas": calculated["condiciones_activadas"], "idioma": request.idioma}
    schema = {"type": "json_schema", "json_schema": {"name": "ExplicacionAlerta", "schema": ExplicacionAlerta.model_json_schema(), "strict": True}}
    attempts: list[str] = []
    responses: list[str | None] = []
    final: ExplicacionAlerta | None = None
    origin = "plantilla"

    if settings.llm_provider == "gemini" and settings.gemini_enabled and gemini.is_available():
        for attempt in range(2):
            try:
                candidate = gemini.complete(facts, request.idioma, strict=attempt == 1)
                content = candidate.model_dump()
                final = validate_explanation(content, facts, calculated["prioridad"], request.idioma)
                attempts.append("aceptado")
                responses.append(json.dumps(content, ensure_ascii=False))
                origin = "gemini"
                break
            except Exception as error:
                attempts.append(f"rechazado - {str(error)[:160]}")
                responses.append(None)

    # A replaced service in tests is deliberately allowed through; production
    # Mistral additionally requires the explicit feature flag and API key.
    mistral_allowed = (not isinstance(mistral, MistralService)) or (settings.mistral_enabled and mistral.configured)
    if final is None and mistral_allowed:
        try:
            raw = mistral.complete(SYSTEM_EXPLANATION_PROMPT, json.dumps(prompt_data, ensure_ascii=False), response_format=schema)
            content = raw.get("choices", [{}])[0].get("message", {}).get("content")
            if isinstance(content, str):
                content = json.loads(content)
            final = validate_explanation(content, facts, calculated["prioridad"], request.idioma)
            attempts.append("aceptado")
            responses.append(json.dumps(content, ensure_ascii=False))
            origin = "mistral"
        except Exception as error:
            attempts.append(f"rechazado - {str(error)[:160]}")
            responses.append(None)
    fallback = final is None
    if fallback:
        final = _fallback(calculated["prioridad"])
    audit_id = str(uuid.uuid4())
    storage.put_llm_audit({"id": audit_id, "parcela_id": parcela_id, "fecha": datetime.now(timezone.utc).isoformat(),
                          "prioridad_calculada": calculated["prioridad"], "contexto_hechos_json": json.dumps(facts, ensure_ascii=False),
                          "respuesta_intento_1": responses[0] if responses else None, "validacion_intento_1": attempts[0] if attempts else None,
                          "respuesta_intento_2": responses[1] if len(responses) > 1 else None, "validacion_intento_2": attempts[1] if len(attempts) > 1 else "no_aplico",
                          "fallback_plantilla": int(fallback), "origen_final": "plantilla" if fallback else origin,
                          "analysis_id": request.analysis_id})
    return {"prioridad": calculated["prioridad"], "condiciones_activadas": calculated["condiciones_activadas"],
            "estado_evaluacion": calculated["estado_evaluacion"], "condicion_agronomica": calculated["condicion_agronomica"],
            "nota_evaluacion": calculated["nota_evaluacion"],
            "explicacion": {"origen": "plantilla" if fallback else origin, **final.model_dump()},
            "validacion": {"intento_1": attempts[0] if attempts else "no_aplico", "intento_2": attempts[1] if len(attempts) > 1 else "no_aplico", "fallback_plantilla": fallback},
            "auditoria_id": audit_id}


def _stored_analysis_or_error(analysis_id: str) -> dict[str, Any]:
    if not ANALYSIS_ID_RE.fullmatch(analysis_id):
        raise HTTPException(status_code=422, detail="analysis_id no tiene un formato válido.")
    retrieval_status, stored = storage.get_analysis_result(analysis_id)
    if retrieval_status == "not_found":
        raise HTTPException(status_code=404, detail="El análisis solicitado no existe.")
    if retrieval_status == "expired":
        raise HTTPException(status_code=410, detail="El análisis solicitado expiró; ejecuta un nuevo análisis.")
    if retrieval_status != "ok" or stored is None:
        raise HTTPException(status_code=500, detail="El resultado del análisis no está disponible.")
    try:
        stored["result"] = AnalysisResponse.model_validate(stored["result"]).model_dump()
    except Exception as error:
        logger.error("Resultado %s incompatible para exportación: %s", analysis_id, type(error).__name__)
        raise HTTPException(status_code=500, detail="El resultado del análisis no es compatible.") from error
    return stored


@app.get("/analisis/{analysis_id}/exportaciones")
def list_exports(analysis_id: str) -> dict[str, Any]:
    stored = _stored_analysis_or_error(analysis_id)
    service = ExportService(settings, storage)
    artifact_key = stored["result"].get("parametros_analisis", {}).get("artifact_key")
    available_indicators = [indicator for indicator in ("NDVI", "GNDVI", "NDRE", "EVI") if service.artifacts.indicator(artifact_key, indicator) is not None]
    if service.artifacts.rgb(artifact_key) is not None:
        available_indicators.append("RGB")
    return {"analysis_id": analysis_id, "available_formats": service.available_formats(stored["result"]),
            "available_indicators": available_indicators,
            "exports": storage.list_export_records(analysis_id)}


@app.post("/exportaciones")
def create_export(request: ExportRequest) -> dict[str, Any]:
    stored = _stored_analysis_or_error(request.analysis_id)
    if request.format not in EXPORT_FORMATS:
        raise HTTPException(status_code=422, detail="Formato de exportación no permitido.")
    service = ExportService(settings, storage)
    record = service.create(request.analysis_id, stored, request.format, request.indicator)
    return record


@app.get("/exportaciones/{export_id}")
def export_status(export_id: str) -> dict[str, Any]:
    if not ANALYSIS_ID_RE.fullmatch(export_id):
        raise HTTPException(status_code=422, detail="export_id no tiene un formato válido.")
    record = storage.get_export_record(export_id)
    if record is None:
        raise HTTPException(status_code=404, detail="La exportación solicitada no existe.")
    if datetime.fromisoformat(record["expires_at"]) <= datetime.now(timezone.utc):
        storage.update_export_record(export_id, status="expired")
        record["status"] = "expired"
        if record.get("filename"):
            try:
                ExportService(settings, storage).file_path(record).unlink(missing_ok=True)
            except ValueError:
                logger.error("Ruta inválida al limpiar la exportación expirada %s", export_id)
    return record


@app.get("/exportaciones/{export_id}/descargar")
def download_export(export_id: str):
    record = export_status(export_id)
    if record["status"] != "completed":
        raise HTTPException(status_code=410 if record["status"] == "expired" else 409, detail="La exportación no está disponible para descarga.")
    service = ExportService(settings, storage)
    try:
        path = service.file_path(record)
    except ValueError as error:
        raise HTTPException(status_code=500, detail="La ruta de exportación no es válida.") from error
    if not path.is_file():
        raise HTTPException(status_code=404, detail="El archivo de exportación ya no existe.")
    return FileResponse(path, media_type=record["mime_type"], filename=record["filename"])


@app.post("/incendios/analizar")
def analyze_fire(request: FireAnalysisRequest) -> dict[str, Any]:
    parcel_service = ParcelService(storage)
    try:
        version = storage.get_parcel_version_by_id(request.parcel_version_id) if request.parcel_version_id else None
        if version is None:
            version = parcel_service.ensure_current(request.parcela_id, request.geometria, request.parcela_id)
        else:
            requested_geometry = validate_parcel(request.geometria)
            if requested_geometry.geometry_hash != version["geometry_hash"]:
                raise ValueError("La geometría visible no coincide con la versión geométrica indicada; vuelve a guardar o selecciona la parcela actualizada.")
        geometry = json.loads(version["geometry_json"])
        if version and version["parcel_id"] != request.parcela_id:
            raise ValueError("La versión geométrica no pertenece a la parcela indicada.")
        parcel = validate_parcel(geometry)
        pair = planetary.fire_pair(parcel.geometry, request.fecha_pre_inicio, request.fecha_pre_fin,
                                   request.fecha_post_inicio, request.fecha_post_fin)
        pre = pair["pre"]; post = pair["post"]
        pre_metadata = pre["metadata"]; post_metadata = post["metadata"]
        if pre["nir"].shape != post["nir"].shape or pre["swir2"].shape != post["swir2"].shape:
            raise ValueError("Las observaciones pre y post no comparten dimensiones de cuadrícula.")
        if pre_metadata.get("crs") != post_metadata.get("crs") or pre_metadata.get("width") != post_metadata.get("width") or pre_metadata.get("height") != post_metadata.get("height"):
            raise ValueError("Las observaciones pre y post no comparten CRS o dimensiones de cuadrícula.")
        if not np.allclose(pre_metadata.get("transform", []), post_metadata.get("transform", []), rtol=0, atol=1e-9):
            raise ValueError("Las observaciones pre y post no comparten la misma transformación espacial.")
        indices = calculate_fire_indices(pre["nir"] / 10_000, pre["swir2"] / 10_000,
                                         post["nir"] / 10_000, post["swir2"] / 10_000)
        metadata = post_metadata
        geom_native = transform_geom("EPSG:4326", metadata["crs"], mapping(parcel.geometry))
        inside = geometry_mask([geom_native], out_shape=indices["dnbr"].shape,
                               transform=Affine(*metadata["transform"]), invert=True, all_touched=False)
        summary = summarize_fire_pair(indices, inside, {"crs": metadata["crs"], "resolution_m": metadata["transform"][0],
                                                        "source": "AWS Earth Search STAC / Sentinel-2 L2A"})
        preview = None
        if metadata.get("bounds"):
            bounds_wgs84 = transform_bounds(metadata["crs"], "EPSG:4326", *metadata["bounds"], densify_pts=21)
            preview_pre = render_spectral_preview(pre["nir"], pre["swir2"], inside)
            preview_post = render_spectral_preview(post["nir"], post["swir2"], inside)
            preview = {"type": "nir_swir2_spectral_clip", "bounds_wgs84": list(bounds_wgs84),
                       "pre_data_url": "data:image/png;base64," + base64.b64encode(preview_pre).decode("ascii"),
                       "post_data_url": "data:image/png;base64," + base64.b64encode(preview_post).decode("ascii")}
        result = {"parcela_id": request.parcela_id, "parcel_version_id": version["version_id"], "geometry_hash": version["geometry_hash"],
                  "area_hectareas": parcel.area_hectares, "fecha_pre": pre["date"], "fecha_post": post["date"],
                  "escena_pre": pre["scene_id"], "escena_post": post["scene_id"],
                  "cloud_cover_pre": pre["cloud_cover"], "cloud_cover_post": post["cloud_cover"],
                  "indices": summary["indices"], "pixels_inside": summary["pixels_inside"],
                  "pixels_valid": summary["pixels_valid"], "coverage_valid_percent": summary["coverage_valid_percent"],
                  "metadata": {**summary["metadata"], "grid_pre": pre_metadata, "grid_post": post_metadata}, "sources": ["AWS Earth Search STAC", "Sentinel-2 L2A"],
                  "parameters": {"nbr": "(NIR-SWIR2)/(NIR+SWIR2)", "dnbr": "NBR_pre-NBR_post",
                                 "rdnbr": "dNBR/sqrt(abs(NBR_pre/1000))", "rbr": "dNBR/(NBR_pre+1.001)",
                                 "reflectance_scale": 10000}, "limitations": [summary["limitation"]]}
        if preview is not None:
            result["preview"] = preview
        fire_id = secrets.token_urlsafe(32)
        storage.put_fire_analysis(fire_id, request.parcela_id, version["version_id"] if version else None, result, datetime.now(timezone.utc))
        return {"fire_analysis_id": fire_id, **result}
    except (ValueError, KeyError, json.JSONDecodeError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("El análisis de incendio falló: %s", type(error).__name__)
        raise HTTPException(status_code=503, detail="No fue posible obtener el par Sentinel-2 pre/post.") from error


@app.get("/incendios/{fire_analysis_id}")
def get_fire_analysis(fire_analysis_id: str) -> dict[str, Any]:
    result = storage.get_fire_analysis(fire_analysis_id)
    if result is None:
        raise HTTPException(status_code=404, detail="El análisis de incendio solicitado no existe.")
    return result


@app.post("/geodatos")
async def upload_geodata(request: Request, x_filename: str | None = Header(default=None)) -> dict[str, Any]:
    if not x_filename:
        raise HTTPException(status_code=422, detail="Debes enviar el nombre del archivo en X-Filename.")
    try:
        content = await request.body()
        return GeoDataService(settings).ingest(x_filename, content)
    except GeoDataError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        raise HTTPException(status_code=422, detail="No fue posible reconocer el archivo geoespacial.") from error


@app.get("/fuentes-geoespaciales")
def geospatial_sources() -> dict[str, Any]:
    return {"status": "catalogo_fase_1", "analysis_participation": "ninguna_fuente_integrada", "sources": list_sources(), "limitation": "La catalogación no consulta, descarga ni calcula estadísticas espaciales."}


@app.post("/admin/check/{dependency}")
def check_dependency(dependency: str, x_admin_token: str | None = Header(default=None)) -> dict[str, Any]:
    """Explicit, protected check. Never called by health, ready, or startup."""
    if not settings.admin_check_token or x_admin_token != settings.admin_check_token:
        raise HTTPException(status_code=403, detail="Comprobación administrativa no autorizada.")
    if dependency == "mistral" and not mistral_is_configured():
        return {"dependency": dependency, "result": record_check(dependency, "not_configured", "No hay una clave válida configurada.")}
    checks = {
        "planetary_computer_catalog": stac.probe,
        "nasa_power": weather.probe,
        "mistral": mistral.probe,
    }
    if dependency not in checks:
        raise HTTPException(status_code=404, detail="Dependencia no reconocida.")
    try:
        checks[dependency]()
        result = record_check(dependency, "ok", "Comprobación real exitosa.")
    except Exception as error:
        status, detail = classify_error(error)
        result = record_check(dependency, status, detail)
    return {"dependency": dependency, "result": result}

