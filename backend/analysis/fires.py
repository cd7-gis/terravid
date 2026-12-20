"""Deterministic fire-change indices for a verified Sentinel-2 pair."""

import math
from typing import Any

import numpy as np


def _ratio(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    output = np.full(numerator.shape, np.nan, dtype="float32")
    valid = np.isfinite(numerator) & np.isfinite(denominator) & (np.abs(denominator) > 1e-8)
    output[valid] = numerator[valid] / denominator[valid]
    return output


def calculate_fire_indices(nir_pre: np.ndarray, swir2_pre: np.ndarray,
                           nir_post: np.ndarray, swir2_post: np.ndarray) -> dict[str, np.ndarray]:
    arrays = [np.asarray(value, dtype="float32") for value in (nir_pre, swir2_pre, nir_post, swir2_post)]
    if len({array.shape for array in arrays}) != 1:
        raise ValueError("Las cuatro bandas del par de incendio deben tener la misma cuadrícula.")
    nbr_pre = _ratio(arrays[0] - arrays[1], arrays[0] + arrays[1])
    nbr_post = _ratio(arrays[2] - arrays[3], arrays[2] + arrays[3])
    dnbr = nbr_pre - nbr_post
    # Convention used here: NBR is dimensionless and follows the published
    # RdNBR expression with the /1000 normalization made explicit.
    denominator_rdnbr = np.sqrt(np.abs(nbr_pre / 1000.0))
    rdnbr = _ratio(dnbr, denominator_rdnbr)
    rbr = _ratio(dnbr, nbr_pre + 1.001)
    finite = np.isfinite(nbr_pre) & np.isfinite(nbr_post)
    for array in (dnbr, rdnbr, rbr):
        array[~finite] = np.nan
    return {"nbr_pre": nbr_pre, "nbr_post": nbr_post, "dnbr": dnbr, "rdnbr": rdnbr, "rbr": rbr}


def zonal_statistics(indices: dict[str, np.ndarray], inside: np.ndarray) -> dict[str, dict[str, float | int | None]]:
    mask = np.asarray(inside, dtype=bool)
    result: dict[str, dict[str, float | int | None]] = {}
    for name, array in indices.items():
        values = np.asarray(array)[mask]
        values = values[np.isfinite(values)]
        result[name] = {"count": int(values.size), "mean": float(values.mean()) if values.size else None,
                        "minimum": float(values.min()) if values.size else None,
                        "maximum": float(values.max()) if values.size else None}
    return result


def summarize_fire_pair(indices: dict[str, np.ndarray], inside: np.ndarray, metadata: dict[str, Any]) -> dict[str, Any]:
    stats = zonal_statistics(indices, inside)
    valid = np.isfinite(indices["dnbr"]) & np.asarray(inside, dtype=bool)
    return {"indices": stats, "pixels_inside": int(np.count_nonzero(inside)),
            "pixels_valid": int(np.count_nonzero(valid)),
            "coverage_valid_percent": float(np.count_nonzero(valid) * 100 / np.count_nonzero(inside)) if np.count_nonzero(inside) else 0.0,
            "metadata": metadata,
            "limitation": "Un cambio espectral no confirma por sí solo un incendio; requiere verificación de campo o una fuente oficial."}
