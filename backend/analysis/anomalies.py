import numpy as np


MIN_HISTORICAL_OBSERVATIONS = 12


def vci_per_pixel(current: np.ndarray, historical: list[np.ndarray]) -> tuple[np.ndarray, str | None]:
    if len(historical) < MIN_HISTORICAL_OBSERVATIONS:
        return np.full(current.shape, np.nan, dtype="float32"), "Histórico insuficiente: se requieren al menos 12 observaciones válidas y comparables."
    stack = np.stack(historical).astype("float32")
    minimum = np.nanmin(stack, axis=0)
    maximum = np.nanmax(stack, axis=0)
    denominator = maximum - minimum
    result = np.full(current.shape, np.nan, dtype="float32")
    valid = np.isfinite(current) & np.isfinite(minimum) & np.isfinite(maximum) & (denominator != 0)
    result[valid] = 100 * (current[valid] - minimum[valid]) / denominator[valid]
    return result, None


def ndvi_anomaly_percentage(current: float | None, historical_means: list[float]) -> float | None:
    valid = [value for value in historical_means if value is not None and np.isfinite(value)]
    if current is None or len(valid) < MIN_HISTORICAL_OBSERVATIONS:
        return None
    baseline = float(np.mean(valid))
    if baseline == 0:
        return None
    return (current - baseline) * 100 / abs(baseline)
