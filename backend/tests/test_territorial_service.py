from unittest.mock import patch

import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from services.territorial_service import TerritorialService


GEOMETRY = {"type": "Polygon", "coordinates": [[[-75.66, 4.98], [-75.65, 4.98], [-75.65, 4.99], [-75.66, 4.99], [-75.66, 4.98]]]}


def test_dem_tile_name_for_chinchina():
    assert "N04_00_W076_00" in TerritorialService._tile_url(-75.66, 4.98)


def test_dem_statistics_are_parcel_scoped_with_fixture():
    transform = from_origin(-75.67, 4.995, 0.0002777777777777778, 0.0002777777777777778)
    data = np.arange(3600, dtype="float32").reshape(60, 60)
    with MemoryFile() as memory:
        with memory.open(driver="GTiff", height=60, width=60, count=1, dtype="float32", crs="EPSG:4326", transform=transform) as dataset:
            dataset.write(data, 1)
        with patch("services.territorial_service.rasterio.open", return_value=memory.open()):
            result = TerritorialService().analyze(GEOMETRY)
    layer = result["layers"][0]
    assert layer["status"] == "integrada"
    assert layer["valid_pixels"] > 0
    assert layer["parcel_pixels"] > layer["valid_pixels"] - 1
    assert layer["indicators"]["elevation_min_m"] < layer["indicators"]["elevation_max_m"]
