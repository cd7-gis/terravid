import csv
import hashlib
import json
import logging
import secrets
import struct
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import Transformer
from shapely.geometry import shape
from rasterio.transform import Affine

from config import Settings
from services.storage_service import StorageService

logger = logging.getLogger(__name__)
EXPORT_FORMATS = {"png", "geotiff", "pdf", "csv"}
INDICATORS = {"NDVI": "ndvi", "GNDVI": "gndvi", "NDRE": "ndre", "EVI": "evi"}
RGB_INDICATOR = "RGB"
EXPORT_ID_RE = r"^[A-Za-z0-9_-]{32,128}$"


class ArtifactStore:
    def __init__(self, settings: Settings):
        root = Path(settings.export_dir)
        self.root = root if root.is_absolute() else Path(__file__).resolve().parent.parent / root
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir(parents=True, exist_ok=True)

    def save_indices(self, context: Any, observation: dict[str, Any]) -> None:
        key = context.params.get("artifact_key")
        metadata = observation.get("grid_metadata")
        indices = observation.get("indices")
        if not key or not isinstance(metadata, dict) or not isinstance(indices, dict):
            return
        target = self.artifacts / key
        target.mkdir(parents=True, exist_ok=True)
        for name, array_key in INDICATORS.items():
            array = indices.get(array_key)
            if isinstance(array, np.ndarray):
                temporary = target / f"{array_key}.{secrets.token_hex(8)}.tmp.npy"
                np.save(temporary, array.astype("float32"), allow_pickle=False)
                temporary.replace(target / f"{array_key}.npy")
        bands = observation.get("bands") or {}
        valid_mask = indices.get("valid_10m") if isinstance(indices, dict) else None
        if all(isinstance(bands.get(key), np.ndarray) for key in ("B04", "B03", "B02")):
            rgb = np.stack([bands["B04"], bands["B03"], bands["B02"]]).astype("float32") / 10_000
            if isinstance(valid_mask, np.ndarray) and valid_mask.shape == rgb.shape[1:]:
                rgb[:, ~valid_mask] = np.nan
            temporary = target / f"rgb.{secrets.token_hex(8)}.tmp.npy"
            np.save(temporary, rgb, allow_pickle=False)
            temporary.replace(target / "rgb.npy")
        (target / "metadata.json").write_text(json.dumps({
            "scene_id": observation.get("scene_id"), "date": observation.get("date"),
            "crs": metadata.get("crs"), "transform": metadata.get("transform"),
            "width": metadata.get("width"), "height": metadata.get("height"),
            "bounds": metadata.get("bounds"), "dtype": "float32", "nodata": None,
            "grids_by_index": observation.get("grid_metadata_by_index") or {},
            "source": "Sentinel-2 L2A / Earth Search", "artifact_key": key,
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    def indicator(self, artifact_key: str | None, indicator: str) -> tuple[np.ndarray, dict] | None:
        if indicator == RGB_INDICATOR:
            return self.rgb(artifact_key)
        if not artifact_key or indicator not in INDICATORS:
            return None
        directory = self.artifacts / artifact_key
        metadata_path = directory / "metadata.json"
        data_path = directory / f"{INDICATORS[indicator]}.npy"
        if not metadata_path.exists() or not data_path.exists():
            return None
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            grid_metadata = (metadata.get("grids_by_index") or {}).get(indicator.lower())
            if isinstance(grid_metadata, dict):
                metadata = {**metadata, **grid_metadata}
            return np.load(data_path, allow_pickle=False), metadata
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return None

    def rgb(self, artifact_key: str | None) -> tuple[np.ndarray, dict] | None:
        if not artifact_key:
            return None
        directory = self.artifacts / artifact_key
        metadata_path = directory / "metadata.json"
        data_path = directory / "rgb.npy"
        if not metadata_path.exists() or not data_path.exists():
            return None
        try:
            data = np.load(data_path, allow_pickle=False)
            if data.ndim != 3 or data.shape[0] != 3:
                return None
            return data, json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            return None
class ExportService:
    def __init__(self, settings: Settings, storage: StorageService):
        self.settings = settings
        self.storage = storage
        root = Path(settings.export_dir)
        self.root = root if root.is_absolute() else Path(__file__).resolve().parent.parent / root
        self.root.mkdir(parents=True, exist_ok=True)
        self.artifacts = ArtifactStore(settings)

    def available_formats(self, result: dict) -> list[dict[str, str]]:
        available = [{"format": "csv", "label": "Tabla de indicadores"}, {"format": "pdf", "label": "Informe técnico"}]
        artifact_key = result.get("parametros_analisis", {}).get("artifact_key")
        if self.artifacts.indicator(artifact_key, "NDVI") is not None:
            available.extend(({"format": "geotiff", "label": "Datos GeoTIFF"}, {"format": "png", "label": "Mapa PNG"}))
        return available

    def create(self, analysis_id: str, result_record: dict, format_name: str, indicator: str | None) -> dict:
        if format_name not in EXPORT_FORMATS:
            raise ValueError("Formato de exportación no permitido.")
        normalized_indicator = (indicator or "NDVI").upper()
        if format_name in {"png", "geotiff"} and normalized_indicator not in {*INDICATORS, RGB_INDICATOR}:
            raise ValueError("Indicador no disponible para exportación.")
        now = datetime.now(timezone.utc)
        export_id = secrets.token_urlsafe(32)
        record = {"export_id": export_id, "analysis_id": analysis_id, "format": format_name,
                  "indicator": normalized_indicator if format_name in {"png", "geotiff"} else None,
                  "status": "processing", "created_at": now.isoformat(),
                  "expires_at": (now + timedelta(seconds=self.settings.export_ttl_seconds)).isoformat()}
        self.storage.put_export_record(record)
        extension = "tif" if format_name == "geotiff" else format_name
        path = self.root / f"{export_id}.{extension}"
        try:
            if format_name == "csv":
                mime = "text/csv; charset=utf-8"
                self._write_csv(path, analysis_id, result_record["parcela_id"], result_record["result"])
            elif format_name == "pdf":
                mime = "application/pdf"
                self._write_pdf(path, analysis_id, result_record["parcela_id"], result_record["result"], self._map_artifact(result_record, "NDVI"), result_record.get("parcel_version_id"))
            else:
                artifact = self.artifacts.indicator(result_record["result"].get("parametros_analisis", {}).get("artifact_key"), normalized_indicator)
                if artifact is None:
                    raise FileNotFoundError("El ráster derivado no está disponible para este análisis.")
                array, metadata = artifact
                if format_name == "geotiff":
                    mime = "image/tiff"
                    self._write_geotiff(path, array, metadata, normalized_indicator)
                else:
                    mime = "image/png"
                    self._write_png(path, array, metadata, self._parcel_geometry(result_record), normalized_indicator, analysis_id, result_record["parcela_id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.storage.update_export_record(export_id, status="completed", filename=path.name, mime_type=mime,
                                              file_size=path.stat().st_size, checksum=digest)
        except Exception as error:
            path.unlink(missing_ok=True)
            logger.error("Exportación %s falló: %s: %s", export_id, type(error).__name__, error)
            self.storage.update_export_record(export_id, status="failed", error_message="No fue posible generar el archivo.")
        return self.storage.get_export_record(export_id)

    def _parcel_geometry(self, result_record: dict) -> dict | None:
        version_id = result_record.get("parcel_version_id")
        if not version_id:
            return None
        version = self.storage.get_parcel_version_by_id(version_id)
        return json.loads(version["geometry_json"]) if version else None

    def _map_artifact(self, result_record: dict, indicator: str) -> tuple[np.ndarray, dict, dict | None] | None:
        artifact = self.artifacts.indicator(result_record["result"].get("parametros_analisis", {}).get("artifact_key"), indicator)
        return (*artifact, self._parcel_geometry(result_record)) if artifact else None

    def file_path(self, record: dict) -> Path:
        path = self.root / str(record.get("filename", ""))
        if path.parent != self.root or not path.name:
            raise ValueError("Ruta de exportación inválida.")
        return path

    @staticmethod
    def _write_csv(path: Path, analysis_id: str, parcela_id: str, result: dict) -> None:
        fields = ["analysis_id", "parcela_id", "fecha_analisis", "indicador", "valor", "unidad", "cobertura_valida", "calidad_datos", "resolucion_espacial_m", "fuente", "observaciones"]
        rows = []
        for key, unit in (("ndvi_medio", "adimensional"), ("gndvi_medio", "adimensional"), ("ndre_medio", "adimensional"), ("evi_medio", "adimensional"), ("vci_medio", "porcentaje"), ("anomalia_ndvi_porcentaje", "porcentaje")):
            rows.append([analysis_id, parcela_id, result.get("fecha_ultima_observacion"), key.replace("_medio", "").upper(), result.get(key), unit, result.get("porcentaje_pixeles_validos"), result.get("calidad_datos"), result.get("resolucion_efectiva_m"), "TerraVida", "; ".join(result.get("limitaciones", []))])
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(fields)
            writer.writerows(rows)

    @staticmethod
    def _pdf_escape(value: Any) -> str:
        return str(value).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def _write_pdf(self, path: Path, analysis_id: str, parcela_id: str, result: dict, map_artifact=None, parcel_version_id: str | None = None) -> None:
        lines = ["TerraVida - Informe técnico", f"Análisis: {analysis_id}", f"Parcela: {parcela_id}", f"Versión geométrica: {parcel_version_id or 'No disponible'}", f"Observación: {result.get('fecha_ultima_observacion') or 'No disponible'}", f"Generado: {datetime.now(timezone.utc).isoformat()}", "", "Mapa temático: NDVI derivado del ráster del mismo análisis.", "Metodología: NDVI=(B08-B04)/(B08+B04); reflectancia escalada /10000.", "Resultados medidos:"]
        for key in ("ndvi_medio", "gndvi_medio", "ndre_medio", "evi_medio", "vci_medio"):
            lines.append(f"{key}: {result.get(key) if result.get(key) is not None else 'No disponible'}")
        lines.extend(["", f"Calidad de datos: {result.get('calidad_datos')}", f"Cobertura válida: {result.get('porcentaje_pixeles_validos')}", "", "Limitaciones:"])
        lines.extend(result.get("limitaciones", [])[:8])
        if map_artifact:
            lines.append("El mapa conserva la orientación, extensión y CRS del ráster; NoData se representa en gris.")
        image_object = None
        image_command = ""
        if map_artifact:
            array, metadata, geometry = map_artifact
            rgb, image_width, image_height = self._render_map(array, metadata, geometry, "NDVI", analysis_id, parcela_id)
            compressed = zlib.compress(rgb, 9)
            image_object = f"<< /Type /XObject /Subtype /Image /Width {image_width} /Height {image_height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length {len(compressed)} >>\nstream\n".encode("latin-1") + compressed + b"\nendstream"
            image_command = "q 512 0 0 300 50 250 cm /Im1 Do Q\n"
        text_stream = "BT /F1 10 Tf 50 780 Td " + " ".join(f"({self._pdf_escape(line[:110])}) Tj 0 -16 Td" for line in lines) + " ET\n"
        stream = image_command + text_stream
        page_resources = "<< /Font << /F1 4 0 R >> /XObject << /Im1 5 0 R >> >>" if image_object else "<< /Font << /F1 4 0 R >> >>"
        content_index = 6 if image_object else 5
        objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>", f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources {page_resources} /Contents {content_index} 0 R >>", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
        if image_object:
            objects.append(image_object)
        objects.append(f"<< /Length {len(stream.encode('latin-1', 'replace'))} >>\nstream\n{stream}\nendstream")
        output = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for index, obj in enumerate(objects, 1):
            offsets.append(len(output)); output.extend(f"{index} 0 obj\n".encode("latin-1", "replace")); output.extend(obj if isinstance(obj, bytes) else obj.encode("latin-1", "replace")); output.extend(b"\nendobj\n")
        xref = len(output); output.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
        for offset in offsets[1:]: output.extend(f"{offset:010d} 00000 n \n".encode())
        output.extend(f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
        path.write_bytes(output)

    @staticmethod
    def _write_geotiff(path: Path, array: np.ndarray, metadata: dict, indicator: str) -> None:
        transform = Affine(*metadata["transform"])
        count = 1 if array.ndim == 2 else array.shape[0]
        height, width = array.shape[-2:]
        profile = {"driver": "GTiff", "height": height, "width": width, "count": count, "dtype": "float32", "crs": metadata["crs"], "transform": transform, "nodata": np.nan, "compress": "deflate"}
        with rasterio.open(path, "w", **profile) as dataset:
            if indicator == RGB_INDICATOR:
                for index, name in enumerate(("Red (B04)", "Green (B03)", "Blue (B02)"), start=1):
                    dataset.set_band_description(index, name)
                dataset.write(array.astype("float32"))
            else:
                dataset.set_band_description(1, indicator)
                dataset.write(array.astype("float32"), 1)
            dataset.update_tags(INDICATOR=indicator, SOURCE=metadata.get("source", ""), OBSERVATION_DATE=metadata.get("date", ""), TERRAVIDA_NOTE="Composición RGB true color de Sentinel-2; no es un diagnóstico agronómico.")

    @staticmethod
    def _render_map(array: np.ndarray, metadata: dict, geometry: dict | None, indicator: str, analysis_id: str, parcela_id: str) -> tuple[bytes, int, int]:
        source = array.astype("float32")
        valid = np.isfinite(source)
        values = np.nan_to_num(source, nan=0.0, posinf=1.0, neginf=-1.0)
        normalized = np.clip((values + 1.0) / 2.0, 0, 1)
        red = (255 * (1 - normalized)).astype("uint8")
        green = (255 * normalized).astype("uint8")
        blue = np.full_like(red, 80, dtype="uint8")
        red[~valid], green[~valid], blue[~valid] = 128, 128, 128
        legend_width = array.shape[1]
        legend = np.linspace(0, 1, legend_width, dtype="float32")
        legend_red = (255 * (1 - legend)).astype("uint8")
        legend_green = (255 * legend).astype("uint8")
        legend_blue = np.full(legend_width, 80, dtype="uint8")
        legend_row = bytes(np.column_stack((legend_red, legend_green, legend_blue)).ravel())
        rgb = np.column_stack((red, green, blue)).astype("uint8")
        if geometry and metadata.get("crs") and metadata.get("bounds"):
            try:
                project = Transformer.from_crs("EPSG:4326", metadata["crs"], always_xy=True).transform
                parcel = shape(geometry)
                left, bottom, right, top = metadata["bounds"]
                polygons = list(parcel.geoms) if parcel.geom_type == "MultiPolygon" else [parcel]
                if right == left or top == bottom:
                    raise ValueError("La extensión del ráster no permite dibujar la parcela.")
                for polygon in polygons:
                    coords = [project(x, y) for x, y in polygon.exterior.coords]
                    points = [((x - left) / (right - left) * (array.shape[1] - 1), (top - y) / (top - bottom) * (array.shape[0] - 1)) for x, y in coords]
                    for (x1, y1), (x2, y2) in zip(points, points[1:]):
                        steps = max(abs(int(x2 - x1)), abs(int(y2 - y1)), 1)
                        for step in range(steps + 1):
                            x = min(array.shape[1] - 1, max(0, int(x1 + (x2 - x1) * step / steps)))
                            y = min(array.shape[0] - 1, max(0, int(y1 + (y2 - y1) * step / steps)))
                            rgb[y, x] = (255, 255, 255)
            except (ValueError, TypeError, AttributeError):
                pass
        raw = b"".join(b"\x00" + bytes(rgb[row].ravel()) for row in range(array.shape[0]))
        raw += b"".join(b"\x00" + legend_row for _ in range(24))
        return raw, array.shape[1], array.shape[0] + 24

    @classmethod
    def _write_png(cls, path: Path, array: np.ndarray, metadata: dict, geometry: dict | None, indicator: str, analysis_id: str, parcela_id: str) -> None:
        if indicator == RGB_INDICATOR:
            cls._write_rgb_png(path, array, metadata, analysis_id, parcela_id)
            return
        raw, width, height = cls._render_map(array, metadata, geometry, indicator, analysis_id, parcela_id)
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
        pixel_size = metadata.get("transform", [None])[0] if metadata.get("transform") else None
        text = {"Title": f"TerraVida {indicator} - {parcela_id}", "Analysis": analysis_id, "Parcel": parcela_id, "Indicator": indicator, "Source": metadata.get("source", ""), "CRS": metadata.get("crs", ""), "Resolution": f"{pixel_size} map units per pixel" if pixel_size else "Not available", "ObservationDate": metadata.get("date", ""), "Orientation": "north-up", "NoData": "gray", "MapType": "thematic satellite indicator; not an agronomic diagnosis", "Note": "Mapa temático de indicador satelital; no es diagnóstico agronómico."}
        text_chunks = b"".join(chunk(b"tEXt", key.encode("latin-1") + b"\x00" + value.encode("latin-1", "replace")) for key, value in text.items())
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + text_chunks + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
        path.write_bytes(png)

    @staticmethod
    def _write_rgb_png(path: Path, array: np.ndarray, metadata: dict, analysis_id: str, parcela_id: str) -> None:
        valid = np.all(np.isfinite(array), axis=0)
        reflectance = np.nan_to_num(array.astype("float32"), nan=0.0, posinf=0.0, neginf=0.0)
        # Sentinel-2 reflectance is stored as 0..1 here. A fixed display
        # stretch keeps the image natural-looking without inventing colors.
        display = np.clip(reflectance / 0.30, 0, 1) ** (1 / 2.2)
        rgb = (display * 255).astype("uint8")
        alpha = np.where(valid, 255, 0).astype("uint8")
        rgba = np.concatenate([rgb, alpha[None, :, :]], axis=0)
        raw = b"".join(b"\x00" + bytes(rgba[:, row, :].T.ravel()) for row in range(rgba.shape[1]))

        def chunk(kind: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

        height, width = array.shape[1:]
        text = {
            "Title": f"TerraVida RGB true color - {parcela_id}",
            "Analysis": analysis_id,
            "Parcel": parcela_id,
            "Bands": "Red=B04, Green=B03, Blue=B02",
            "ObservationDate": metadata.get("date", ""),
            "NoData": "transparent outside valid parcel pixels",
            "Note": "Imagen satelital RGB de la parcela; no es un diagnóstico agronómico.",
        }
        text_chunks = b"".join(chunk(b"tEXt", key.encode("latin-1") + b"\x00" + value.encode("latin-1", "replace")) for key, value in text.items())
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) + text_chunks + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
        path.write_bytes(png)
