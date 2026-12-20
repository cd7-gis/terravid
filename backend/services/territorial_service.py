"""Parcel-scoped topographic context from Copernicus DEM GLO-30.

The service deliberately stops at reproducible terrain statistics. It does not
infer soil quality, erosion, water availability or crop suitability.
"""

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.merge import merge
from rasterio.transform import Affine
from rasterio.warp import transform_geom
from shapely.geometry import mapping, shape


class TerritorialService:
    SOURCE_ID = "copernicus_dem_global"
    PRODUCT = "Copernicus DEM GLO-30"
    PRODUCT_VERSION = "GLO-30"
    RESOLUTION_M = 30
    ALGORITHM_VERSION = "dem.1.0.0"
    CACHE_SCHEMA_VERSION = "1"
    BUCKET_URL = "https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com"

    def __init__(self, cache_dir: str | Path | None = None):
        root = Path(cache_dir) if cache_dir else Path(__file__).resolve().parent.parent / "cache" / "territorial_dem"
        root.mkdir(parents=True, exist_ok=True)
        self.cache_dir = root

    @staticmethod
    def _tile_name(lon: float, lat: float) -> str:
        latitude = math.floor(lat)
        longitude = math.floor(lon)
        ns = f"N{latitude:02d}" if latitude >= 0 else f"S{abs(latitude):02d}"
        ew = f"E{longitude:03d}" if longitude >= 0 else f"W{abs(longitude):03d}"
        return f"Copernicus_DSM_COG_10_{ns}_00_{ew}_00_DEM"

    @staticmethod
    def _tile_url(lon: float, lat: float) -> str:
        stem = TerritorialService._tile_name(lon, lat)
        return f"{TerritorialService.BUCKET_URL}/{stem}/{stem}.tif"

    @staticmethod
    def _tile_names_for_bounds(bounds: tuple[float, float, float, float]) -> list[str]:
        minx, miny, maxx, maxy = bounds
        return [TerritorialService._tile_name(longitude, latitude)
                for latitude in range(math.floor(miny), math.floor(maxy) + 1)
                for longitude in range(math.floor(minx), math.floor(maxx) + 1)]

    @staticmethod
    def _empty_layer(status: str, detail: str) -> dict[str, Any]:
        return {"id": TerritorialService.SOURCE_ID, "name": TerritorialService.PRODUCT,
                "category": "elevacion_topografia", "source": "Copernicus Data Space / AWS Open Data",
                "product": TerritorialService.PRODUCT_VERSION, "status": status, "coverage_status": status,
                "resolution_m": TerritorialService.RESOLUTION_M, "crs": "EPSG:4326", "date": "2021",
                "indicators": {}, "limitations": [detail, "Es un modelo digital de superficie; no equivale a un modelo de terreno desnudo local."]}

    @staticmethod
    def _geometry_hash(parcel: Any) -> str:
        payload = json.dumps(mapping(parcel), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _cache_path(self, parcel: Any, tile_names: list[str]) -> Path:
        payload = {"geometry": mapping(parcel), "tiles": tile_names, "algorithm": self.ALGORITHM_VERSION,
                   "schema": self.CACHE_SCHEMA_VERSION, "resolution_m": self.RESOLUTION_M}
        key = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
        return self.cache_dir / f"{key}.npz"

    @staticmethod
    def _read_dem(parcel: Any, urls: list[str]) -> tuple[np.ndarray, Affine, str, list[str]]:
        datasets = []
        try:
            for url in urls:
                datasets.append(rasterio.open(url))
            mosaic, transform = merge(datasets, bounds=parcel.bounds, nodata=np.nan, masked=True)
            data = np.asarray(mosaic[0].filled(np.nan), dtype="float64")
            crs = datasets[0].crs.to_string() if datasets[0].crs else "EPSG:4326"
            return data, transform, crs, urls
        finally:
            for dataset in datasets:
                dataset.close()

    def _load_or_read(self, parcel: Any, tile_names: list[str]) -> tuple[np.ndarray, Affine, str, list[str], bool]:
        cache_path = self._cache_path(parcel, tile_names)
        if cache_path.exists():
            try:
                cached = np.load(cache_path, allow_pickle=False)
                metadata = json.loads(str(cached["metadata"].item()))
                if metadata.get("algorithm_version") == self.ALGORITHM_VERSION and metadata.get("cache_schema_version") == self.CACHE_SCHEMA_VERSION:
                    return cached["data"], Affine(*metadata["transform"]), metadata["crs"], metadata["urls"], True
            except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
                cache_path.unlink(missing_ok=True)
        urls = [f"{self.BUCKET_URL}/{name}/{name}.tif" for name in tile_names]
        data, transform, crs, urls = self._read_dem(parcel, urls)
        metadata = {"algorithm_version": self.ALGORITHM_VERSION, "cache_schema_version": self.CACHE_SCHEMA_VERSION,
                    "geometry_hash": self._geometry_hash(parcel), "crs": crs, "transform": list(transform)[:6], "urls": urls}
        temporary = cache_path.with_suffix(".tmp.npz")
        np.savez_compressed(temporary, data=data, metadata=json.dumps(metadata, ensure_ascii=True))
        temporary.replace(cache_path)
        return data, transform, crs, urls, False

    @staticmethod
    def _circular_mean_degrees(values: np.ndarray) -> float | None:
        if values.size == 0:
            return None
        radians = np.radians(values)
        angle = math.degrees(math.atan2(float(np.sin(radians).mean()), float(np.cos(radians).mean()))) % 360
        return round(angle, 3)

    @staticmethod
    def _producer_context(indicators: dict[str, float | None]) -> list[str]:
        slope = indicators.get("slope_mean_deg")
        if slope is None:
            return ["No hay una lectura topográfica suficiente para orientar una revisión de campo."]
        return [f"La pendiente media calculada en la parcela es de {slope} grados; comprueba en campo cómo se mueve el agua y dónde se concentra.",
                "La topografía describe el relieve observado, pero por sí sola no confirma erosión, drenaje ni aptitud para un cultivo."]

    def analyze(self, geometry: dict[str, Any]) -> dict[str, Any]:
        parcel = shape(geometry)
        if parcel.is_empty or not parcel.is_valid or parcel.geom_type not in {"Polygon", "MultiPolygon"}:
            return {"status": "partial", "layers": [self._empty_layer("error_de_fuente", "La geometría de la parcela no es válida para el contexto territorial.")], "limitations": ["No fue posible calcular el contexto territorial porque la geometría no es válida."]}
        tile_names = self._tile_names_for_bounds(parcel.bounds)
        layer = self._empty_layer("error_de_fuente", "No fue posible consultar el tile DEM.")
        layer.update({"url": "https://registry.opendata.aws/copernicus-dem/", "tiles": tile_names})
        try:
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF"):
                values, transform, crs, urls, cache_hit = self._load_or_read(parcel, tile_names)
            native_geometry = transform_geom("EPSG:4326", crs, mapping(parcel))
            inside = geometry_mask([native_geometry], out_shape=values.shape, transform=transform, invert=True, all_touched=False)
            valid = inside & np.isfinite(values)
            count = int(np.count_nonzero(valid))
            total = int(np.count_nonzero(inside))
            if count == 0 or total == 0:
                return {"status": "partial", "layers": [self._empty_layer("sin_cobertura", "El DEM no tiene píxeles válidos dentro de la parcela.")], "limitations": ["La cobertura válida del DEM dentro de la parcela es cero."]}
            sample = values[valid]
            lat = (parcel.bounds[1] + parcel.bounds[3]) / 2
            dx = abs(transform.a) * 111320 * math.cos(math.radians(lat))
            dy = abs(transform.e) * 110540
            filled = np.where(np.isfinite(values), values, np.nanmedian(sample))
            gy, gx = np.gradient(filled, dy, dx)
            slope = np.degrees(np.arctan(np.sqrt(gx * gx + gy * gy)))
            aspect = (np.degrees(np.arctan2(-gx, gy)) + 360) % 360
            slope_values = slope[valid]
            aspect_values = aspect[valid]
            indicators = {
                "elevation_min_m": round(float(np.min(sample)), 3), "elevation_max_m": round(float(np.max(sample)), 3),
                "elevation_mean_m": round(float(np.mean(sample)), 3), "elevation_median_m": round(float(np.median(sample)), 3),
                "elevation_std_m": round(float(np.std(sample)), 3), "elevation_p10_m": round(float(np.percentile(sample, 10)), 3),
                "elevation_p90_m": round(float(np.percentile(sample, 90)), 3), "slope_min_deg": round(float(np.min(slope_values)), 3),
                "slope_max_deg": round(float(np.max(slope_values)), 3), "slope_mean_deg": round(float(np.mean(slope_values)), 3),
                "slope_median_deg": round(float(np.median(slope_values)), 3), "slope_p90_deg": round(float(np.percentile(slope_values, 90)), 3),
                "aspect_mean_deg": self._circular_mean_degrees(aspect_values), "relief_range_m": round(float(np.ptp(sample)), 3),
                "topographic_variability_m": round(float(np.std(sample)), 3),
            }
            layer.update({"status": "integrada", "coverage_status": "disponible", "crs": crs, "transform": list(transform)[:6],
                          "valid_pixels": count, "parcel_pixels": total, "valid_coverage_percent": round(count * 100 / total, 3),
                          "cache": "hit" if cache_hit else "miss", "tiles": tile_names, "indicators": indicators,
                          "producer_context": self._producer_context(indicators),
                          "limitations": ["Copernicus DEM GLO-30 tiene resolución nominal de aproximadamente 30 m y es un modelo digital de superficie.",
                                          "La pendiente, orientación y relieve se derivan matemáticamente del DEM dentro de la ventana disponible.",
                                          "Estos valores no demuestran por sí solos erosión, drenaje, agua subterránea, fertilidad ni aptitud agrícola."]})
        except (rasterio.errors.RasterioIOError, ValueError, OSError) as error:
            layer["error_type"] = type(error).__name__
            layer["limitations"] = ["La fuente DEM no respondió o el tile no está disponible para la parcela."]
        return {"status": "available" if layer["status"] == "integrada" else "partial", "generated_at": datetime.now(timezone.utc).isoformat(),
                "parcel_crs": "EPSG:4326", "layers": [layer], "limitations": layer["limitations"]}
