"""Administrative location from DANE's official national geostatistical frame."""

import json
from typing import Any

import httpx
from shapely.geometry import shape


class AdministrativeService:
    """Resolve a parcel against DANE municipality polygons.

    The complete parcel geometry is sent to the official query service. A
    centroid is not used as the final decision because a parcel can cross a
    municipal boundary.
    """

    SOURCE_NAME = "DANE · Marco Geoestadístico Nacional"
    SOURCE_VERSION = "MGN 2024"
    SOURCE_DATE = "2024"
    SOURCE_URL = "https://geoportal.dane.gov.co/mparcgis/rest/services/MGN2024/Serv_CapasMGN_2024/FeatureServer/317"

    def __init__(self, url: str | None = None, timeout_seconds: float = 10.0):
        self.url = url or self.SOURCE_URL
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def _arcgis_polygon_geometry(parcel) -> dict[str, Any]:
        """Convert Polygon/MultiPolygon rings to ArcGIS REST geometry JSON."""
        polygons = [parcel] if parcel.geom_type == "Polygon" else list(parcel.geoms)
        rings: list[list[list[float]]] = []
        for polygon in polygons:
            rings.append([[float(x), float(y)] for x, y in polygon.exterior.coords])
            rings.extend([[[float(x), float(y)] for x, y in hole.coords] for hole in polygon.interiors])
        return {"rings": rings, "spatialReference": {"wkid": 4326}}

    @classmethod
    def _base_result(cls, status: str, detail: str | None = None) -> dict[str, Any]:
        result: dict[str, Any] = {
            "country": "Colombia",
            "department": None,
            "municipality": None,
            "administrative_status": status,
            "intersected_municipalities": [],
            "source_name": cls.SOURCE_NAME,
            "source_url": cls.SOURCE_URL,
            "source_version": cls.SOURCE_VERSION,
            "source_date": cls.SOURCE_DATE,
            "reference_system": "EPSG:4326",
            "spatial_method": "intersección de la geometría completa con polígonos municipales DANE",
        }
        if detail:
            result["detail"] = detail
        return result

    def resolve(self, geometry: dict[str, Any]) -> dict[str, Any]:
        try:
            parcel = shape(geometry)
        except Exception:
            return self._base_result("geometria_invalida", "No se pudo leer la geometría de la parcela.")
        if parcel.is_empty or not parcel.is_valid or parcel.geom_type not in {"Polygon", "MultiPolygon"}:
            return self._base_result("geometria_invalida", "La geometría de la parcela no es un polígono válido.")

        params = {
            "f": "geojson",
            # Avoid the generic 1=1 predicate: DANE's perimeter firewall
            # rejects it as an injection pattern even though ArcGIS accepts it.
            "where": "OBJECTID > 0",
            "geometry": json.dumps(self._arcgis_polygon_geometry(parcel), separators=(",", ":")),
            "geometryType": "esriGeometryPolygon",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "dpto_cnmbr,mpio_cnmbr,dpto_ccdgo,mpio_ccdgo,mpio_cdpmp,mpio_nano",
            "outSR": "4326",
            "returnGeometry": "true",
        }
        try:
            # POST keeps the complete parcel geometry out of the URL and is
            # accepted reliably by the DANE ArcGIS REST service.
            response = httpx.post(self.url + "/query", data=params, timeout=self.timeout_seconds)
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError, TypeError) as error:
            return self._base_result("fuente_no_disponible", f"No fue posible consultar la capa administrativa ({type(error).__name__}).")

        features = payload.get("features") if isinstance(payload, dict) else None
        if not isinstance(features, list):
            return self._base_result("sin_cobertura", "La fuente no devolvió polígonos municipales para la parcela.")

        matches: list[dict[str, Any]] = []
        for feature in features:
            try:
                administrative_geometry = shape(feature.get("geometry"))
                if administrative_geometry.is_empty or not administrative_geometry.intersects(parcel):
                    continue
                attributes = feature.get("properties") or feature.get("attributes") or {}
                matches.append({
                    "municipality": attributes.get("mpio_cnmbr"),
                    "department": attributes.get("dpto_cnmbr"),
                    "municipality_code": attributes.get("mpio_cdpmp") or attributes.get("mpio_ccdgo"),
                    "department_code": attributes.get("dpto_ccdgo"),
                    "geometry": administrative_geometry,
                })
            except (TypeError, ValueError):
                continue

        if not matches:
            return self._base_result("sin_cobertura", "No se encontró un municipio que intersecte la geometría.")

        names = sorted({item["municipality"] for item in matches if item["municipality"]})
        if len(matches) == 1 and matches[0]["geometry"].covers(parcel):
            result = self._base_result("identificada")
            result.update({key: value for key, value in matches[0].items() if key != "geometry"})
            result["intersected_municipalities"] = names
            return result

        result = self._base_result("ambigua", "La parcela cruza o toca más de un límite municipal.")
        result["intersected_municipalities"] = names
        result["intersected_departments"] = sorted({item["department"] for item in matches if item["department"]})
        return result
