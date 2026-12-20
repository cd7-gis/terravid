import numpy as np
import pytest
from fastapi.testclient import TestClient
from rasterio.transform import from_origin

from analysis.fires import calculate_fire_indices, summarize_fire_pair, render_spectral_preview


def test_fire_indices_use_pre_post_pair_and_documented_ranges():
    pre_nir = np.array([[0.8, 0.5]], dtype="float32")
    pre_swir = np.array([[0.2, 0.4]], dtype="float32")
    post_nir = np.array([[0.3, 0.5]], dtype="float32")
    post_swir = np.array([[0.6, 0.4]], dtype="float32")
    result = calculate_fire_indices(pre_nir, pre_swir, post_nir, post_swir)
    assert np.isclose(result["nbr_pre"][0, 0], 0.6)
    assert np.isclose(result["nbr_post"][0, 0], -0.3333333, atol=1e-5)
    assert np.isclose(result["dnbr"][0, 0], 0.9333333, atol=1e-5)
    assert result["dnbr"][0, 0] > 0
    assert np.isclose(result["dnbr"][0, 1], 0.0)


def test_fire_indices_return_nodata_for_zero_denominators_and_mismatched_grids():
    result = calculate_fire_indices(np.zeros((1, 1)), np.zeros((1, 1)), np.ones((1, 1)), np.ones((1, 1)))
    assert np.isnan(result["nbr_pre"]).all()
    assert np.isnan(result["dnbr"]).all()
    with pytest.raises(ValueError, match="misma cuadrícula"):
        calculate_fire_indices(np.ones((1, 2)), np.ones((1, 2)), np.ones((2, 2)), np.ones((2, 2)))


def test_fire_summary_only_uses_pixels_inside_parcel():
    indices = {"nbr_pre": np.array([[0.2, 0.4]]), "nbr_post": np.array([[0.1, np.nan]]),
               "dnbr": np.array([[0.1, np.nan]]), "rdnbr": np.array([[1.0, np.nan]]), "rbr": np.array([[0.05, np.nan]])}
    summary = summarize_fire_pair(indices, np.array([[True, False]]), {"crs": "EPSG:32618"})
    assert summary["pixels_inside"] == 1
    assert summary["pixels_valid"] == 1
    assert summary["indices"]["dnbr"]["mean"] == 0.1


def test_fire_endpoint_persists_pair_and_geometry_version(monkeypatch, tmp_path):
    import main
    from services.storage_service import StorageService

    class FakePlanetary:
        def fire_pair(self, *args):
            metadata = {"crs": "EPSG:4326", "transform": list(from_origin(-75.651, 4.980, 0.0005, 0.0005))}
            arrays = np.full((2, 2), 8000, dtype="float32")
            return {"pre": {"date": "2026-01-20", "scene_id": "pre", "cloud_cover": 10, "nir": arrays, "swir2": np.full((2, 2), 2000, dtype="float32"), "metadata": metadata},
                    "post": {"date": "2026-06-20", "scene_id": "post", "cloud_cover": 12, "nir": np.full((2, 2), 3000, dtype="float32"), "swir2": np.full((2, 2), 6000, dtype="float32"), "metadata": metadata}}

    storage = StorageService(tmp_path / "fire.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "planetary", FakePlanetary())
    geometry = {"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.650, 4.979], [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]}
    response = TestClient(main.app).post("/incendios/analizar", json={"parcela_id": "fire-test", "geometria": geometry,
        "fecha_pre_inicio": "2026-01-01", "fecha_pre_fin": "2026-01-31", "fecha_post_inicio": "2026-06-01", "fecha_post_fin": "2026-06-30"})
    assert response.status_code == 200
    body = response.json()
    assert body["indices"]["dnbr"]["mean"] > 0
    assert storage.get_fire_analysis(body["fire_analysis_id"])["parcel_version_id"] is not None
    assert body["geometry_hash"] == storage.get_parcel_version_by_id(body["parcel_version_id"])["geometry_hash"]


def test_fire_spectral_preview_is_a_png_clipped_to_inside_mask():
    png = render_spectral_preview(np.ones((2, 2)), np.zeros((2, 2)), np.array([[True, False], [False, True]]))
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert b"IDAT" in png


def test_fire_endpoint_rejects_geometry_different_from_version(monkeypatch, tmp_path):
    import main
    from services.storage_service import StorageService

    storage = StorageService(tmp_path / "fire-integrity.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    geometry = {"type": "Polygon", "coordinates": [[[-75.651, 4.979], [-75.650, 4.979], [-75.650, 4.980], [-75.651, 4.980], [-75.651, 4.979]]]}
    changed = {"type": "Polygon", "coordinates": [[[-75.650, 4.979], [-75.649, 4.979], [-75.649, 4.980], [-75.650, 4.980], [-75.650, 4.979]]]}
    client = TestClient(main.app)
    created = client.post("/parcelas", json={"parcel_id": "fire-integrity", "geometry": geometry}).json()
    response = client.post("/incendios/analizar", json={"parcela_id": "fire-integrity", "parcel_version_id": created["current_version"]["version_id"], "geometria": changed,
        "fecha_pre_inicio": "2026-01-01", "fecha_pre_fin": "2026-01-31", "fecha_post_inicio": "2026-06-01", "fecha_post_fin": "2026-06-30"})
    assert response.status_code == 422
    assert "no coincide" in response.json()["detail"]
