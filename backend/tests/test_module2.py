from datetime import date, timedelta

import numpy as np
import pytest
from fastapi.testclient import TestClient

from analysis.anomalies import vci_per_pixel
from analysis.indices import calculate_indices
from analysis.quality import classify_quality, valid_percentage
from analysis.radar import radar_change, to_db
from services.geospatial_service import validate_parcel
from services.storage_service import StorageService
from services.analysis_service import _period_precipitation
from services.analysis_service import adaptive_resolution, resolution_metadata
from services.planetary_service import asset_cache_key, execute_with_timeout, normalized_geometry_hash


def rectangle(lon, lat, width, height):
    return {"type": "Polygon", "coordinates": [[[lon, lat], [lon + width, lat],
            [lon + width, lat + height], [lon, lat + height], [lon, lat]]]}


def test_valid_chinchina_geometry_and_area():
    parcel = validate_parcel(rectangle(-75.651, 4.979, 0.001, 0.001))
    assert parcel.area_hectares >= 0.1
    assert parcel.area_hectares <= 500
    assert len(parcel.geometry_hash) == 64


@pytest.mark.parametrize("geometry, message", [
    (rectangle(-75.651, 4.979, 0.0001, 0.0001), "rango permitido"),
    (rectangle(-75.651, 4.979, 0.1, 0.1), "rango permitido"),
    (rectangle(-80, 4, 0.001, 0.001), "dentro de Colombia"),
    ({"type": "Polygon", "coordinates": [[[-75.65, 4.98], [-75.651, 4.98], [-75.651, 4.981]]]}, "vacía o no es válida"),
])
def test_geometry_errors_are_explanatory(geometry, message):
    with pytest.raises(ValueError, match=message):
        validate_parcel(geometry)


def test_indices_use_scl_mask_and_aligned_10m_grid_contract():
    bands = {key: np.full((4, 4), 5000, dtype="float32") for key in ("B02", "B03", "B04", "B05", "B08", "B8A")}
    bands["B08"][:] = 7000
    scl = np.full((4, 4), 4, dtype="uint8")
    scl[0, 0] = 9
    result = calculate_indices(bands, scl)
    assert np.isclose(result["ndvi"][2, 2], 2 / 12, atol=1e-5)
    assert np.isnan(result["ndvi"][0, 0])
    assert result["valid_10m"].shape == (4, 4)
    assert result["valid_20m"].shape == (4, 4)
    assert result["inside_10m"].shape == (4, 4)
    assert result["inside_20m"].shape == (4, 4)


def test_quality_and_insufficient_vci():
    mask = np.array([[True, False], [False, False]])
    assert valid_percentage(mask) == 25.0
    assert classify_quality(19.9) == "insuficiente"
    vci, reason = vci_per_pixel(np.ones((2, 2)), [np.ones((2, 2))] * 11)
    assert np.isnan(vci).all()
    assert reason is not None


def test_radar_does_not_double_convert_db():
    db = np.array([[-10.0, -8.0]])
    assert np.array_equal(to_db(db, "dB"), db)
    assert np.allclose(to_db(np.array([[0.1]]), "linear"), np.array([[-10.0]]))
    result = radar_change(db, [np.array([[-12.0]])], "dB")
    assert result["cambio_db"] == 3.0


def test_cache_ttl_and_invalidation(tmp_path):
    storage = StorageService(tmp_path / "cache.sqlite3")
    storage.put_cached_analysis("one", '{"value": 1}')
    assert storage.get_cached_analysis("one") == '{"value": 1}'
    storage.delete_cached_analysis("one")
    assert storage.get_cached_analysis("one") is None


def test_precipitation_uses_available_days_above_eighty_percent():
    end = date(2026, 12, 19)
    start = end - timedelta(days=29)
    values = {(start + timedelta(days=index)).strftime("%Y%m%d"): 1.0 for index in range(27)}
    total, metadata = _period_precipitation({"properties": {"parameter": {"PRECTOTCORR": values}}}, end, 30)
    assert total == 27.0
    assert metadata["dias_esperados"] == 30
    assert metadata["dias_disponibles"] == 27
    assert metadata["dias_faltantes"] == 3


def test_precipitation_returns_null_below_eighty_percent():
    end = date(2026, 12, 19)
    start = end - timedelta(days=29)
    values = {(start + timedelta(days=index)).strftime("%Y%m%d"): 1.0 for index in range(23)}
    total, _ = _period_precipitation({"properties": {"parameter": {"PRECTOTCORR": values}}}, end, 30)
    assert total is None


def test_adaptive_resolution_and_adequacy():
    assert adaptive_resolution(0.1) == 10
    assert resolution_metadata(0.1)["resolucion_efectiva_m"]["B04"] == 10
    assert resolution_metadata(0.1)["resolucion_efectiva_m"]["SCL"] == 20
    assert resolution_metadata(0.1)["resolucion_adecuada"] is False
    assert adaptive_resolution(100) == 20
    assert resolution_metadata(100)["resolucion_efectiva_m"] == {"B02": 10, "B03": 10, "B04": 10, "B08": 10, "B05": 20, "B8A": 20, "SCL": 20}
    assert resolution_metadata(100)["resolucion_adecuada"] is True


def test_asset_cache_key_changes_with_scientific_parameters():
    key_a = asset_cache_key("scene", "B04", "bbox", 10, "EPSG:9377", "average", "m2.1.0", "a")
    key_b = asset_cache_key("scene", "B04", "bbox", 40, "EPSG:9377", "nearest", "m2.1.0", "b")
    assert key_a != key_b


def test_parallel_timeout_does_not_wait_for_slow_task():
    import time
    started = time.monotonic()
    results, diagnostics = execute_with_timeout({"slow": lambda: (time.sleep(0.2), 1)[1]}, 1, 0.02)
    elapsed = time.monotonic() - started
    assert elapsed < 0.1
    assert results == {}
    assert diagnostics["expired"] == ["slow"]


class FakeProvider:
    last_optical_candidates = 40

    def optical_observations(self, geometry, start, end):
        observations = []
        for index in range(13):
            value = 4000 + index * 100
            bands = {key: np.full((4, 4), value, dtype="float32") for key in ("B02", "B03", "B04", "B05", "B08", "B8A")}
            bands["B08"][:] = value + 1000
            observations.append({"date": (date(2024, 1, 1) + timedelta(days=index * 30)).isoformat(),
                                 "bands": bands,
                                 "scl": np.full((4, 4), 4, dtype="uint8")})
        return observations

    def radar_observations(self, geometry, start, end):
        return []

    def precipitation(self, latitude, longitude, start, end):
        start = end - timedelta(days=89)
        return {"properties": {"parameter": {"PRECTOTCORR": {
            (start + timedelta(days=i)).strftime("%Y%m%d"): 0.0 for i in range(90)
        }}}}


def test_analyze_endpoint_returns_vci_and_precipitation(monkeypatch, tmp_path):
    import main
    from fastapi.testclient import TestClient
    monkeypatch.setattr(main, "planetary", FakeProvider())
    monkeypatch.setattr(main, "storage", StorageService(tmp_path / "analysis.sqlite3"))
    response = TestClient(main.app).post("/analizar", json={
        "parcela_id": "naranjal-test", "geometria": rectangle(-75.651, 4.979, 0.001, 0.001),
        "fecha_inicio": "2024-01-01", "fecha_fin": "2024-12-31"
    })
    assert response.status_code == 200
    body = response.json()
    assert len(body["analysis_id"]) >= 32
    assert main.storage.get_analysis_result(body["analysis_id"])[0] == "ok"
    assert -1 <= body["ndvi_medio"] <= 1
    assert body["vci_medio"] is not None
    assert body["precipitacion_30_dias"] == 0.0
    assert body["parametros_analisis"]["escenas_candidatas"] == 40
    assert body["parametros_analisis"]["observaciones_validas"] == 13
    assert body["parametros_analisis"]["version_algoritmo"] == "m2.2.0"


def test_cache_geometry_hash_distinguishes_same_bbox_different_shapes():
    first = {"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.650, 4.979],
        [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]}
    second = {"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.6505, 4.979],
        [-75.6505, 4.9795], [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]}
    from shapely.geometry import shape
    assert shape(first).bounds == shape(second).bounds
    assert normalized_geometry_hash(shape(first)) != normalized_geometry_hash(shape(second))
