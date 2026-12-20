import numpy as np


def to_db(values: np.ndarray, unit: str) -> np.ndarray:
    normalized_unit = unit.lower().replace(" ", "")
    if "db" in normalized_unit:
        return values.astype("float32")
    if normalized_unit in {"linear", "power", "amplitude"}:
        safe = np.where(values > 0, values, np.nan)
        return (10 * np.log10(safe)).astype("float32")
    raise ValueError("Unidad radiométrica VV/VH desconocida; no se puede convertir de forma segura.")


def radar_change(current: np.ndarray, historical: list[np.ndarray], unit: str) -> dict:
    if not historical:
        return {"actual_db": None, "referencia_historica_db": None, "cambio_db": None, "observaciones_historicas_usadas": 0}
    current_db = to_db(current, unit)
    historical_db = [to_db(item, unit) for item in historical]
    reference = float(np.nanmean(np.stack(historical_db)))
    actual = float(np.nanmean(current_db))
    return {"actual_db": actual, "referencia_historica_db": reference, "cambio_db": actual - reference,
            "observaciones_historicas_usadas": len(historical_db)}
