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
from rasterio.transform import Affine

from config import Settings
from services.storage_service import StorageService

logger = logging.getLogger(__name__)
EXPORT_FORMATS = {"png", "geotiff", "pdf", "csv"}
INDICATORS = {"NDVI": "ndvi", "GNDVI": "gndvi", "NDRE": "ndre", "EVI": "evi"}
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
        (target / "metadata.json").write_text(json.dumps({
            "scene_id": observation.get("scene_id"), "date": observation.get("date"),
            "crs": metadata.get("crs"), "transform": metadata.get("transform"),
            "width": metadata.get("width"), "height": metadata.get("height"),
            "bounds": metadata.get("bounds"), "dtype": "float32", "nodata": None,
            "source": "Sentinel-2 L2A / Earth Search", "artifact_key": key,
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    def indicator(self, artifact_key: str | None, indicator: str) -> tuple[np.ndarray, dict] | None:
        if not artifact_key or indicator not in INDICATORS:
            return None
        directory = self.artifacts / artifact_key
        metadata_path = directory / "metadata.json"
        data_path = directory / f"{INDICATORS[indicator]}.npy"
        if not metadata_path.exists() or not data_path.exists():
            return None
        try:
            return np.load(data_path, allow_pickle=False), json.loads(metadata_path.read_text(encoding="utf-8"))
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
        if format_name in {"png", "geotiff"} and normalized_indicator not in INDICATORS:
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
                self._write_pdf(path, analysis_id, result_record["parcela_id"], result_record["result"])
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
                    self._write_png(path, array)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.storage.update_export_record(export_id, status="completed", filename=path.name, mime_type=mime,
                                              file_size=path.stat().st_size, checksum=digest)
        except Exception as error:
            path.unlink(missing_ok=True)
            logger.error("Exportación %s falló: %s: %s", export_id, type(error).__name__, error)
            self.storage.update_export_record(export_id, status="failed", error_message="No fue posible generar el archivo.")
        return self.storage.get_export_record(export_id)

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

    def _write_pdf(self, path: Path, analysis_id: str, parcela_id: str, result: dict) -> None:
        lines = ["TerraVida - Informe técnico", f"Análisis: {analysis_id}", f"Parcela: {parcela_id}", f"Observación: {result.get('fecha_ultima_observacion') or 'No disponible'}", "", "Indicadores:"]
        for key in ("ndvi_medio", "gndvi_medio", "ndre_medio", "evi_medio", "vci_medio"):
            lines.append(f"{key}: {result.get(key) if result.get(key) is not None else 'No disponible'}")
        lines.extend(["", f"Calidad de datos: {result.get('calidad_datos')}", f"Cobertura válida: {result.get('porcentaje_pixeles_validos')}", "", "Limitaciones:"])
        lines.extend(result.get("limitaciones", [])[:8])
        stream = "BT /F1 10 Tf 50 780 Td " + " ".join(f"({self._pdf_escape(line[:110])}) Tj 0 -16 Td" for line in lines) + " ET"
        objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>", "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", f"<< /Length {len(stream.encode('latin-1', 'replace'))} >>\nstream\n{stream}\nendstream"]
        output = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for index, obj in enumerate(objects, 1):
            offsets.append(len(output)); output.extend(f"{index} 0 obj\n{obj}\nendobj\n".encode("latin-1", "replace"))
        xref = len(output); output.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
        for offset in offsets[1:]: output.extend(f"{offset:010d} 00000 n \n".encode())
        output.extend(f"trailer << /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
        path.write_bytes(output)

    @staticmethod
    def _write_geotiff(path: Path, array: np.ndarray, metadata: dict, indicator: str) -> None:
        transform = Affine(*metadata["transform"])
        profile = {"driver": "GTiff", "height": array.shape[0], "width": array.shape[1], "count": 1, "dtype": "float32", "crs": metadata["crs"], "transform": transform, "nodata": np.nan, "compress": "deflate"}
        with rasterio.open(path, "w", **profile) as dataset:
            dataset.set_band_description(1, indicator)
            dataset.update_tags(INDICATOR=indicator, SOURCE=metadata.get("source", ""), OBSERVATION_DATE=metadata.get("date", ""), TERRAVIDA_NOTE="Indicador satelital; no es un diagnóstico agronómico.")
            dataset.write(array.astype("float32"), 1)

    @staticmethod
    def _write_png(path: Path, array: np.ndarray) -> None:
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
        raw = b"".join(b"\x00" + bytes(np.column_stack((red[row], green[row], blue[row])).ravel()) for row in range(array.shape[0]))
        raw += b"".join(b"\x00" + legend_row for _ in range(24))
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", array.shape[1], array.shape[0] + 24, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
        path.write_bytes(png)
