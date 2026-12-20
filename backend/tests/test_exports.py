from datetime import datetime, timedelta, timezone
from pathlib import Path
import struct
import zlib

import numpy as np
import rasterio
from fastapi.testclient import TestClient
from rasterio.transform import from_origin

from config import get_settings
from services.export_service import ArtifactStore, ExportService
from services.storage_service import StorageService


def result():
    return {"parcela_id": "export-test", "area_hectareas": 1.0, "fecha_ultima_observacion": "2026-12-18",
            "porcentaje_pixeles_validos": 95.0, "calidad_datos": "suficiente", "ndvi_medio": 0.5,
            "gndvi_medio": 0.4, "ndre_medio": 0.3, "evi_medio": 0.6, "vci_medio": None,
            "anomalia_ndvi_porcentaje": None, "precipitacion_30_dias": 10.0, "precipitacion_60_dias": 20.0,
            "precipitacion_90_dias": 30.0, "respaldo_radar": False, "indicadores_radar": None,
            "fuentes": [], "limitaciones": ["Prueba sintética"], "parametros_analisis": {"artifact_key": "artifact-test"}}


def setup(tmp_path):
    storage = StorageService(tmp_path / "test.sqlite3")
    now = datetime.now(timezone.utc)
    payload = result()
    storage.put_analysis_result("a" * 32, "export-test", payload, now, now + timedelta(hours=1))
    settings = get_settings().model_copy(update={"export_dir": str(tmp_path / "exports")})
    artifacts = ArtifactStore(settings)
    metadata = {"crs": "EPSG:9377", "transform": list(from_origin(100, 200, 10, 10)), "width": 4, "height": 3, "bounds": [100, 170, 140, 200]}
    context = type("Context", (), {"params": {"artifact_key": "artifact-test"}})()
    valid = np.ones((3, 4), dtype=bool)
    observation = {"indices": {"ndvi": np.arange(12, dtype="float32").reshape(3, 4) / 12, "gndvi": np.ones((3, 4), dtype="float32") * .2, "ndre": np.ones((3, 4), dtype="float32") * .3, "evi": np.ones((3, 4), dtype="float32") * .4, "valid_10m": valid}, "bands": {"B04": np.full((3, 4), 4000, dtype="float32"), "B03": np.full((3, 4), 5000, dtype="float32"), "B02": np.full((3, 4), 3000, dtype="float32")}, "grid_metadata": metadata, "date": "2026-12-18", "scene_id": "synthetic"}
    artifacts.save_indices(context, observation)
    return storage, settings


def test_all_export_formats_are_real_files(tmp_path):
    storage, settings = setup(tmp_path)
    service = ExportService(settings, storage)
    stored = storage.get_analysis_result("a" * 32)[1]
    for format_name in ("csv", "pdf", "geotiff", "png"):
        record = service.create("a" * 32, stored, format_name, "NDVI")
        assert record["status"] == "completed"
        path = service.file_path(record)
        assert path.is_file() and path.stat().st_size > 0
        if format_name == "geotiff":
            with rasterio.open(path) as dataset:
                assert dataset.crs.to_string() == "EPSG:9377"
                assert dataset.width == 4 and dataset.height == 3
                assert dataset.count == 1
                assert dataset.dtypes[0] == "float32"


def test_png_is_a_cartographic_binary_with_legend_metadata(tmp_path):
    storage, settings = setup(tmp_path)
    service = ExportService(settings, storage)
    stored = storage.get_analysis_result("a" * 32)[1]
    record = service.create("a" * 32, stored, "png", "NDVI")
    data = service.file_path(record).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (4, 27)
    offset = 8
    idat = b""
    while offset < len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + length]
        if kind == b"IDAT":
            idat += payload
        offset += 12 + length
    assert len(zlib.decompress(idat)) == height * (1 + width * 3)
    assert b"TerraVida NDVI" in data
    assert b"ObservationDate\x002026-12-18" in data
    assert b"Note\x00Mapa tem\xe1tico de indicador satelital" in data


def test_pdf_embeds_ndvi_map_when_artifact_exists(tmp_path):
    storage, settings = setup(tmp_path)
    service = ExportService(settings, storage)
    stored = storage.get_analysis_result("a" * 32)[1]
    record = service.create("a" * 32, stored, "pdf", None)
    data = service.file_path(record).read_bytes()
    assert data.startswith(b"%PDF-1.4")
    assert b"/Subtype /Image" in data
    assert b"/Filter /FlateDecode" in data


def test_export_api_uses_analysis_id_and_downloads_csv(monkeypatch, tmp_path):
    import main

    storage, settings = setup(tmp_path)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "settings", settings)
    response = TestClient(main.app).post("/exportaciones", json={"analysis_id": "a" * 32, "format": "csv"})
    assert response.status_code == 200
    record = response.json()
    assert record["analysis_id"] == "a" * 32
    download = TestClient(main.app).get(f"/exportaciones/{record['export_id']}/descargar")
    assert download.status_code == 200
    assert "text/csv" in download.headers["content-type"]
    assert "analysis_id" in download.text


def test_export_api_generates_and_downloads_png(monkeypatch, tmp_path):
    import main

    storage, settings = setup(tmp_path)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "settings", settings)
    client = TestClient(main.app)
    response = client.post("/exportaciones", json={"analysis_id": "a" * 32, "format": "png", "indicator": "NDVI"})
    assert response.status_code == 200
    record = response.json()
    assert record["status"] == "completed"
    download = client.get(f"/exportaciones/{record['export_id']}/descargar")
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("image/png")
    assert ".png" in download.headers["content-disposition"]
    assert download.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_rgb_exports_are_clipped_and_real_color(tmp_path):
    storage, settings = setup(tmp_path)
    service = ExportService(settings, storage)
    stored = storage.get_analysis_result("a" * 32)[1]
    geotiff = service.create("a" * 32, stored, "geotiff", "RGB")
    assert geotiff["status"] == "completed"
    with rasterio.open(service.file_path(geotiff)) as dataset:
        assert dataset.count == 3
        assert dataset.descriptions == ("Red (B04)", "Green (B03)", "Blue (B02)")
    png = service.create("a" * 32, stored, "png", "RGB")
    data = service.file_path(png).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert data[25] == 6  # RGBA PNG: transparent outside the valid parcel mask.
    assert b"RGB true color" in data


def test_export_rejects_unknown_analysis_and_format(tmp_path, monkeypatch):
    import main

    storage, settings = setup(tmp_path)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "settings", settings)
    client = TestClient(main.app)
    assert client.post("/exportaciones", json={"analysis_id": "z" * 32, "format": "csv"}).status_code == 404
    assert client.post("/exportaciones", json={"analysis_id": "a" * 32, "format": "exe"}).status_code == 422
