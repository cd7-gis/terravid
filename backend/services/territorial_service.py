"""Parcel-scoped topographic context from Copernicus DEM GLO-30.

The service deliberately stops at reproducible terrain statistics. It does not
infer soil quality, erosion, water availability or crop suitability.
"""

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.merge import merge
from rasterio.transform import Affine
from rasterio.warp import calculate_default_transform, reproject, transform_geom
from shapely.geometry import mapping, shape
from services.administrative_service import AdministrativeService


class TerritorialService:
    SOURCE_ID = "copernicus_dem_global"
    PRODUCT = "Copernicus DEM GLO-30"
    PRODUCT_VERSION = "GLO-30"
    RESOLUTION_M = 30
    ALGORITHM_VERSION = "dem.1.1.0"
    CACHE_SCHEMA_VERSION = "2"
    BUCKET_URL = "https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com"

    def __init__(self, cache_dir: str | Path | None = None, administrative_service: AdministrativeService | None = None):
        root = Path(cache_dir) if cache_dir else Path(__file__).resolve().parent.parent / "cache" / "territorial_dem"
        root.mkdir(parents=True, exist_ok=True)
        self.cache_dir = root
        self.administrative_service = administrative_service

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
                   "schema": self.CACHE_SCHEMA_VERSION, "resolution_m": self.RESOLUTION_M,
                   "context_buffer_degrees": 0.01, "derivative_crs": self._processing_crs(parcel)}
        key = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
        return self.cache_dir / f"{key}.npz"

    @staticmethod
    @staticmethod
    def _processing_crs(parcel: Any) -> str:
        """Choose a local metric UTM CRS for terrain derivatives."""
        lon, lat = parcel.centroid.x, parcel.centroid.y
        zone = max(1, min(60, int(math.floor((lon + 180) / 6) + 1)))
        return f"EPSG:{32600 + zone if lat >= 0 else 32700 + zone}"

    @staticmethod
    def _context_bounds(parcel: Any) -> tuple[float, float, float, float]:
        west, south, east, north = parcel.bounds
        return max(-180.0, west - 0.01), max(-90.0, south - 0.01), min(180.0, east + 0.01), min(90.0, north + 0.01)

    @staticmethod
    def _read_dem(bounds: tuple[float, float, float, float], urls: list[str]) -> tuple[np.ndarray, Affine, str, list[str]]:
        datasets = []
        try:
            for url in urls:
                datasets.append(rasterio.open(url))
            mosaic, transform = merge(datasets, bounds=bounds, nodata=np.nan, masked=True)
            data = np.asarray(mosaic[0].filled(np.nan), dtype="float64")
            crs = datasets[0].crs.to_string() if datasets[0].crs else "EPSG:4326"
            return data, transform, crs, urls
        finally:
            for dataset in datasets:
                dataset.close()

    def _load_or_read(self, parcel: Any, tile_names: list[str], context_bounds: tuple[float, float, float, float]) -> tuple[np.ndarray, Affine, str, list[str], bool]:
        cache_path = self._cache_path(parcel, tile_names)
        if cache_path.exists():
            try:
                cached = np.load(cache_path, allow_pickle=False)
                metadata = json.loads(str(cached["metadata"].item()))
                if (metadata.get("algorithm_version") == self.ALGORITHM_VERSION and
                        metadata.get("cache_schema_version") == self.CACHE_SCHEMA_VERSION and
                        metadata.get("geometry_hash") == self._geometry_hash(parcel) and
                        metadata.get("tile_names") == tile_names and
                        metadata.get("context_bounds") == list(context_bounds)):
                    return cached["data"], Affine(*metadata["transform"]), metadata["crs"], metadata["urls"], True
            except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
                cache_path.unlink(missing_ok=True)
        urls = [f"{self.BUCKET_URL}/{name}/{name}.tif" for name in tile_names]
        data, transform, crs, urls = self._read_dem(context_bounds, urls)
        metadata = {"algorithm_version": self.ALGORITHM_VERSION, "cache_schema_version": self.CACHE_SCHEMA_VERSION,
                    "geometry_hash": self._geometry_hash(parcel), "tile_names": tile_names,
                    "context_bounds": list(context_bounds), "crs": crs, "transform": list(transform)[:6], "urls": urls}
        temporary = cache_path.with_name(f"{cache_path.stem}.{uuid.uuid4().hex}.tmp.npz")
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
            return {"status": "partial", "administrative": self.administrative_service.resolve(geometry) if self.administrative_service else None, "layers": [self._empty_layer("error_de_fuente", "La geometría de la parcela no es válida para el contexto territorial.")], "limitations": ["No fue posible calcular el contexto territorial porque la geometría no es válida."]}
        administrative = self.administrative_service.resolve(geometry) if self.administrative_service else None
        context_bounds = self._context_bounds(parcel)
        tile_names = self._tile_names_for_bounds(context_bounds)
        processing_crs = self._processing_crs(parcel)
        layer = self._empty_layer("error_de_fuente", "No fue posible consultar el tile DEM.")
        layer.update({"url": "https://registry.opendata.aws/copernicus-dem/", "tiles": tile_names})
        try:
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF"):
                values, transform, crs, urls, cache_hit = self._load_or_read(parcel, tile_names, context_bounds)
            source_bounds = rasterio.transform.array_bounds(values.shape[0], values.shape[1], transform)
            metric_transform, metric_width, metric_height = calculate_default_transform(
                crs, processing_crs, values.shape[1], values.shape[0], *source_bounds, resolution=self.RESOLUTION_M
            )
            metric_values = np.full((metric_height, metric_width), np.nan, dtype="float64")
            reproject(values, metric_values, src_transform=transform, src_crs=crs, dst_transform=metric_transform,
                      dst_crs=processing_crs, src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.bilinear)
            native_geometry = transform_geom("EPSG:4326", processing_crs, mapping(parcel))
            inside = geometry_mask([native_geometry], out_shape=metric_values.shape, transform=metric_transform, invert=True, all_touched=False)
            valid = inside & np.isfinite(metric_values)
            count = int(np.count_nonzero(valid))
            total = int(np.count_nonzero(inside))
            if count == 0 or total == 0:
                return {"status": "partial", "administrative": administrative, "layers": [self._empty_layer("sin_cobertura", "El DEM no tiene píxeles válidos dentro de la parcela.")], "limitations": ["La cobertura válida del DEM dentro de la parcela es cero."]}
            sample = metric_values[valid]
            dx = abs(metric_transform.a)
            dy = abs(metric_transform.e)
            gy, gx = np.gradient(metric_values, dy, dx)
            slope = np.degrees(np.arctan(np.sqrt(gx * gx + gy * gy)))
            aspect = (np.degrees(np.arctan2(-gx, gy)) + 360) % 360
            valid_slope = valid & np.isfinite(slope)
            slope_values = slope[valid_slope]
            aspect_values = aspect[valid_slope & (slope >= 0.5)]
            indicators = {
                "elevation_min_m": round(float(np.min(sample)), 3), "elevation_max_m": round(float(np.max(sample)), 3),
                "elevation_mean_m": round(float(np.mean(sample)), 3), "elevation_median_m": round(float(np.median(sample)), 3),
                "elevation_std_m": round(float(np.std(sample)), 3), "elevation_p10_m": round(float(np.percentile(sample, 10)), 3),
                "elevation_p90_m": round(float(np.percentile(sample, 90)), 3), "slope_min_deg": round(float(np.min(slope_values)), 3),
                "slope_max_deg": round(float(np.max(slope_values)), 3), "slope_mean_deg": round(float(np.mean(slope_values)), 3),
                "slope_median_deg": round(float(np.median(slope_values)), 3), "slope_p90_deg": round(float(np.percentile(slope_values, 90)), 3),
                "aspect_mean_deg": self._circular_mean_degrees(aspect_values), "aspect_min_slope_deg": 0.5,
                "relief_range_m": round(float(np.ptp(sample)), 3),
                "topographic_variability_m": round(float(np.std(sample)), 3),
            }
            layer.update({"status": "integrada", "coverage_status": "disponible", "crs": processing_crs,
                          "source_crs": crs, "transform": list(metric_transform)[:6], "resolution_effective_m": round(dx, 3),
                          "valid_pixels": count, "slope_valid_pixels": int(np.count_nonzero(valid_slope)), "parcel_pixels": total,
                          "valid_coverage_percent": round(count * 100 / total, 3),
                          "cache": "hit" if cache_hit else "miss", "tiles": tile_names, "indicators": indicators,
                          "producer_context": self._producer_context(indicators),
                          "limitations": ["Copernicus DEM GLO-30 tiene resolución nominal de aproximadamente 30 m y es un modelo digital de superficie.",
                                          "La pendiente, orientación y relieve se derivan en una cuadrícula métrica UTM con una ventana de contexto alrededor de la parcela; los bordes o NoData pueden reducir los píxeles válidos.",
                                          "Estos valores no demuestran por sí solos erosión, drenaje, agua subterránea, fertilidad ni aptitud agrícola."]})
        except (rasterio.errors.RasterioIOError, ValueError, OSError) as error:
            layer["error_type"] = type(error).__name__
            layer["limitations"] = ["La fuente DEM no respondió o el tile no está disponible para la parcela."]
        return {"status": "available" if layer["status"] == "integrada" else "partial", "generated_at": datetime.now(timezone.utc).isoformat(), "administrative": administrative,
                "parcel_crs": "EPSG:4326", "layers": [layer], "limitations": layer["limitations"]}
