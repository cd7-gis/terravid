import json
import secrets
from datetime import datetime, timezone
from typing import Any

from pyproj import Transformer
from shapely.ops import transform

from services.geospatial_service import EPSG_AREA, EPSG_INPUT, ParcelGeometry, validate_parcel
from services.storage_service import StorageService


class ParcelService:
    def __init__(self, storage: StorageService):
        self.storage = storage

    @staticmethod
    def _metrics(parcel: ParcelGeometry) -> tuple[float, float]:
        projected = transform(Transformer.from_crs(EPSG_INPUT, EPSG_AREA, always_xy=True).transform, parcel.geometry)
        return parcel.area_hectares, float(projected.length)

    @staticmethod
    def _record_geometry(record: dict) -> dict:
        record = dict(record)
        record["geometry"] = json.loads(record.pop("geometry_json"))
        record["is_valid"] = bool(record["is_valid"])
        return record

    def validate(self, geometry: dict[str, Any]) -> ParcelGeometry:
        return validate_parcel(geometry)

    def save_version(self, parcel_id: str, geometry: dict[str, Any], name: str | None = None,
                     expected_hash: str | None = None) -> dict:
        parcel = self.validate(geometry)
        area, perimeter = self._metrics(parcel)
        existing = self.storage.get_parcel(parcel_id)
        parcel_name = (name or (existing or {}).get("name") or parcel_id).strip()
        return self.storage.create_parcel_version(parcel_id, parcel_name, json.dumps(geometry, ensure_ascii=False, separators=(",", ":")),
                                                  EPSG_INPUT, parcel.geometry_hash, area, perimeter,
                                                  datetime.now(timezone.utc), expected_hash)

    def ensure_current(self, parcel_id: str, geometry: dict[str, Any], name: str | None = None) -> dict:
        current = self.storage.get_parcel(parcel_id)
        if current:
            version = self.storage.get_parcel_version(parcel_id, current["current_version_number"])
            if version and version["geometry_hash"] == self.validate(geometry).geometry_hash:
                return version
        return self.save_version(parcel_id, geometry, name)

    def create_id(self) -> str:
        return secrets.token_urlsafe(18)

    def as_geojson(self, version: dict) -> dict:
        return {"type": "Feature", "geometry": json.loads(version["geometry_json"]),
                "properties": {"parcel_id": version["parcel_id"], "version_id": version["version_id"],
                               "version": version["version_number"], "name": self.storage.get_parcel(version["parcel_id"])["name"],
                               "crs": version["crs"], "area_hectares": version["area_hectares"],
                               "perimeter_m": version["perimeter_m"], "geometry_hash": version["geometry_hash"]}}

    def response(self, parcel: dict, version: dict) -> dict:
        return {**parcel, "current_version": version}
