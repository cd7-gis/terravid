from concurrent.futures import ThreadPoolExecutor
from datetime import date
import logging

import numpy as np
from rasterio.transform import from_origin
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

from services.analysis_service import adaptive_resolution, resolution_metadata
from services.planetary_service import PlanetaryComputerProvider, asset_cache_key, execute_with_timeout, normalized_geometry_hash
from analysis.indices import calculate_indices, split_reference_grids
from analysis.quality import valid_percentage
from config import Settings


def test_resolution_thresholds_and_per_band_values():
    assert adaptive_resolution(0.1) == 10
    assert resolution_metadata(3)["resolucion_efectiva_m"]["B04"] == 10
    assert resolution_metadata(20)["resolucion_efectiva_m"]["B04"] == 10
    assert resolution_metadata(20)["resolucion_efectiva_m"]["B05"] == 20
    assert resolution_metadata(100)["resolucion_adecuada"] is True


def test_scl_bounds_are_transformed_before_window_calculation():
    bounds = (-75.651, 4.979, -75.650, 4.980)
    raster_bounds = transform_bounds("EPSG:4326", "EPSG:32618", *bounds, densify_pts=21)
    transform = from_origin(raster_bounds[0], raster_bounds[3], 10, 10)
    window = from_bounds(*raster_bounds, transform=transform).round_offsets().round_lengths()
    clipped = window.intersection(Window(0, 0, 10000, 10000))
    assert clipped.width > 0 and clipped.height > 0
    assert raster_bounds != bounds


def test_aligned_reference_grid_requires_matching_dimensions_and_uses_parcel_denominator():
    bands = {key: np.full((4, 4), 5000, dtype="float32")
             for key in ("B02", "B03", "B04", "B05", "B08", "B8A")}
    scl = np.full((4, 4), 4, dtype="uint8")
    scl[0, 0] = 0
    result = calculate_indices(bands, scl)
    assert result["ndvi"].shape == (4, 4)
    assert result["ndre"].shape == (4, 4)
    assert valid_percentage(result["valid_20m"], result["inside_20m"]) == 100.0
    grids = split_reference_grids(bands, scl)
    assert grids["grid_10m"]["B08"].shape == (4, 4)
    assert grids["grid_10m"]["SCL_10m"].shape == (4, 4)
    assert grids["grid_20m"]["B8A"].shape == (4, 4)
    assert grids["grid_20m"]["SCL_20m"].shape == (4, 4)

    bad = dict(bands)
    bad["B04"] = np.ones((3, 3), dtype="float32")
    try:
        calculate_indices(bad, scl)
    except ValueError as error:
        assert "Dimensión incompatible" in str(error)
    else:
        raise AssertionError("Se esperaba rechazo de cuadrículas 10 m incompatibles")


def test_native_20m_grid_and_scl_nearest_alignment():
    bands = {key: np.full((6, 6), 5000, dtype="float32") for key in ("B02", "B03", "B04", "B08")}
    bands.update({key: np.full((3, 3), 5000, dtype="float32") for key in ("B05", "B8A")})
    scl = np.full((3, 3), 4, dtype="uint8")
    scl[1, 1] = 9
    result = calculate_indices(bands, scl)
    assert result["ndvi"].shape == (6, 6)
    assert result["ndre"].shape == (3, 3)
    assert result["grid_20m"]["SCL_20m"].shape == (3, 3)
    assert result["grid_10m"]["SCL_10m"].shape == (6, 6)
    assert np.isnan(result["ndvi"][2:4, 2:4]).all()


def test_cache_schema_distinguishes_resolution_and_parameters():
    key_a = asset_cache_key("scene", "B04", "bbox", 10, "EPSG:9377", "average", "m2.1.0", "params-a") + "|2"
    key_b = asset_cache_key("scene", "B04", "bbox", 40, "EPSG:9377", "nearest", "m2.1.0", "params-b") + "|2"
    assert key_a != key_b


def test_cache_geometry_hash_distinguishes_same_bbox_different_shapes():
    from shapely.geometry import shape
    first = shape({"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.650, 4.979],
        [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]})
    second = shape({"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.6505, 4.979],
        [-75.6505, 4.9795], [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]})
    assert first.bounds == second.bounds
    assert normalized_geometry_hash(first) != normalized_geometry_hash(second)


def test_timeout_reports_active_expiration_without_waiting():
    def slow():
        import time
        time.sleep(0.2)
        return np.array([1])

    results, diagnostics = execute_with_timeout({"B04": slow}, max_workers=1, timeout_seconds=0.01)
    assert results == {}
    assert diagnostics["expired"] == ["B04"]


def test_settings_has_asset_timeout_seconds():
    assert Settings().analysis_asset_timeout_seconds == 90


def test_earth_search_asset_mapping_uses_lowercase_names():
    class Asset:
        def __init__(self, href):
            self.href = href

    class Item:
        assets = {name: Asset(f"https://example.test/{name}.tif") for name in
                  ("blue", "green", "red", "rededge1", "nir", "nir08", "scl")}

    provider = object.__new__(PlanetaryComputerProvider)
    assert provider._asset_href(Item(), "B04").endswith("/red.tif")
    assert provider._asset_href(Item(), "B8A").endswith("/nir08.tif")
    assert provider._asset_href(Item(), "SCL").endswith("/scl.tif")


def test_asset_failure_is_logged_with_real_exception(caplog):
    def broken():
        raise RuntimeError("network broke")

    with caplog.at_level(logging.ERROR):
        results, diagnostics = execute_with_timeout({"B04": broken}, max_workers=1, timeout_seconds=1)

    assert results == {}
    assert diagnostics["failed"]["B04"] == "RuntimeError: network broke"
    assert "Activo B04 falló: RuntimeError: network broke" in caplog.text


def test_low_coverage_observation_returns_insufficient_result():
    from datetime import date
    from services.analysis_service import AnalysisContext, analyze_context

    class Provider:
        last_optical_candidates = 1

        def optical_observations(self, geometry, start, end, resolution_m=None):
            bands = {band: np.full((4, 4), 5000, dtype="float32")
                     for band in ("B02", "B03", "B04", "B05", "B08", "B8A")}
            scl = np.full((4, 4), 8, dtype="uint8")
            scl[0, 0] = 4
            return [{"date": "2026-12-18", "scene_id": "low-quality", "bands": bands, "scl": scl}]

    from services.geospatial_service import validate_parcel
    parcel = validate_parcel({"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.650, 4.979],
        [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]})
    context = AnalysisContext(parcel, "demo", date(2026, 1, 1), date(2026, 12, 18), None,
                              {"valid_pixel_threshold": 20.0})
    result = analyze_context(context, Provider())
    assert result["calidad_datos"] == "insuficiente"
    assert result["ndvi_medio"] is None
    assert result["porcentaje_pixeles_validos"] < 20
