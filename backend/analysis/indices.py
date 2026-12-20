from typing import Any

import numpy as np


EXCLUDED_SCL = {0, 1, 3, 8, 9, 10, 11}


def _safe_ratio(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    result = np.full(numerator.shape, np.nan, dtype="float32")
    valid = np.isfinite(numerator) & np.isfinite(denominator) & (denominator != 0)
    result[valid] = numerator[valid] / denominator[valid]
    return result


def align_nearest(source: np.ndarray, target_shape: tuple[int, int]) -> np.ndarray:
    rows = np.clip(np.floor(np.arange(target_shape[0]) * source.shape[0] / target_shape[0]).astype(int), 0, source.shape[0] - 1)
    cols = np.clip(np.floor(np.arange(target_shape[1]) * source.shape[1] / target_shape[1]).astype(int), 0, source.shape[1] - 1)
    return source[np.ix_(rows, cols)]


def split_reference_grids(bands: dict[str, np.ndarray], scl: np.ndarray) -> dict[str, dict[str, np.ndarray]]:
    """Keep native 10 m and 20 m grids; align only categorical SCL to 10 m."""
    grid_10m = {key: bands[key] for key in ("B02", "B03", "B04", "B08")}
    ten_shapes = {key: value.shape for key, value in grid_10m.items()}
    if len(set(ten_shapes.values())) != 1:
        raise ValueError(f"Dimensión incompatible en grilla 10 m: {ten_shapes}")
    grid_20m = {key: bands[key] for key in ("B05", "B8A")}
    twenty_shapes = {key: value.shape for key, value in grid_20m.items()}
    twenty_shapes["SCL"] = scl.shape
    if len(set(twenty_shapes.values())) != 1:
        raise ValueError(f"Dimensión incompatible en grilla 20 m: {twenty_shapes}")
    target_shape_10m = next(iter(ten_shapes.values()))
    grid_10m["SCL_10m"] = scl if scl.shape == target_shape_10m else align_nearest(scl, target_shape_10m)
    grid_20m["SCL_20m"] = scl
    return {"grid_10m": grid_10m, "grid_20m": grid_20m}


def calculate_indices(bands: dict[str, np.ndarray], scl: np.ndarray) -> dict[str, Any]:
    required = {"B02", "B03", "B04", "B05", "B08", "B8A"}
    missing = required - bands.keys()
    if missing:
        raise ValueError(f"Faltan bandas Sentinel-2: {sorted(missing)}")
    grids = split_reference_grids(bands, scl)
    grid_10m = grids["grid_10m"]
    grid_20m = grids["grid_20m"]
    b08 = grid_10m["B08"].astype("float32") / 10_000
    b04 = grid_10m["B04"].astype("float32") / 10_000
    b03 = grid_10m["B03"].astype("float32") / 10_000
    b02 = grid_10m["B02"].astype("float32") / 10_000
    scl_10m = grid_10m["SCL_10m"]
    inside_10m = scl_10m != 0
    valid_10m = inside_10m & ~np.isin(scl_10m, list(EXCLUDED_SCL))
    ndvi = _safe_ratio(b08 - b04, b08 + b04)
    gndvi = _safe_ratio(b08 - b03, b08 + b03)
    evi = _safe_ratio(2.5 * (b08 - b04), b08 + 6 * b04 - 7.5 * b02 + 1)
    b8a = grid_20m["B8A"].astype("float32") / 10_000
    b05 = grid_20m["B05"].astype("float32") / 10_000
    scl_20m = grid_20m["SCL_20m"]
    inside_20m = scl_20m != 0
    valid_20m = inside_20m & ~np.isin(scl_20m, list(EXCLUDED_SCL))
    ndre = _safe_ratio(b8a - b05, b8a + b05)
    for array in (ndvi, gndvi, evi):
        array[~valid_10m] = np.nan
    ndre[~valid_20m] = np.nan
    return {"ndvi": ndvi, "gndvi": gndvi, "ndre": ndre, "evi": evi,
            "valid_10m": valid_10m, "valid_20m": valid_20m,
            "inside_10m": inside_10m, "inside_20m": inside_20m,
            "grid_10m": grid_10m, "grid_20m": grid_20m}


def finite_mean(values: np.ndarray) -> float | None:
    return float(np.nanmean(values)) if np.isfinite(values).any() else None
