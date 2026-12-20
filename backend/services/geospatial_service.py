import hashlib
import json
from dataclasses import dataclass

from pyproj import Transformer
from shapely import normalize
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry
from shapely.geometry.polygon import orient


MIN_AREA_HA = 0.1
MAX_AREA_HA = 500.0
EPSG_INPUT = "EPSG:4326"
EPSG_AREA = "EPSG:9377"

# Reference geometry for MVP validation. It is deliberately a polygonal
# territorial reference, not a coordinate-only bounding-box test. Replace with
# an official, versioned boundary before production deployment.
COLOMBIA_REFERENCE = shape({
    "type": "Polygon",
    "coordinates": [[[-79.2, 1.0], [-79.0, 7.5], [-77.5, 12.5], [-66.8, 12.5],
                      [-66.0, 10.0], [-67.0, 2.0], [-69.0, -4.3], [-74.5, -4.3],
                      [-78.0, -1.0], [-79.2, 1.0]]],
})


@dataclass(frozen=True)
class ParcelGeometry:
    geometry: BaseGeometry
    area_hectares: float
    geometry_hash: str


def _normalized_geometry(geometry: BaseGeometry) -> BaseGeometry:
    return orient(normalize(geometry), sign=1.0)


def geometry_hash(geometry: BaseGeometry) -> str:
    normalized = _normalized_geometry(geometry)
    return hashlib.sha256(normalized.wkb).hexdigest()


def validate_parcel(geojson: dict) -> ParcelGeometry:
    if geojson.get("type") not in {"Polygon", "MultiPolygon"}:
        raise ValueError("La geometría debe ser Polygon o MultiPolygon en EPSG:4326.")
    coordinates = geojson.get("coordinates")
    rings = coordinates if geojson.get("type") == "Polygon" else [ring for polygon in coordinates for ring in polygon]
    if not coordinates or any(not ring or ring[0] != ring[-1] for ring in rings):
        raise ValueError("La geometría está vacía o no es válida: los anillos deben estar cerrados.")
    try:
        geometry = shape(geojson)
    except Exception as exc:
        raise ValueError("GeoJSON de geometría no válido.") from exc
    if geometry.is_empty or not geometry.is_valid:
        raise ValueError("La geometría está vacía o no es válida.")
    if not COLOMBIA_REFERENCE.covers(geometry):
        raise ValueError("La parcela debe estar dentro de Colombia según la geometría territorial de referencia.")
    transformer = Transformer.from_crs(EPSG_INPUT, EPSG_AREA, always_xy=True)
    from shapely.ops import transform
    projected = transform(transformer.transform, geometry)
    area_hectares = projected.area / 10_000
    if area_hectares < MIN_AREA_HA or area_hectares > MAX_AREA_HA:
        raise ValueError(f"El área calculada es {area_hectares:.4f} ha; el rango permitido es {MIN_AREA_HA:g} a {MAX_AREA_HA:g} ha.")
    return ParcelGeometry(geometry, area_hectares, geometry_hash(geometry))


def canonical_parameters(params: dict) -> str:
    return json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
