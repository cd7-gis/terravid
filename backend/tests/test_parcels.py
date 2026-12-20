import json
from datetime import date, timedelta

from fastapi.testclient import TestClient

from services.storage_service import StorageService


def geometry(offset=0.0):
    return {"type": "Polygon", "coordinates": [[[-75.651 + offset, 4.979], [-75.650 + offset, 4.979],
            [-75.650 + offset, 4.980], [-75.651 + offset, 4.980], [-75.651 + offset, 4.979]]]}


def test_parcel_versions_are_persistent_and_immutable(tmp_path):
    from services.parcel_service import ParcelService

    storage = StorageService(tmp_path / "parcels.sqlite3")
    service = ParcelService(storage)
    first = service.save_version("parcel-1", geometry(), "Finca")
    second = service.save_version("parcel-1", geometry(0.001), "Finca")
    recreated = StorageService(tmp_path / "parcels.sqlite3")
    versions = recreated.list_parcel_versions("parcel-1")
    assert [item["version_number"] for item in versions] == [1, 2]
    assert versions[0]["geometry_hash"] == first["geometry_hash"]
    assert versions[1]["geometry_hash"] == second["geometry_hash"]
    assert json.loads(versions[0]["geometry_json"]) == geometry()
    assert recreated.get_parcel("parcel-1")["current_version_number"] == 2


def test_parcel_endpoints_download_persisted_geojson(tmp_path, monkeypatch):
    import main

    storage = StorageService(tmp_path / "api.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    client = TestClient(main.app)
    created = client.post("/parcelas", json={"parcel_id": "api-parcel", "name": "API", "geometry": geometry()})
    assert created.status_code == 200
    version_id = created.json()["current_version"]["version_id"]
    download = client.get("/parcelas/api-parcel/geojson")
    assert download.status_code == 200
    payload = download.json()
    assert payload["geometry"] == geometry()
    assert payload["properties"]["version_id"] == version_id


def test_identical_geometry_does_not_create_duplicate_version(tmp_path):
    from services.parcel_service import ParcelService

    service = ParcelService(StorageService(tmp_path / "same.sqlite3"))
    first = service.save_version("same", geometry())
    second = service.save_version("same", geometry())
    assert first["version_id"] == second["version_id"]
    assert len(service.storage.list_parcel_versions("same")) == 1


def test_analysis_keeps_the_selected_geometry_version(tmp_path, monkeypatch):
    import main

    class Provider:
        last_optical_candidates = 1
        def optical_observations(self, geometry, start, end, resolution_m=None):
            bands = {key: __import__("numpy").full((4, 4), 5000, dtype="float32") for key in ("B02", "B03", "B04", "B05", "B08", "B8A")}
            bands["B08"][:] = 7000
            return [{"date": "2026-12-18", "scene_id": "test-scene", "bands": bands,
                     "scl": __import__("numpy").full((4, 4), 4, dtype="uint8")}]
        def radar_observations(self, geometry, start, end): return []
        def precipitation(self, latitude, longitude, start, end): return {"properties": {"parameter": {"PRECTOTCORR": {}}}}

    storage = StorageService(tmp_path / "analysis.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "planetary", Provider())
    client = TestClient(main.app)
    created = client.post("/parcelas", json={"parcel_id": "history", "geometry": geometry()}).json()
    version_id = created["current_version"]["version_id"]
    response = client.post("/analizar", json={"parcela_id": "history", "parcel_version_id": version_id, "geometria": geometry(0.001)})
    assert response.status_code == 200
    analysis_id = response.json()["analysis_id"]
    status, stored = storage.get_analysis_result(analysis_id)
    assert status == "ok"
    assert stored["parcel_version_id"] == version_id
    assert stored["geometry_hash"] == created["current_version"]["geometry_hash"]
