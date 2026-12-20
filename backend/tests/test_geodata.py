import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from services.geodata_service import GeoDataError, GeoDataService


def test_geojson_inventory_is_real_and_wgs84(tmp_path):
    settings = type("Settings", (), {"geodata_dir": str(tmp_path), "geodata_max_upload_bytes": 1000000,
                                     "geodata_max_extracted_bytes": 2000000, "geodata_max_files": 10})()
    geometry = {"type": "Polygon", "coordinates": [[[-75.65, 4.98], [-75.64, 4.98], [-75.64, 4.99], [-75.65, 4.99], [-75.65, 4.98]]]}
    result = GeoDataService(settings).ingest("parcel.geojson", json.dumps(geometry).encode())
    assert result["inventory"][0]["status"] == "ready"
    assert result["inventory"][0]["crs"] == "EPSG:4326"


def test_zip_slip_is_rejected_and_no_extraction_is_left(tmp_path):
    settings = type("Settings", (), {"geodata_dir": str(tmp_path), "geodata_max_upload_bytes": 1000000,
                                     "geodata_max_extracted_bytes": 2000000, "geodata_max_files": 10})()
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("../outside.txt", "unsafe")
    with pytest.raises(GeoDataError, match="ruta insegura"):
        GeoDataService(settings).ingest("unsafe.zip", payload.getvalue())
    assert not (tmp_path / "outside.txt").exists()


def test_geodata_endpoint_returns_inventory(monkeypatch, tmp_path):
    import main
    settings = type("Settings", (), {"geodata_dir": str(tmp_path), "geodata_max_upload_bytes": 1000000,
                                     "geodata_max_extracted_bytes": 2000000, "geodata_max_files": 10})()
    monkeypatch.setattr(main, "settings", settings)
    client = TestClient(main.app)
    response = client.post("/geodatos", headers={"X-Filename": "note.geojson", "Content-Type": "application/geo+json"},
                           content=b'{"type":"Point","coordinates":[-75.65,4.98]}')
    assert response.status_code == 200
    assert response.json()["inventory"][0]["status"] == "ready"
