import json
import secrets
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

import rasterio
from shapely.geometry import shape


class GeoDataError(ValueError):
    pass


class GeoDataService:
    def __init__(self, settings):
        root = Path(settings.geodata_dir)
        self.root = root if root.is_absolute() else Path(__file__).resolve().parent.parent / root
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_upload = settings.geodata_max_upload_bytes
        self.max_extracted = settings.geodata_max_extracted_bytes
        self.max_files = settings.geodata_max_files

    @staticmethod
    def _safe_name(filename: str) -> str:
        name = Path(filename or "").name
        if not name or name in {".", ".."} or name != filename.replace("\\", "/").split("/")[-1]:
            raise GeoDataError("El nombre del archivo no es válido.")
        return name

    def _inspect_raster(self, path: Path) -> dict[str, Any]:
        try:
            with rasterio.open(path) as dataset:
                return {"type": "raster", "format": path.suffix.lower(), "crs": dataset.crs.to_string() if dataset.crs else None,
                        "bounds": list(dataset.bounds), "width": dataset.width, "height": dataset.height,
                        "bands": dataset.count, "resolution": list(dataset.res), "nodata": dataset.nodata,
                        "status": "ready" if dataset.crs else "not_georeferenced"}
        except (rasterio.errors.RasterioIOError, ValueError) as error:
            return {"type": "raster", "format": path.suffix.lower(), "status": "invalid", "error": type(error).__name__}

    def _inspect_geojson(self, path: Path) -> dict[str, Any]:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            geometry = payload.get("geometry") if payload.get("type") == "Feature" else payload
            bounds = list(shape(geometry).bounds) if geometry and geometry.get("type") else None
            return {"type": "vector", "format": ".geojson", "crs": "EPSG:4326", "bounds": bounds, "status": "ready" if bounds else "invalid"}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, AttributeError):
            return {"type": "vector", "format": ".geojson", "status": "invalid"}

    def _inventory(self, root: Path) -> list[dict[str, Any]]:
        files = [path for path in root.rglob("*") if path.is_file()]
        if len(files) > self.max_files:
            raise GeoDataError("El paquete contiene demasiados archivos.")
        inventory = []
        for path in files:
            relative = path.relative_to(root).as_posix()
            item: dict[str, Any] = {"name": relative, "size_bytes": path.stat().st_size, "format": path.suffix.lower() or "unknown"}
            if path.suffix.lower() in {".tif", ".tiff"}:
                item.update(self._inspect_raster(path))
            elif path.suffix.lower() in {".geojson", ".json"}:
                item.update(self._inspect_geojson(path))
            elif path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                item.update({"type": "visual_image", "status": "preview_only", "georeferenced": False})
            elif path.suffix.lower() in {".shp", ".shx", ".dbf", ".prj"}:
                item.update({"type": "vector_component", "status": "inspect_only"})
            elif path.suffix.lower() in {".gpkg", ".kml"}:
                item.update({"type": "vector", "status": "unsupported_without_optional_library"})
            else:
                item.update({"type": "file", "status": "unrecognized"})
            inventory.append(item)
        shapefile_parts = {item["name"].rsplit(".", 1)[0].lower() for item in inventory if item["format"] == ".shp"}
        for stem in shapefile_parts:
            parts = {Path(item["name"]).stem.lower() for item in inventory if Path(item["name"]).stem.lower() == stem}
            required = {"shp", "shx", "dbf"}
            available = {Path(item["name"]).suffix.lower().lstrip(".") for item in inventory if Path(item["name"]).stem.lower() == stem}
            if not required.issubset(available):
                for item in inventory:
                    if Path(item["name"]).stem.lower() == stem:
                        item["status"] = "incomplete_shapefile"
        return inventory

    def ingest(self, filename: str, content: bytes) -> dict[str, Any]:
        name = self._safe_name(filename)
        if len(content) > self.max_upload:
            raise GeoDataError("El archivo supera el límite de subida configurado.")
        upload_id = secrets.token_urlsafe(18)
        root = self.root / upload_id
        root.mkdir(parents=True, exist_ok=False)
        try:
            path = root / name
            path.write_bytes(content)
            if path.suffix.lower() == ".zip":
                total = 0
                members = []
                with zipfile.ZipFile(path) as archive:
                    infos = archive.infolist()
                    if len(infos) > self.max_files:
                        raise GeoDataError("El ZIP contiene demasiados archivos.")
                    for info in infos:
                        member = PurePosixPath(info.filename)
                        is_symlink = (info.external_attr >> 16) & 0o170000 == 0o120000
                        if member.is_absolute() or ":" in member.parts[0] or ".." in member.parts or is_symlink:
                            raise GeoDataError("El ZIP contiene una ruta insegura.")
                        total += info.file_size
                        if total > self.max_extracted:
                            raise GeoDataError("El contenido descomprimido supera el límite configurado.")
                        if info.compress_size and info.file_size / info.compress_size > 1000:
                            raise GeoDataError("El ZIP contiene una compresión potencialmente peligrosa.")
                        members.append(info)
                    archive.extractall(root / "contents", members=members)
                inventory = self._inventory(root / "contents")
            else:
                inventory = self._inventory(root)
            return {"upload_id": upload_id, "name": name, "size_bytes": len(content), "inventory": inventory,
                    "transformations": {"status": "not_available", "detail": "No se ejecutan conversiones automáticas; los originales permanecen intactos."}}
        except Exception:
            import shutil
            shutil.rmtree(root, ignore_errors=True)
            raise
