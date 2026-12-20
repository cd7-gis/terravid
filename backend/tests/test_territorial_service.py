from unittest.mock import patch

import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely.geometry import shape

from services.territorial_service import TerritorialService


GEOMETRY = {"type": "Polygon", "coordinates": [[[-75.66, 4.98], [-75.65, 4.98], [-75.65, 4.99], [-75.66, 4.99], [-75.66, 4.98]]]}
MULTI_GEOMETRY = {"type": "MultiPolygon", "coordinates": [[[[ -75.66, 4.98], [-75.65, 4.98], [-75.65, 4.99], [-75.66, 4.99], [-75.66, 4.98]]]]}


def test_dem_tile_name_for_chinchina():
    assert "N04_00_W076_00" in TerritorialService._tile_url(-75.66, 4.98)


def test_dem_statistics_are_parcel_scoped_with_fixture(tmp_path):
    transform = from_origin(-75.67, 4.995, 0.0002777777777777778, 0.0002777777777777778)
    data = np.arange(3600, dtype="float32").reshape(60, 60)
    with MemoryFile() as memory:
        with memory.open(driver="GTiff", height=60, width=60, count=1, dtype="float32", crs="EPSG:4326", transform=transform) as dataset:
            dataset.write(data, 1)
        with patch("services.territorial_service.rasterio.open", return_value=memory.open()):
            result = TerritorialService(cache_dir=tmp_path).analyze(GEOMETRY)
    layer = result["layers"][0]
    assert layer["status"] == "integrada"
    assert layer["valid_pixels"] > 0
    assert layer["parcel_pixels"] > layer["valid_pixels"] - 1
    assert layer["indicators"]["elevation_min_m"] < layer["indicators"]["elevation_max_m"]
    assert layer["indicators"]["elevation_median_m"] is not None
    assert layer["indicators"]["elevation_p90_m"] >= layer["indicators"]["elevation_p10_m"]
    assert layer["indicators"]["slope_min_deg"] <= layer["indicators"]["slope_p90_deg"] <= layer["indicators"]["slope_max_deg"]
    assert layer["producer_context"]
    assert layer["cache"] == "miss"


def test_dem_cache_reuses_same_geometry_without_new_read(tmp_path):
    transform = from_origin(-75.67, 4.995, 0.0002777777777777778, 0.0002777777777777778)
    data = np.ones((60, 60), dtype="float32") * 1300
    with MemoryFile() as memory:
        with memory.open(driver="GTiff", height=60, width=60, count=1, dtype="float32", crs="EPSG:4326", transform=transform) as dataset:
            dataset.write(data, 1)
        service = TerritorialService(cache_dir=tmp_path)
        with patch("services.territorial_service.rasterio.open", return_value=memory.open()) as opened:
            first = service.analyze(GEOMETRY)
        with patch("services.territorial_service.rasterio.open", side_effect=AssertionError("cache miss")):
            second = service.analyze(GEOMETRY)
    assert first["layers"][0]["cache"] == "miss"
    assert second["layers"][0]["cache"] == "hit"
    assert opened.called


def test_dem_cache_key_distinguishes_geometry_shapes_with_same_bounds(tmp_path):
    service = TerritorialService(cache_dir=tmp_path)
    assert service._cache_path(shape(GEOMETRY), ["tile-a"]) != service._cache_path(shape(MULTI_GEOMETRY), ["tile-a"])


def test_processing_crs_is_metric_utm_for_chinchina():
    assert TerritorialService._processing_crs(shape(GEOMETRY)) == "EPSG:32618"
