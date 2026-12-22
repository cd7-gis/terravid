from typing import Any


def calculate_priority(result: dict[str, Any]) -> dict[str, Any]:
    quality = result.get("calidad_datos")
    valid_percent = result.get("porcentaje_pixeles_validos")
    vci = result.get("vci_medio")
    anomaly = result.get("anomalia_ndvi_porcentaje")
    ndvi = result.get("ndvi_medio")
    radar = result.get("respaldo_radar") is True
    radar_values = result.get("indicadores_radar") or {}
    vv = radar_values.get("vv", radar_values).get("cambio_db") if isinstance(radar_values, dict) else None
    precip_anomaly = result.get("anomalia_precipitacion")
    precip_percentile = result.get("percentil_20_historico")

    evaluated = ["calidad_datos", "umbral_pixeles_validos", "vci_bajo", "anomalia_ndvi_baja",
                 "deficit_precipitacion", "respaldo_radar_vv_bajo", "historico_suficiente"]
    conditions: list[str] = []
    insufficient = quality == "insuficiente" or (valid_percent is not None and valid_percent < 20) or ndvi is None
    vci_low = isinstance(vci, (int, float)) and vci < 40
    anomaly_low = isinstance(anomaly, (int, float)) and anomaly < -20
    precip_deficit = (isinstance(precip_anomaly, (int, float)) and precip_anomaly < 0) or (
        isinstance(precip_percentile, (int, float)) and isinstance(result.get("precipitacion_30_dias"), (int, float))
        and result["precipitacion_30_dias"] < precip_percentile)
    radar_low = radar and isinstance(vv, (int, float)) and vv < -1.5
    if vci_low:
        conditions.append("VCI_BAJO")
    if anomaly_low:
        conditions.append("ANOMALIA_NDVI_BAJA")
    if precip_deficit:
        conditions.append("DEFICIT_PRECIPITACION")
    if radar_low:
        conditions.append("RADAR_VV_BAJO")

    partial = not insufficient and ndvi is not None and vci is None and anomaly is None and not radar
    if insufficient:
        priority = "sin_datos"
    elif partial:
        conditions.extend(["informacion_parcial", "ndvi_bajo" if ndvi < 0.4 else "ndvi_normal"])
        # Without a historical reference, a single indicator must not create
        # a high alert. It can still justify a medium review priority when a
        # clearly low NDVI or an independent rainfall deficit is available.
        if precip_deficit:
            conditions.append("DEFICIT_PRECIPITACION")
        priority = "media" if ndvi < 0.4 or precip_deficit else "baja"
    elif vci_low and anomaly_low and (precip_deficit or radar_low):
        priority = "alta"
    elif vci_low or anomaly_low or radar_low:
        priority = "media"
    else:
        priority = "baja"
    if insufficient:
        estado_evaluacion = "informacion_insuficiente"
    elif vci is None and anomaly is None:
        estado_evaluacion = "observacion_parcial"
    else:
        estado_evaluacion = "observacion_con_referencia"
    return {
        "prioridad": priority,
        "condiciones_activadas": conditions,
        "condiciones_evaluadas": evaluated,
        "advertencia_historico": vci is None,
        "estado_evaluacion": estado_evaluacion,
        "condicion_agronomica": "no_evaluable",
        "nota_evaluacion": {
            "informacion_insuficiente": "La calidad o cobertura no permite una evaluación confiable.",
            "observacion_parcial": "Hay una observación óptica, pero falta una referencia histórica suficiente; no se determina una condición agronómica.",
            "observacion_con_referencia": "La evaluación usa referencias disponibles, pero no constituye un diagnóstico agronómico.",
        }[estado_evaluacion],
        "explicacion_codigo": {
            "alta": "Se combinaron señales ópticas y evidencia complementaria de precipitación o radar.",
            "media": "Se encontró al menos una señal que merece revisión, sin cumplir la combinación de prioridad alta.",
            "baja": "La evidencia disponible no activa reglas experimentales de alerta.",
            "sin_datos": "No hay evidencia suficiente para calcular una prioridad confiable.",
        }[priority],
    }
