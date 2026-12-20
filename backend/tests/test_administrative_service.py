from unittest.mock import Mock, patch

import httpx

from services.administrative_service import AdministrativeService


GEOMETRY = {"type": "Polygon", "coordinates": [[[-75.66, 4.98], [-75.65, 4.98], [-75.65, 4.99], [-75.66, 4.99], [-75.66, 4.98]]]}


def response(features):
    result = Mock()
    result.raise_for_status.return_value = None
    result.json.return_value = {"type": "FeatureCollection", "features": features}
    return result


def feature(name="Chinchiná", department="Caldas", coordinates=None):
    coordinates = coordinates or [[[-76, 4], [-75, 4], [-75, 6], [-76, 6], [-76, 4]]]
    return {"type": "Feature", "properties": {"mpio_cnmbr": name, "dpto_cnmbr": department, "mpio_cdpmp": "17174", "dpto_ccdgo": "17"}, "geometry": {"type": "Polygon", "coordinates": coordinates}}


def test_resolves_municipality_from_full_parcel_geometry():
    with patch("services.administrative_service.httpx.post", return_value=response([feature()])):
        result = AdministrativeService().resolve(GEOMETRY)
    assert result["administrative_status"] == "identificada"
    assert result["municipality"] == "Chinchiná"
    assert result["department"] == "Caldas"
    assert result["source_version"] == "MGN 2024"


def test_reports_ambiguity_when_parcel_intersects_two_municipalities():
    left = feature("Municipio A", coordinates=[[[-76, 4], [-75.655, 4], [-75.655, 6], [-76, 6], [-76, 4]]])
    right = feature("Municipio B", coordinates=[[[-75.655, 4], [-75, 4], [-75, 6], [-75.655, 6], [-75.655, 4]]])
    with patch("services.administrative_service.httpx.post", return_value=response([left, right])):
        result = AdministrativeService().resolve(GEOMETRY)
    assert result["administrative_status"] == "ambigua"
    assert result["municipality"] is None
    assert result["intersected_municipalities"] == ["Municipio A", "Municipio B"]


def test_keeps_analysis_available_when_dane_is_unreachable():
    with patch("services.administrative_service.httpx.post", side_effect=httpx.ConnectError("offline")):
        result = AdministrativeService().resolve(GEOMETRY)
    assert result["administrative_status"] == "fuente_no_disponible"
    assert result["country"] == "Colombia"


def test_does_not_use_parcel_identifier():
    other_geometry = {"type": "Polygon", "coordinates": [[[-75.60, 4.98], [-75.59, 4.98], [-75.59, 4.99], [-75.60, 4.99], [-75.60, 4.98]]]}
    with patch("services.administrative_service.httpx.post", return_value=response([feature()])) as request:
        first = AdministrativeService().resolve(GEOMETRY)
        second = AdministrativeService().resolve(other_geometry)
    assert first["municipality"] == second["municipality"]
    assert json_geometry(request.call_args_list[0]) != json_geometry(request.call_args_list[1])


def json_geometry(call):
    import json
    return json.loads(call.kwargs["data"]["geometry"])
