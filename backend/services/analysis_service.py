import json
import logging
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Protocol

import numpy as np

from analysis.anomalies import ndvi_anomaly_percentage, vci_per_pixel
from analysis.indices import calculate_indices, finite_mean
from analysis.quality import classify_quality, valid_percentage
from services.geospatial_service import ParcelGeometry, canonical_parameters


ALGORITHM_VERSION = "m2.2.0"
logger = logging.getLogger(__name__)
NASA_LIMITATION = ("NASA POWER tiene resolución espacial aproximada de 0.5° × 0.625° "
                   "(~50-55 km). Es contexto meteorológico regional, NO una medición de la parcela.")
PRECIP_MIN_AVAILABILITY = 0.8


class ObservationProvider(Protocol):
    def optical_observations(self, geometry: Any, start: date, end: date) -> list[dict[str, Any]]: ...
    def radar_observations(self, geometry: Any, start: date, end: date) -> list[dict[str, Any]]: ...
    def precipitation(self, latitude: float, longitude: float, start: date, end: date) -> dict[str, Any]: ...


@dataclass
class AnalysisContext:
    parcel: ParcelGeometry
    parcela_id: str
    start: date
    end: date
    cultivo: str | None
    params: dict[str, Any]
    artifact_writer: Any = None


def adaptive_resolution(area_hectares: float) -> int:
    if area_hectares < 3:
        return 10
    if area_hectares < 20:
        return 20
    return 40


def resolution_metadata(area_hectares: float) -> dict[str, Any]:
    if area_hectares < 3:
        resolutions = {"B02": 10, "B03": 10, "B04": 10, "B08": 10, "B05": 20, "B8A": 20, "SCL": 20}
    elif area_hectares < 20:
        resolutions = {key: 20 for key in ("B02", "B03", "B04", "B05", "B08", "B8A", "SCL")}
    else:
        resolutions = {key: 40 for key in ("B02", "B03", "B04", "B05", "B08", "B8A", "SCL")}
    resolution = max(resolutions.values())
    side_equivalent_m = (area_hectares * 10_000) ** 0.5
    adequate = resolution <= 0.5 * side_equivalent_m
    return {"resolucion_efectiva_m": resolutions, "resolucion_adecuada": adequate,
            "resolucion_adecuacion_m": resolution, "lado_equivalente_m": side_equivalent_m}


def _period_precipitation(data: dict[str, Any], end: date, days: int) -> tuple[float | None, dict[str, Any]]:
    start = end - timedelta(days=days - 1)
    values = data.get("properties", {}).get("parameter", {}).get("PRECTOTCORR", {})
    expected_dates = [(start + timedelta(days=index)).strftime("%Y%m%d") for index in range(days)]
    available = [values.get(day) for day in expected_dates]
    valid = [float(value) for value in available if value is not None and float(value) >= -900]
    missing = days - len(valid)
    availability = len(valid) / days if days else 0
    metadata = {"fecha_inicial": start.isoformat(), "fecha_final": end.isoformat(), "dias_esperados": days,
                "dias_disponibles": len(valid), "dias_faltantes": missing,
                "umbral_disponibilidad": PRECIP_MIN_AVAILABILITY}
    return (float(sum(valid)) if availability >= PRECIP_MIN_AVAILABILITY else None), metadata


def analyze_context(context: AnalysisContext, provider: ObservationProvider) -> dict[str, Any]:
    resolution_info = resolution_metadata(context.parcel.area_hectares)
    resolutions = context.params.get("resolucion_efectiva_m", resolution_info["resolucion_efectiva_m"])
    try:
        observations = provider.optical_observations(context.parcel.geometry, context.start, context.end, resolution_m=resolutions)
    except TypeError:
        observations = provider.optical_observations(context.parcel.geometry, context.start, context.end)
    candidates = int(getattr(provider, "last_optical_candidates", len(observations)))
    processed: list[dict[str, Any]] = []
    for observation in observations:
        try:
            arrays = calculate_indices(observation["bands"], observation["scl"])
            percent_10m = valid_percentage(arrays["valid_10m"], arrays["inside_10m"])
            percent_20m = valid_percentage(arrays["valid_20m"], arrays["inside_20m"])
            percent = min(percent_10m, percent_20m)
            logger.info("Escena %s: cobertura válida 10m=%.2f%%, 20m=%.2f%%, global=%.2f%%",
                        observation.get("scene_id", observation.get("date", "desconocida")), percent_10m, percent_20m, percent)
            logger.info("Escena %s: grid_10m shapes=%s NDVI=%.4f GNDVI=%.4f EVI=%.4f; grid_20m shapes=%s NDRE=%.4f",
                        observation.get("scene_id", observation.get("date", "desconocida")),
                        {key: value.shape for key, value in arrays["grid_10m"].items()},
                        finite_mean(arrays["ndvi"]) or 0.0, finite_mean(arrays["gndvi"]) or 0.0,
                        finite_mean(arrays["evi"]) or 0.0,
                        {key: value.shape for key, value in arrays["grid_20m"].items()},
                        finite_mean(arrays["ndre"]) or 0.0)
            observation = {**observation, "indices": arrays, "valid_percentage": percent}
            processed.append(observation)
        except (KeyError, ValueError, TypeError):
            continue
    valid_threshold = context.params["valid_pixel_threshold"]
    valid_observations = [item for item in processed if item["valid_percentage"] >= valid_threshold]
    valid_count = len(valid_observations)
    limitations: list[str] = [NASA_LIMITATION,
        "El histórico se cuenta por observaciones que superan máscara SCL y cobertura mínima, no por escenas STAC.",
        "El cálculo técnico no demuestra estrés hídrico ni constituye validación agronómica de campo."]
    if not processed:
        raise ValueError("No hay observaciones ópticas con calidad y cobertura suficientes para analizar la parcela.")
    if not valid_observations:
        current = processed[-1]
        valid_percent = float(current["valid_percentage"])
        valid_pixels = int(np.count_nonzero(current["indices"]["valid_10m"]))
        limitations.append(f"Calidad insuficiente: ninguna observación supera {valid_threshold:.1f}% de píxeles válidos; se devuelve resultado sin índices para no interpretar una cobertura parcial.")
        return {
            "parcela_id": context.parcela_id,
            "area_hectareas": round(context.parcel.area_hectares, 6),
            "fecha_ultima_observacion": current.get("date"),
            "porcentaje_pixeles_validos": valid_percent,
            "pixeles_validos_en_parcela": valid_pixels,
            "resolucion_efectiva_m": resolutions,
            "resolucion_adecuada": resolution_info["resolucion_adecuada"],
            "calidad_datos": "insuficiente",
            "ndvi_medio": None, "gndvi_medio": None, "ndre_medio": None, "evi_medio": None,
            "vci_medio": None, "anomalia_ndvi_porcentaje": None,
            "precipitacion_30_dias": None, "precipitacion_60_dias": None, "precipitacion_90_dias": None,
            "respaldo_radar": False, "indicadores_radar": None,
            "fuentes": [{"fuente": "AWS Earth Search STAC", "coleccion": "sentinel-2-l2a",
                         "escenas_candidatas": candidates, "observaciones_validas": 0,
                         "observaciones_utilizadas": 0,
                         "periodo_historico": f"{context.start.isoformat()}/{context.end.isoformat()}"}],
            "limitaciones": limitations,
            "parametros_analisis": {**context.params, **resolution_info, "resolucion_efectiva_m": resolutions,
                                     "version_algoritmo": ALGORITHM_VERSION,
                                     "fecha_consulta": date.today().isoformat(), "escenas_candidatas": candidates,
                                     "observaciones_validas": 0, "observaciones_utilizadas": 0},
        }
    current = valid_observations[-1]
    if context.artifact_writer is not None:
        context.artifact_writer(context, current)
    current_ndvi = current["indices"]["ndvi"]
    historical = [item["indices"]["ndvi"] for item in valid_observations[:-1]]
    vci, vci_reason = vci_per_pixel(current_ndvi, historical)
    if vci_reason:
        limitations.append(vci_reason)
    historical_means = [finite_mean(item["indices"]["ndvi"]) for item in valid_observations[:-1]]
    anomaly = ndvi_anomaly_percentage(finite_mean(current_ndvi), historical_means)
    if anomaly is None:
        limitations.append("Anomalía NDVI no calculada: histórico comparable insuficiente o referencia inválida.")
    valid_percent = float(current["valid_percentage"])
    valid_pixels = int(np.count_nonzero(current["indices"]["valid_10m"]))
    radar_needed = (date.fromisoformat(current["date"]) < context.end - timedelta(days=15))
    radar_result = None
    if radar_needed:
        radar = provider.radar_observations(context.parcel.geometry, context.start, context.end)
        radar_result = radar[0].get("indicators") if radar else None
        limitations.append("Sentinel-1 se usa solo como evidencia complementaria y no mide directamente humedad del suelo.")
    precipitation = provider.precipitation(context.parcel.geometry.centroid.y, context.parcel.geometry.centroid.x, context.start, context.end)
    precipitation_values = {}
    precipitation_windows = {}
    for days in (30, 60, 90):
        precipitation_values[days], precipitation_windows[days] = _period_precipitation(precipitation, context.end, days)
        window = precipitation_windows[days]
        if window["dias_faltantes"] and precipitation_values[days] is not None:
            limitations.append(f"Precipitación de {days} días calculada sobre {window['dias_disponibles']} de {days} días disponibles ({window['dias_faltantes']} días faltantes por latencia de NASA POWER).")
        elif precipitation_values[days] is None:
            limitations.append(f"Precipitación de {days} días no calculada: solo {window['dias_disponibles']} de {days} días disponibles; se requiere al menos 80%.")
    if not resolution_info["resolucion_adecuada"]:
        limitations.append(f"La resolución efectiva ({resolution_info['resolucion_adecuacion_m']} m) es mayor que la mitad del lado equivalente de la parcela ({resolution_info['lado_equivalente_m']:.1f} m). Los indicadores pueden tener alta incertidumbre espacial.")
    return {
        "parcela_id": context.parcela_id,
        "area_hectareas": round(context.parcel.area_hectares, 6),
        "fecha_ultima_observacion": current.get("date"),
        "porcentaje_pixeles_validos": valid_percent,
        "pixeles_validos_en_parcela": valid_pixels,
        "resolucion_efectiva_m": resolutions,
        "resolucion_adecuada": resolution_info["resolucion_adecuada"],
        "calidad_datos": classify_quality(valid_percent, context.params["valid_pixel_threshold"]),
        "ndvi_medio": finite_mean(current["indices"]["ndvi"]),
        "gndvi_medio": finite_mean(current["indices"]["gndvi"]),
        "ndre_medio": finite_mean(current["indices"]["ndre"]),
        "evi_medio": finite_mean(current["indices"]["evi"]),
        "vci_medio": finite_mean(vci),
        "anomalia_ndvi_porcentaje": anomaly,
        "precipitacion_30_dias": precipitation_values[30],
        "precipitacion_60_dias": precipitation_values[60],
        "precipitacion_90_dias": precipitation_values[90],
        "respaldo_radar": radar_needed,
        "indicadores_radar": radar_result,
        "fuentes": [{"fuente": "AWS Earth Search STAC", "coleccion": "sentinel-2-l2a", "escenas_candidatas": candidates,
                     "observaciones_validas": valid_count, "observaciones_utilizadas": len(historical),
                     "periodo_historico": f"{context.start.isoformat()}/{context.end.isoformat()}"},
                    {"fuente": "NASA POWER", "parametro": "PRECTOTCORR", "ventanas": precipitation_windows}],
        "limitaciones": limitations,
        "parametros_analisis": {**context.params, **resolution_info, "resolucion_efectiva_m": resolutions,
                                 "version_algoritmo": ALGORITHM_VERSION,
                                 "fecha_consulta": date.today().isoformat(), "escenas_candidatas": candidates,
                                 "observaciones_validas": valid_count, "observaciones_utilizadas": len(historical)},
    }
