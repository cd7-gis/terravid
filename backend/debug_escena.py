import logging

logging.basicConfig(level=logging.INFO, format="%(message)s")

from pystac_client import Client
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom, transform_bounds
from rasterio.windows import from_bounds
import numpy as np
from shapely.geometry import shape as shp

geom_wgs84 = {
    "type": "Polygon",
    "coordinates": [[[-75.66, 4.98], [-75.65, 4.98], [-75.65, 4.99], [-75.66, 4.99], [-75.66, 4.98]]],
}

cat = Client.open("https://earth-search.aws.element84.com/v1")
item = next(cat.search(
    collections=["sentinel-2-l2a"],
    bbox=[-75.66, 4.98, -75.65, 4.99],
    datetime="2026-12-01/2026-12-19",
    max_items=1,
).items())

print(f"Escena: {item.id}")
href_b04 = item.assets["red"].href

with rasterio.Env(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    AWS_NO_SIGN_REQUEST="YES",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF",
):
    with rasterio.open(href_b04) as ref:
        bounds = shp(geom_wgs84).bounds
        bounds_raster = transform_bounds("EPSG:4326", ref.crs, *bounds, densify_pts=21)
        win = from_bounds(*bounds_raster, transform=ref.transform).round_offsets().round_lengths()
        print(f"B04 ventana: {win}")
        print(f"B04 CRS: {ref.crs}")
        print(f"B04 transform: {ref.transform}")
        print(f"B04 bounds: {ref.bounds}")
        print(f"B04 width/height: {ref.width} x {ref.height}")
        print(f"Dimensiones ventana: {int(win.height)} x {int(win.width)}")

        geom_native = transform_geom("EPSG:4326", ref.crs, geom_wgs84)
        mask_ok = ~geometry_mask(
            [geom_native], (int(win.height), int(win.width)),
            ref.window_transform(win), all_touched=False,
        )
        print(f"CRS geometría transformada: {ref.crs}")
        print(f"OK pixeles dentro (con transform_geom): {int(mask_ok.sum())}")

        mask_bug = ~geometry_mask(
            [geom_wgs84], (int(win.height), int(win.width)),
            ref.window_transform(win), all_touched=False,
        )
        print(f"BUG pixeles dentro (SIN transform_geom): {int(mask_bug.sum())}")
