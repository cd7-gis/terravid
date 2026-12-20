from datetime import datetime, timezone
import json
import uuid
import re
import secrets
import hashlib
import logging
import base64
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
from analysis.fires import calculate_fire_indices, summarize_fire_pair, render_spectral_preview
from rasterio.features import geometry_mask
from rasterio.transform import Affine
from rasterio.warp import transform_geom, transform_bounds
from shapely.geometry import mapping
from services.weather_service import WeatherService
from services.geodata_service import GeoDataError, GeoDataService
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

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept", "X-Filename"],
)
logger = logging.getLogger(__name__)
ANALYSIS_SCHEMA_VERSION = "1"
ANALYSIS_ID_RE = re.compile(r"^[A-Za-z0-9_-]{32,128}$")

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
    }
    radar = result.get("indicadores_radar") or {}
    vv = radar.get("vv", {}) if isinstance(radar, dict) else {}
    vh = radar.get("vh", {}) if isinstance(radar, dict) else {}
    if result.get("respaldo_radar") and vv.get("cambio_db") is not None:
        facts["H8"] = vv.get("cambio_db")
    if result.get("respaldo_radar") and vh.get("cambio_db") is not None:
        facts["H9"] = vh.get("cambio_db")
    return {key: value for key, value in facts.items() if value is not None}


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
    return {"analysis_id": analysis_id, "available_formats": service.available_formats(stored["result"]),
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
        geometry = json.loads(version["geometry_json"])
        if version and version["parcel_id"] != request.parcela_id:
            raise ValueError("La versión geométrica no pertenece a la parcela indicada.")
        parcel = validate_parcel(geometry)
        pair = planetary.fire_pair(parcel.geometry, request.fecha_pre_inicio, request.fecha_pre_fin,
                                   request.fecha_post_inicio, request.fecha_post_fin)
        pre = pair["pre"]; post = pair["post"]
        indices = calculate_fire_indices(pre["nir"] / 10_000, pre["swir2"] / 10_000,
                                         post["nir"] / 10_000, post["swir2"] / 10_000)
        metadata = post["metadata"]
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
        result = {"parcela_id": request.parcela_id, "fecha_pre": pre["date"], "fecha_post": post["date"],
                  "escena_pre": pre["scene_id"], "escena_post": post["scene_id"],
                  "cloud_cover_pre": pre["cloud_cover"], "cloud_cover_post": post["cloud_cover"],
                  "indices": summary["indices"], "pixels_inside": summary["pixels_inside"],
                  "pixels_valid": summary["pixels_valid"], "coverage_valid_percent": summary["coverage_valid_percent"],
                  "metadata": summary["metadata"], "sources": ["AWS Earth Search STAC", "Sentinel-2 L2A"],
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

