"""Parcel-level territorial context, starting with the public Copernicus DEM."""

import math
from datetime import datetime, timezone
from typing import Any

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import shape, mapping


class TerritorialService:
    SOURCE_ID = "copernicus_dem_global"
    BUCKET_URL = "https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com"

    @staticmethod
    def _tile_url(lon: float, lat: float) -> str:
        latitude = math.floor(lat)
        longitude = math.floor(lon)
        ns = f"N{latitude:02d}" if latitude >= 0 else f"S{abs(latitude):02d}"
        ew = f"E{longitude:03d}" if longitude >= 0 else f"W{abs(longitude):03d}"
        stem = f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"
        return f"{TerritorialService.BUCKET_URL}/{stem}/{stem}.tif"

    @staticmethod
    def _empty_layer(status: str, detail: str) -> dict[str, Any]:
        return {
            "id": TerritorialService.SOURCE_ID,
            "name": "Copernicus DEM GLO-30",
            "category": "elevacion_topografia",
            "source": "Copernicus Data Space / AWS Open Data",
            "status": status,
            "coverage_status": status,
            "resolution_m": 30,
            "crs": "EPSG:4326",
            "date": None,
            "indicators": {},
            "limitations": [detail, "Es un modelo digital de superficie; no equivale a un modelo de terreno desnudo local."],
        }

    def analyze(self, geometry: dict[str, Any]) -> dict[str, Any]:
        parcel = shape(geometry)
        if parcel.is_empty or not parcel.is_valid:
            return {"status": "partial", "layers": [self._empty_layer("error_de_fuente", "La geometría de la parcela no es válida para el contexto territorial.")], "limitations": ["No fue posible calcular el contexto territorial porque la geometría no es válida."]}
        minx, miny, maxx, maxy = parcel.bounds
        url = self._tile_url(minx, miny)
        layer = self._empty_layer("error_de_fuente", "No fue posible consultar el tile DEM.")
        layer.update({"url": "https://registry.opendata.aws/copernicus-dem/", "tile": url})
        try:
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF"):
                with rasterio.open(url) as dataset:
                    window = from_bounds(minx, miny, maxx, maxy, transform=dataset.transform).round_offsets().round_lengths()
                    window = window.intersection(rasterio.windows.Window(0, 0, dataset.width, dataset.height))
                    if window.width <= 0 or window.height <= 0:
                        return {"status": "partial", "layers": [self._empty_layer("sin_cobertura", "La extensión de la parcela no intersecta el tile DEM disponible.")], "limitations": ["No hay cobertura DEM para la extensión consultada."]}
                    transform = dataset.window_transform(window)
                    data = dataset.read(1, window=window, masked=True).astype("float64")
                    inside = geometry_mask([mapping(parcel)], out_shape=data.shape, transform=transform, invert=True, all_touched=False)
                    values = np.asarray(data.filled(np.nan), dtype="float64")
                    valid = inside & np.isfinite(values)
                    count = int(np.count_nonzero(valid))
                    total = int(np.count_nonzero(inside))
                    if count == 0 or total == 0:
                        return {"status": "partial", "layers": [self._empty_layer("sin_cobertura", "El DEM no tiene píxeles válidos dentro de la parcela.")], "limitations": ["La cobertura válida del DEM dentro de la parcela es cero."]}
                    sample = values[valid]
                    dx = abs(dataset.transform.a) * 111320 * math.cos(math.radians((miny + maxy) / 2))
                    dy = abs(dataset.transform.e) * 110540
                    filled = np.where(np.isfinite(values), values, np.nanmedian(sample))
                    gy, gx = np.gradient(filled, dy, dx)
                    slope = np.degrees(np.arctan(np.sqrt(gx * gx + gy * gy)))
                    slope_values = slope[valid]
                    layer.update({
                        "status": "integrada",
                        "coverage_status": "disponible",
                        "date": "2021",
                        "crs": dataset.crs.to_string() if dataset.crs else "EPSG:4326",
                        "transform": list(transform)[:6],
                        "valid_pixels": count,
                        "parcel_pixels": total,
                        "valid_coverage_percent": round(count * 100 / total, 3),
                        "indicators": {
                            "elevation_min_m": round(float(np.min(sample)), 3),
                            "elevation_max_m": round(float(np.max(sample)), 3),
                            "elevation_mean_m": round(float(np.mean(sample)), 3),
                            "slope_min_deg": round(float(np.min(slope_values)), 3),
                            "slope_max_deg": round(float(np.max(slope_values)), 3),
                            "slope_mean_deg": round(float(np.mean(slope_values)), 3),
                        },
                        "limitations": ["Copernicus DEM GLO-30 es un modelo digital de superficie de aproximadamente 30 m.", "La pendiente se deriva de esta ventana y no demuestra por sí sola erosión, drenaje o aptitud agrícola."],
                    })
        except (rasterio.errors.RasterioIOError, ValueError, OSError) as error:
            layer["error_type"] = type(error).__name__
            layer["limitations"] = ["La fuente DEM no respondió o el tile no está disponible para la parcela."]
        return {"status": "available" if layer["status"] == "integrada" else "partial", "generated_at": datetime.now(timezone.utc).isoformat(), "parcel_crs": "EPSG:4326", "layers": [layer], "limitations": layer["limitations"]}
