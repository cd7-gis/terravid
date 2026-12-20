import os

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif,.TIF")

from concurrent.futures import ALL_COMPLETED, ThreadPoolExecutor, wait
from datetime import date
import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Callable

import httpx
import numpy as np
import planetary_computer
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.windows import Window, from_bounds
from rasterio.warp import transform_bounds, transform_geom
from pyproj import Transformer
from shapely.geometry import mapping
from shapely.ops import transform
from pystac_client import Client
from pystac_client.stac_api_io import StacApiIO
from urllib3.util.retry import Retry

from analysis.radar import radar_change
from config import Settings

logger = logging.getLogger(__name__)
REQUIRED_ASSETS = ("B02", "B03", "B04", "B05", "B08", "B8A", "SCL")
CACHE_SCHEMA_VERSION = "3"
ALGORITHM_VERSION = "m2.2.0"


def normalized_geometry_hash(geometry: Any) -> str:
    """Hash the complete normalized geometry, not only its bounding box."""
    payload = json.dumps(mapping(geometry), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def asset_grid_signature(item: Any, key: str) -> str:
    """Capture STAC projection metadata that defines an asset's native grid."""
    names = {"B02": ("blue", "B02"), "B03": ("green", "B03"), "B04": ("red", "B04"),
             "B05": ("rededge1", "B05"), "B08": ("nir", "B08"), "B8A": ("nir08", "B8A"),
             "B12": ("swir22", "B12"), "SCL": ("scl", "SCL"), "vv": ("vv",), "vh": ("vh",)}
    asset = next((item.assets[name] for name in names[key] if name in item.assets), None)
    if asset is None:
        raise KeyError(key)
    fields = getattr(asset, "extra_fields", {}) or {}
    projection = {name: fields.get(name) for name in ("proj:epsg", "proj:shape", "proj:transform", "proj:bbox")}
    projection["href"] = asset.href
    return hashlib.sha256(json.dumps(projection, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")).hexdigest()[:32]


def asset_cache_key(scene_id: str, band: str, bbox_hash: str, resolution_m: int,
                    crs_destino: str, metodo_remuestreo: str, version_algoritmo: str,
                    parametros_cientificos_hash: str,
                    cache_schema_version: str = CACHE_SCHEMA_VERSION,
                    grid_signature: str = "") -> str:
    return "|".join((scene_id, band, bbox_hash, str(resolution_m), crs_destino,
                     metodo_remuestreo, version_algoritmo, parametros_cientificos_hash,
                     grid_signature, cache_schema_version))


def execute_with_timeout(tasks: dict[str, Callable[[], Any]], max_workers: int, timeout_seconds: float) -> tuple[dict[str, Any], dict[str, Any]]:
    executor = ThreadPoolExecutor(max_workers=max_workers)
    try:
        futures = {executor.submit(task): name for name, task in tasks.items()}
        done, not_done = wait(futures, timeout=timeout_seconds, return_when=ALL_COMPLETED)
        expired = [futures[future] for future in not_done if future.running()]
        cancelled = [futures[future] for future in not_done if not future.running()]
        for future in not_done:
            future.cancel()
        results = {}
        failed = {}
        for future in done:
            name = futures[future]
            if future.cancelled():
                continue
            try:
                results[name] = future.result()
            except Exception as error:
                failed[name] = f"{type(error).__name__}: {error}"
                logger.error("Activo %s falló: %s", name, failed[name])
        return results, {"expired": expired, "cancelled": cancelled, "failed": failed}
    finally:
        executor.shutdown(wait=False, cancel_futures=True)


class PlanetaryComputerProvider:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.cache_dir = Path(settings.analysis_cache_dir)
        if not self.cache_dir.is_absolute():
            self.cache_dir = Path(__file__).resolve().parent.parent / self.cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _catalog(self) -> Client:
        retry = Retry(total=5, backoff_factor=8, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=frozenset({"GET", "POST"}))
        stac_io = StacApiIO(max_retries=retry, timeout=self.settings.api_timeout_seconds)
        modifier = planetary_computer.sign_inplace if "planetarycomputer" in self.settings.stac_api_url else None
        return Client.open(self.settings.stac_api_url, stac_io=stac_io, modifier=modifier)

    def _items(self, geometry: Any, start: date, end: date, collection: str):
        to_area = Transformer.from_crs("EPSG:4326", "EPSG:9377", always_xy=True)
        to_wgs84 = Transformer.from_crs("EPSG:9377", "EPSG:4326", always_xy=True)
        search_geometry = transform(to_wgs84.transform, transform(to_area.transform, geometry).buffer(100))
        return list(self._catalog().search(collections=[collection], intersects=mapping(search_geometry),
            datetime=f"{start.isoformat()}/{end.isoformat()}",
            query={"eo:cloud_cover": {"lt": self.settings.analysis_cloud_cover_max}} if collection == "sentinel-2-l2a" else None,
            limit=250, max_items=self.settings.analysis_max_items).items())

    def _asset_href(self, item, key: str) -> str:
        names = {"B02": ("blue", "B02"), "B03": ("green", "B03"), "B04": ("red", "B04"),
                 "B05": ("rededge1", "B05"), "B08": ("nir", "B08"), "B8A": ("nir08", "B8A"),
                 "B12": ("swir22", "B12"), "SCL": ("scl", "SCL")}
        for candidate in names[key]:
            if candidate in item.assets:
                return item.assets[candidate].href
        raise KeyError(key)

    def _reference_shape(self, item, geometry: Any) -> tuple[int, int]:
        """Return the 10 m output shape from B04 for this parcel window."""
        href = self._asset_href(item, "B04")
        with rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            AWS_NO_SIGN_REQUEST="YES",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF",
            GDAL_HTTP_TIMEOUT=int(self.settings.analysis_asset_timeout_seconds),
            CPL_VSIL_CURL_TIMEOUT=str(int(self.settings.analysis_asset_timeout_seconds)),
        ):
            with rasterio.open(href) as source:
                if source.crs is None or source.transform.is_identity:
                    raise ValueError("B04 no tiene transform o CRS georreferenciado válido.")
                bounds = transform_bounds("EPSG:4326", source.crs, *geometry.bounds, densify_pts=21)
                window = from_bounds(*bounds, transform=source.transform).round_offsets().round_lengths()
                window = window.intersection(Window(0, 0, source.width, source.height))
                if window.width <= 0 or window.height <= 0:
                    raise ValueError(f"Ventana vacía para B04: bounds={bounds}, crs={source.crs}")
                target_resolution = 10 / 111_320 if source.crs.is_geographic else 10
                target_width = int((bounds[2] - bounds[0]) / target_resolution)
                target_height = int((bounds[3] - bounds[1]) / target_resolution)
                if target_width <= 0 or target_height <= 0:
                    raise ValueError(f"out_shape inválido para B04: {(target_height, target_width)}")
                return target_height, target_width

    def _read_asset(self, item, key: str, geometry: Any, resolution_m: int, overview_level: int | None,
                    params_hash: str, reference_shape: tuple[int, int] | None = None, return_metadata: bool = False):
        href = self._asset_href(item, key)
        geometry_hash = normalized_geometry_hash(geometry)
        grid_signature = asset_grid_signature(item, key)
        resampling_name = "nearest" if key == "SCL" else "bilinear"
        cache_key = asset_cache_key(item.id, key, geometry_hash, resolution_m, "EPSG:9377", resampling_name,
                                    ALGORITHM_VERSION, params_hash, grid_signature=grid_signature)
        cache_path = self.cache_dir / f"{hashlib.sha256(cache_key.encode()).hexdigest()[:32]}.npy"
        metadata_path = cache_path.with_suffix(".json")
        if cache_path.exists() and metadata_path.exists():
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                if metadata.get("cache_key") == cache_key and (not return_metadata or metadata.get("crs")):
                    loaded = np.load(cache_path, allow_pickle=False)
                    return (loaded, metadata) if return_metadata else loaded
            except (OSError, ValueError, TypeError):
                pass
            cache_path.unlink(missing_ok=True)
            metadata_path.unlink(missing_ok=True)
        # Earth Search COGs are read through a window and resampled with
        # out_shape. Their overview layout is not assumed. Planetary Computer
        # remains compatible with the optional overview fallback.
        use_overview = "planetarycomputer" in self.settings.stac_api_url
        open_kwargs = {"overview_level": overview_level} if overview_level is not None and use_overview else {}
        # rasterio.Env is thread-local. Keep the Earth Search GDAL options in
        # the task itself so worker threads receive the same COG configuration.
        with rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            AWS_NO_SIGN_REQUEST="YES",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF",
            GDAL_HTTP_TIMEOUT=int(self.settings.analysis_asset_timeout_seconds),
            CPL_VSIL_CURL_TIMEOUT=str(int(self.settings.analysis_asset_timeout_seconds)),
        ):
            with rasterio.open(href, **open_kwargs) as source:
                if source.crs is None or source.transform.is_identity:
                    raise ValueError(f"Activo {key} no tiene transform o CRS georreferenciado válido.")
                bounds_wgs84 = geometry.bounds
                bounds_raster = transform_bounds("EPSG:4326", source.crs, *bounds_wgs84, densify_pts=21)
                logger.debug("CRS raster=%s, bounds_wgs84=%s, bounds_raster=%s", source.crs, bounds_wgs84, bounds_raster)
                left, bottom, right, top = bounds_raster
                window = from_bounds(left, bottom, right, top, transform=source.transform).round_offsets().round_lengths()
                window = window.intersection(Window(0, 0, source.width, source.height))
                if window.width <= 0 or window.height <= 0:
                    raise ValueError(f"Ventana vacía para activo {key}.")
                target_resolution = resolution_m / 111_320 if source.crs.is_geographic else resolution_m
                target_height, target_width = reference_shape or (
                    int((top - bottom) / target_resolution), int((right - left) / target_resolution))
                if target_width <= 0 or target_height <= 0:
                    raise ValueError(f"out_shape inválido para {key}: {(target_height, target_width)}, resolución={target_resolution}")
                data = source.read(1, window=window, out_shape=(target_height, target_width),
                                   resampling=Resampling.nearest if key == "SCL" else Resampling.bilinear)
                logger.info("Escena %s activo %s: ventana width=%s height=%s shape=%s crs=%s",
                            item.id, key, window.width, window.height, data.shape, source.crs)
                parcel_geometry = transform_geom("EPSG:4326", source.crs, mapping(geometry))
                scale_x = window.width / target_width
                scale_y = window.height / target_height
                output_transform = source.window_transform(window) * rasterio.Affine.scale(scale_x, scale_y)
                parcel_mask = rasterize([(parcel_geometry, 1)], out_shape=(target_height, target_width),
                                        transform=output_transform, fill=0, dtype="uint8", all_touched=False)
                if key == "SCL":
                    valid_mask = (parcel_mask.astype(bool) & ~np.isin(data, [0, 1, 3, 8, 9, 10, 11])
                                  & np.isfinite(data))
                else:
                    valid_mask = parcel_mask.astype(bool) & np.isfinite(data)
                parcel_pixels = int(np.count_nonzero(parcel_mask))
                pct_valid = (np.count_nonzero(valid_mask) * 100 / parcel_pixels) if parcel_pixels else 0.0
                logger.info("Activo %s: href=%s, shape=%s, pct_validos=%.1f%%", key, href[:80], data.shape, pct_valid)
                if key == "SCL":
                    data[parcel_mask == 0] = 0
        temporary = cache_path.with_suffix(".tmp.npy")
        np.save(temporary, data, allow_pickle=False)
        temporary.replace(cache_path)
        serialized_metadata = {"cache_key": cache_key, "cache_schema_version": CACHE_SCHEMA_VERSION,
                               "geometry_hash": geometry_hash, "grid_signature": grid_signature,
                               "algorithm_version": ALGORITHM_VERSION, "resolution_m": resolution_m,
                               "resampling": resampling_name,
                               "shape": list(data.shape), "dtype": str(data.dtype), "crs": source.crs.to_string(),
                               "transform": list(output_transform), "width": int(target_width), "height": int(target_height),
                               "bounds": list(rasterio.transform.array_bounds(target_height, target_width, output_transform))}
        metadata_path.write_text(json.dumps(serialized_metadata), encoding="utf-8")
        return (data, serialized_metadata) if return_metadata else data

    def optical_observations(self, geometry: Any, start: date, end: date, resolution_m: int | dict[str, int] = 40) -> list[dict[str, Any]]:
        items = self._items(geometry, start, end, "sentinel-2-l2a")
        self.last_optical_candidates = len(items)
        resolutions = resolution_m if isinstance(resolution_m, dict) else {key: resolution_m for key in REQUIRED_ASSETS}
        max_resolution = max(resolutions.values())
        if max_resolution <= 10:
            levels = {key: None for key in REQUIRED_ASSETS}
        elif max_resolution <= 20:
            levels = {key: (1 if resolutions[key] > 10 else None) for key in REQUIRED_ASSETS}
        else:
            levels = {key: (2 if resolutions[key] >= 40 and key in {"B02", "B03", "B04", "B08"} else (1 if key in {"B05", "B8A", "SCL"} else None)) for key in REQUIRED_ASSETS}
        params_hash = hashlib.sha256(repr((self.settings.analysis_cloud_cover_max, "grid10", "bilinear", "sentinel-2-l2a")).encode()).hexdigest()[:16]

        def load_scene(item):
            try:
                reference_shape = self._reference_shape(item, geometry)
            except Exception as error:
                logger.error("Escena %s no pudo obtener la grilla B04: %s: %s", item.id, type(error).__name__, error)
                return None
            logger.info("Escena %s: grilla de referencia B04 shape=%s", item.id, reference_shape)
            reference_shape_20m = self._reference_shape_for(item, "B05", geometry, 20)
            ten_m_bands = {"B02", "B03", "B04", "B08"}
            tasks = {key: (lambda key=key: self._read_asset(
                item, key, geometry, 10 if key in ten_m_bands else 20, None, params_hash,
                reference_shape if key in ten_m_bands else reference_shape_20m, True
            )) for key in REQUIRED_ASSETS}
            data, diagnostics = execute_with_timeout(tasks, self.settings.analysis_download_workers, self.settings.analysis_download_timeout_seconds)
            incomplete_count = len(diagnostics["expired"]) + len(diagnostics["cancelled"]) + len(diagnostics["failed"])
            if incomplete_count:
                logger.warning("Escena %s: activos expirados=%s cancelados=%s fallidos=%s", item.id, diagnostics["expired"], diagnostics["cancelled"], diagnostics["failed"])
            if incomplete_count / len(REQUIRED_ASSETS) > 0.30 or set(data) != set(REQUIRED_ASSETS):
                logger.warning("Escena %s marcada incompleta", item.id)
                return None
            grid_metadata = data["B04"][1]
            grid_metadata_by_index = {"ndvi": data["B04"][1], "gndvi": data["B04"][1],
                                      "evi": data["B04"][1], "ndre": data["B05"][1]}
            arrays = {key: value[0] for key, value in data.items()}
            scl_values, scl_counts = np.unique(arrays["SCL"], return_counts=True)
            logger.info("Escena %s: distribución SCL=%s", item.id,
                        dict(zip(scl_values.astype(int).tolist(), scl_counts.astype(int).tolist())))
            observed = item.datetime.date().isoformat() if item.datetime else item.properties.get("datetime", "")[:10]
            return {"date": observed, "scene_id": item.id, "bands": {key: arrays[key] for key in REQUIRED_ASSETS if key != "SCL"},
                    "scl": arrays["SCL"], "grid_metadata": grid_metadata,
                    "grid_metadata_by_index": grid_metadata_by_index,
                    "cloud_cover": item.properties.get("eo:cloud_cover")}

        executor = ThreadPoolExecutor(max_workers=self.settings.analysis_download_workers)
        try:
            futures = [executor.submit(load_scene, item) for item in items]
            done, not_done = wait(futures, timeout=self.settings.analysis_scene_timeout_seconds, return_when=ALL_COMPLETED)
            for future in not_done:
                future.cancel()
            if not_done:
                logger.warning("%s escenas canceladas por timeout global de %ss", len(not_done), self.settings.analysis_scene_timeout_seconds)
            observations = [future.result() for future in done if not future.cancelled() and future.exception() is None and future.result()]
        finally:
            executor.shutdown(wait=False, cancel_futures=True)
        return sorted(observations, key=lambda observation: observation["date"])

    def _reference_shape_for(self, item, key: str, geometry: Any, resolution_m: int) -> tuple[int, int]:
        href = self._asset_href(item, key)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", AWS_NO_SIGN_REQUEST="YES",
                          CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.TIF",
                          GDAL_HTTP_TIMEOUT=int(self.settings.analysis_asset_timeout_seconds),
                          CPL_VSIL_CURL_TIMEOUT=str(int(self.settings.analysis_asset_timeout_seconds))):
            with rasterio.open(href) as source:
                bounds = transform_bounds("EPSG:4326", source.crs, *geometry.bounds, densify_pts=21)
                resolution = 10 / 111_320 if source.crs.is_geographic else resolution_m
                height = int((bounds[3] - bounds[1]) / resolution)
                width = int((bounds[2] - bounds[0]) / resolution)
                if width <= 0 or height <= 0:
                    raise ValueError(f"out_shape inválido para {key}: {(height, width)}")
                return height, width

    def fire_pair(self, geometry: Any, pre_start: date, pre_end: date, post_start: date, post_end: date) -> dict[str, Any]:
        def read_period(start: date, end: date) -> dict[str, Any]:
            items = self._items(geometry, start, end, "sentinel-2-l2a")
            if not items:
                raise ValueError(f"No hay escenas Sentinel-2 válidas en {start.isoformat()}/{end.isoformat()}.")
            item = sorted(items, key=lambda value: value.datetime or date.min)[-1]
            reference_shape = self._reference_shape_for(item, "B12", geometry, 20)
            params_hash = hashlib.sha256(repr(("fire", start.isoformat(), end.isoformat())).encode()).hexdigest()[:16]
            tasks = {key: (lambda key=key: self._read_asset(item, key, geometry, 20, None, params_hash, reference_shape, True))
                     for key in ("B08", "B12")}
            data, diagnostics = execute_with_timeout(tasks, min(2, self.settings.analysis_download_workers), self.settings.analysis_download_timeout_seconds)
            if diagnostics["expired"] or diagnostics["failed"] or set(data) != {"B08", "B12"}:
                raise ValueError(f"No fue posible leer B08/B12 para la escena {item.id}.")
            return {"scene_id": item.id, "date": item.datetime.date().isoformat() if item.datetime else item.properties.get("datetime", "")[:10],
                    "cloud_cover": item.properties.get("eo:cloud_cover"), "nir": data["B08"][0], "swir2": data["B12"][0],
                    "metadata": data["B12"][1]}

        return {"pre": read_period(pre_start, pre_end), "post": read_period(post_start, post_end)}

    def radar_observations(self, geometry: Any, start: date, end: date) -> list[dict[str, Any]]:
        items = self._items(geometry, start, end, "sentinel-1-rtc")
        parsed = []
        for item in items:
            try:
                vv = self._read_asset(item, "vv", geometry, 40, None, "radar")
                vh = self._read_asset(item, "vh", geometry, 40, None, "radar")
                unit = str(item.assets["vv"].extra_fields.get("unit", "dB"))
                parsed.append({"date": item.datetime.date().isoformat() if item.datetime else "", "vv": vv, "vh": vh, "unit": unit,
                               "orbit": item.properties.get("sat:relative_orbit"), "geometry": item.properties.get("sar:instrument_mode")})
            except (KeyError, OSError, ValueError, rasterio.errors.RasterioIOError):
                continue
        if not parsed:
            return []
        current = parsed[-1]
        historical = [item for item in parsed[:-1] if item["orbit"] == current["orbit"] and item["geometry"] == current["geometry"]]
        return [{"indicators": {"vv": radar_change(current["vv"], [item["vv"] for item in historical], current["unit"]),
                                 "vh": radar_change(current["vh"], [item["vh"] for item in historical], current["unit"]),
                                 "orbita_relativa": current["orbit"], "geometria_adquisicion": current["geometry"]}}]

    def precipitation(self, latitude: float, longitude: float, start: date, end: date) -> dict[str, Any]:
        response = httpx.get(self.settings.nasa_power_api_url, params={"parameters": "PRECTOTCORR", "community": "AG",
            "longitude": longitude, "latitude": latitude, "start": start.strftime("%Y%m%d"), "end": end.strftime("%Y%m%d"), "format": "JSON"},
            timeout=max(30.0, self.settings.api_timeout_seconds))
        response.raise_for_status()
        return response.json()
