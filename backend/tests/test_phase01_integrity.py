from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

import main
from services.storage_service import StorageService


def sample_result(**overrides):
    value = {
        "parcela_id": "integrity-test",
        "area_hectareas": 1.0,
        "fecha_ultima_observacion": "2026-12-18",
        "porcentaje_pixeles_validos": 90.0,
        "calidad_datos": "suficiente",
        "ndvi_medio": 0.8,
        "gndvi_medio": 0.7,
        "ndre_medio": 0.6,
        "evi_medio": 0.65,
        "vci_medio": None,
        "anomalia_ndvi_porcentaje": None,
        "precipitacion_30_dias": 100.0,
        "precipitacion_60_dias": 200.0,
        "precipitacion_90_dias": 300.0,
        "respaldo_radar": False,
        "indicadores_radar": None,
        "fuentes": [],
        "limitaciones": [],
        "parametros_analisis": {"version_algoritmo": "m2.1.0"},
    }
    value.update(overrides)
    return value


def seed(storage, analysis_id="z" * 32, parcela_id="integrity-test", payload=None, expires_at=None):
    created = datetime.now(timezone.utc)
    storage.put_analysis_result(analysis_id, parcela_id, payload or sample_result(), created,
                                expires_at or created + timedelta(hours=1))
    return analysis_id


class FailingProvider:
    def is_available(self):
        return False

    def complete(self, *args, **kwargs):
        raise AssertionError("No debe llamarse a Gemini en esta prueba")


class FailingMistral:
    configured = False

    def complete(self, *args, **kwargs):
        raise AssertionError("No debe llamarse a Mistral en esta prueba")


def test_analysis_result_survives_storage_recreation(tmp_path, monkeypatch):
    import main as app_main

    path = Path(tmp_path) / "analysis.sqlite3"
    storage = StorageService(path)
    monkeypatch.setattr(app_main, "storage", storage)
    analysis_id = app_main.persist_analysis_result("p1", sample_result())
    assert len(analysis_id) >= 32
    recreated = StorageService(path)
    status, stored = recreated.get_analysis_result(analysis_id)
    assert status == "ok"
    assert stored["parcela_id"] == "p1"
    assert stored["result"]["ndvi_medio"] == 0.8


def test_explanation_uses_stored_result_and_audits_analysis_id(monkeypatch, tmp_path):
    import main as app_main

    storage = StorageService(Path(tmp_path) / "analysis.sqlite3")
    analysis_id = seed(storage)
    monkeypatch.setattr(app_main, "storage", storage)
    monkeypatch.setattr(app_main, "gemini", FailingProvider())
    monkeypatch.setattr(app_main, "mistral", FailingMistral())
    response = TestClient(app_main.app).post("/explicar", json={"analysis_id": analysis_id})
    assert response.status_code == 200
    body = response.json()
    assert body["prioridad"] == "baja"
    assert storage.get_llm_audit(body["auditoria_id"])[5] == analysis_id


def test_client_cannot_supply_scientific_result(monkeypatch, tmp_path):
    import main as app_main

    storage = StorageService(Path(tmp_path) / "analysis.sqlite3")
    analysis_id = seed(storage)
    monkeypatch.setattr(app_main, "storage", storage)
    response = TestClient(app_main.app).post(
        "/explicar",
        json={"analysis_id": analysis_id, "resultado_analisis": {"ndvi_medio": -1}},
    )
    assert response.status_code == 422


def test_missing_and_expired_analysis_are_distinguished(monkeypatch, tmp_path):
    import main as app_main

    storage = StorageService(Path(tmp_path) / "analysis.sqlite3")
    expired_id = seed(storage, analysis_id="e" * 32, expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    monkeypatch.setattr(app_main, "storage", storage)
    client = TestClient(app_main.app)
    assert client.post("/explicar", json={"analysis_id": "m" * 32}).status_code == 404
    assert client.post("/explicar", json={"analysis_id": expired_id}).status_code == 410
