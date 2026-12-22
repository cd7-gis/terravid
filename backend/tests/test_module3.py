import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest

from analysis.priority import calculate_priority
from analysis.validator import validate_explanation
from schemas.explanation import ExplicacionAlerta
from services.gemini_service import GeminiService
from config import get_settings


def result(**overrides):
    base = {"calidad_datos": "suficiente", "porcentaje_pixeles_validos": 90.0, "ndvi_medio": 0.55, "vci_medio": 60.0,
            "anomalia_ndvi_porcentaje": 0.0, "precipitacion_30_dias": 100.0,
            "anomalia_precipitacion": 0.0, "respaldo_radar": False,
            "fecha_ultima_observacion": "2026-12-18"}
    base.update(overrides)
    return base


def seed_analysis(storage, analysis_id, parcela_id, payload=None, expires_at=None):
    created_at = datetime.now(timezone.utc)
    stored_payload = {"parcela_id": parcela_id, "area_hectareas": 1.0, "fecha_ultima_observacion": "2026-12-18",
                      "porcentaje_pixeles_validos": 90.0, "calidad_datos": "suficiente",
                      "ndvi_medio": 0.55, "gndvi_medio": 0.5, "ndre_medio": 0.4,
                      "evi_medio": 0.6, "vci_medio": 60.0, "anomalia_ndvi_porcentaje": 0.0,
                      "precipitacion_30_dias": 100.0, "precipitacion_60_dias": 200.0,
                      "precipitacion_90_dias": 300.0, "respaldo_radar": False,
                      "indicadores_radar": None, "fuentes": [], "limitaciones": [],
                      "parametros_analisis": {"version_algoritmo": "m2.1.0"}}
    stored_payload.update(payload or {})
    storage.put_analysis_result(analysis_id, parcela_id, stored_payload, created_at,
                                expires_at or created_at + timedelta(hours=1))


@pytest.mark.parametrize("payload, expected", [
    (result(vci_medio=30, anomalia_ndvi_porcentaje=-25, anomalia_precipitacion=-30), "alta"),
    (result(vci_medio=30), "media"),
    (result(), "baja"),
    (result(calidad_datos="insuficiente", porcentaje_pixeles_validos=10), "sin_datos"),
    (result(vci_medio=None, anomalia_ndvi_porcentaje=-25, respaldo_radar=True,
            indicadores_radar={"vv": {"cambio_db": -2.0}}), "media"),
    (result(vci_medio=None, anomalia_ndvi_porcentaje=None, respaldo_radar=False), "baja"),
    (result(vci_medio=None, anomalia_ndvi_porcentaje=None, anomalia_precipitacion=-1,
            respaldo_radar=False), "media"),
    (result(vci_medio=None, anomalia_ndvi_porcentaje=None, precipitacion_30_dias=None, respaldo_radar=False), "baja"),
    (result(vci_medio=30, anomalia_ndvi_porcentaje=-25, precipitacion_30_dias=10, anomalia_precipitacion=-1), "alta"),
])
def test_priority_rules(payload, expected):
    output = calculate_priority(payload)
    assert output["prioridad"] == expected
    assert isinstance(output["condiciones_activadas"], list)
    assert output["condiciones_evaluadas"]


def valid_explanation():
    return {"accion_recomendada": "Revisa la parcela y observa los datos disponibles.",
            "factores_explicados": ["La evidencia disponible merece revisión."],
            "nivel_confianza": "media", "necesita_inspeccion": True, "referencias_hechos": ["H1"]}


def facts():
    return {"H1": 0.55, "H3": -25.0, "H4": "2026-12-18", "H5": 90.0, "H11": "suficiente"}


def test_validator_accepts_valid_response():
    assert validate_explanation(valid_explanation(), facts(), "media", "es-CO").nivel_confianza == "media"


@pytest.mark.parametrize("mutator", [
    lambda p: p.update(accion_recomendada="El valor 0.999 requiere atención."),
    lambda p: p.update(accion_recomendada="Revisa el 2023-01-01."),
    lambda p: p.update(referencias_hechos=["H99"]),
    lambda p: p.update(factores_explicados=["La parcela tiene una enfermedad."]),
    lambda p: p.update(accion_recomendada="Aplique 500 litros de riego."),
    lambda p: p.update(accion_recomendada="La causa es el hongo."),
])
def test_validator_rejects_unsafe_or_invented_content(mutator):
    payload = valid_explanation()
    mutator(payload)
    with pytest.raises(ValueError):
        validate_explanation(payload, facts(), "media", "es-CO")


def test_validator_rejects_claim_for_sin_datos_and_wrong_language():
    payload = valid_explanation()
    no_data_facts = {"H5": 0.0, "H11": "insuficiente"}
    with pytest.raises(ValueError):
        validate_explanation(payload, no_data_facts, "sin_datos", "es-CO")
    payload = {"accion_recomendada": "Review the data.", "factores_explicados": [], "nivel_confianza": "baja", "necesita_inspeccion": False, "referencias_hechos": []}
    with pytest.raises(ValueError):
        validate_explanation(payload, facts(), "baja", "es-CO")


def test_partial_information_with_normal_ndvi_is_low_priority():
    output = calculate_priority(result(ndvi_medio=0.811, vci_medio=None, anomalia_ndvi_porcentaje=None))
    assert output["prioridad"] == "baja"
    assert output["condiciones_activadas"] == ["informacion_parcial", "ndvi_normal"]


def test_partial_information_with_low_ndvi_is_medium_priority():
    output = calculate_priority(result(ndvi_medio=0.3, vci_medio=None, anomalia_ndvi_porcentaje=None))
    assert output["prioridad"] == "media"
    assert output["condiciones_activadas"] == ["informacion_parcial", "ndvi_bajo"]


def test_no_optical_observation_is_no_data():
    output = calculate_priority(result(ndvi_medio=None, vci_medio=None, anomalia_ndvi_porcentaje=None))
    assert output["prioridad"] == "sin_datos"
    assert output["estado_evaluacion"] == "informacion_insuficiente"


def test_partial_observation_is_not_presented_as_favorable():
    output = calculate_priority(result(ndvi_medio=0.3, vci_medio=None, anomalia_ndvi_porcentaje=None))
    assert output["estado_evaluacion"] == "observacion_parcial"
    assert output["condicion_agronomica"] == "no_evaluable"


def test_validator_does_not_require_no_evidence_for_partial_history():
    payload = {"accion_recomendada": "Revisa el cultivo y continúa observando la parcela.",
               "factores_explicados": ["El historial aún es parcial."], "nivel_confianza": "baja",
               "necesita_inspeccion": False, "referencias_hechos": ["H1"]}
    assert validate_explanation(payload, facts(), "baja", "es-CO").nivel_confianza == "baja"


def test_validator_requires_no_evidence_for_missing_ndvi():
    payload = valid_explanation()
    payload["referencias_hechos"] = []
    with pytest.raises(ValueError, match="falta de evidencia"):
        validate_explanation(payload, {"H5": 90.0, "H11": "suficiente"}, "sin_datos", "es-CO")


class FakeMistral:
    def __init__(self, responses):
        self.responses = list(responses)

    def complete(self, *args, **kwargs):
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def mistral_response(payload):
    return {"choices": [{"message": {"content": json.dumps(payload, ensure_ascii=False)}}]}


def test_explain_valid_mistral_response(monkeypatch, tmp_path):
    import main
    from fastapi.testclient import TestClient
    from services.storage_service import StorageService
    monkeypatch.setattr(main, "mistral", FakeMistral([mistral_response(valid_explanation())]))
    storage = StorageService(Path(tmp_path) / "audit.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    seed_analysis(storage, "a" * 32, "p1", result(ndvi_medio=0.55))
    response = TestClient(main.app).post("/explicar", json={"analysis_id": "a" * 32})
    assert response.status_code == 200
    assert response.json()["explicacion"]["origen"] == "mistral"


def test_explain_falls_back_after_two_failures(monkeypatch, tmp_path):
    import main
    from fastapi.testclient import TestClient
    from services.storage_service import StorageService
    monkeypatch.setattr(main, "mistral", FakeMistral([httpx.TimeoutException("timeout"), httpx.HTTPStatusError("401", request=Mock(), response=Mock(status_code=401))]))
    storage = StorageService(Path(tmp_path) / "audit.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    seed_analysis(storage, "b" * 32, "p2")
    response = TestClient(main.app).post("/explicar", json={"analysis_id": "b" * 32})
    assert response.status_code == 200
    body = response.json()
    assert body["explicacion"]["origen"] == "plantilla"
    assert body["validacion"]["fallback_plantilla"] is True
    assert body["auditoria_id"]
    assert main.storage.get_llm_audit(body["auditoria_id"])[1] == "p2"


def _gemini_response(payload):
    return {"candidates": [{"content": {"parts": [{"text": json.dumps(payload, ensure_ascii=False)}]}}]}


def test_gemini_complete_valid_response(monkeypatch):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    response = Mock()
    response.json.return_value = _gemini_response(valid_explanation())
    response.raise_for_status.return_value = None
    monkeypatch.setattr("services.gemini_service.httpx.post", lambda *args, **kwargs: response)
    assert isinstance(service.complete(facts(), "es-CO"), ExplicacionAlerta)


def test_gemini_complete_malformed_json(monkeypatch):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    response = Mock()
    response.json.return_value = _gemini_response({"bad": "not-used"})
    response.raise_for_status.return_value = None
    response.json.return_value = {"candidates": [{"content": {"parts": [{"text": "{"}]}}]}
    monkeypatch.setattr("services.gemini_service.httpx.post", lambda *args, **kwargs: response)
    with pytest.raises(ValueError, match="JSON malformado"):
        service.complete(facts(), "es-CO")


@pytest.mark.parametrize("status", [500])
def test_gemini_complete_http_errors(monkeypatch, status):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    response = Mock(status_code=status)
    error = httpx.HTTPStatusError(str(status), request=Mock(), response=response)
    response.raise_for_status.side_effect = error
    monkeypatch.setattr("services.gemini_service.httpx.post", lambda *args, **kwargs: response)
    with pytest.raises(RuntimeError, match=f"Gemini HTTP {status}"):
        service.complete(facts(), "es-CO")


@pytest.mark.parametrize("status", [429, 503])
def test_gemini_retries_transient_http_errors(monkeypatch, status):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    transient = Mock(status_code=status)
    transient.raise_for_status.side_effect = httpx.HTTPStatusError(str(status), request=Mock(), response=transient)
    success = Mock()
    success.json.return_value = _gemini_response(valid_explanation())
    success.raise_for_status.return_value = None
    monkeypatch.setattr("services.gemini_service.time.sleep", lambda _: None)
    post = Mock(side_effect=[transient, success])
    monkeypatch.setattr("services.gemini_service.httpx.post", post)
    assert isinstance(service.complete(facts(), "es-CO"), ExplicacionAlerta)
    assert post.call_count == 2


def test_gemini_limits_transient_retries(monkeypatch):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    response = Mock(status_code=503)
    response.raise_for_status.side_effect = httpx.HTTPStatusError("503", request=Mock(), response=response)
    post = Mock(side_effect=[response, response, response])
    monkeypatch.setattr("services.gemini_service.httpx.post", post)
    monkeypatch.setattr("services.gemini_service.time.sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="Gemini HTTP 503"):
        service.complete(facts(), "es-CO")
    assert post.call_count == 3


def test_gemini_accepts_fenced_json_but_rejects_empty_structure(monkeypatch):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    fenced = Mock()
    fenced.json.return_value = {"candidates": [{"content": {"parts": [{"text": "```json\n" + json.dumps(valid_explanation()) + "\n```"}]}}]}
    fenced.raise_for_status.return_value = None
    monkeypatch.setattr("services.gemini_service.httpx.post", lambda *args, **kwargs: fenced)
    assert isinstance(service.complete(facts(), "es-CO"), ExplicacionAlerta)
    empty = Mock()
    empty.json.return_value = {"candidates": []}
    empty.raise_for_status.return_value = None
    monkeypatch.setattr("services.gemini_service.httpx.post", lambda *args, **kwargs: empty)
    with pytest.raises(ValueError, match="vacía o incompatible"):
        service.complete(facts(), "es-CO")


def test_gemini_complete_timeout(monkeypatch):
    service = GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"}))
    monkeypatch.setattr("services.gemini_service.httpx.post", Mock(side_effect=httpx.TimeoutException("timeout")))
    with pytest.raises(RuntimeError, match="Gemini timeout"):
        service.complete(facts(), "es-CO")


class FakeGemini:
    def __init__(self, responses):
        self.responses = list(responses)

    def is_available(self):
        return True

    def complete(self, *args, **kwargs):
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def _run_orchestrator(monkeypatch, tmp_path, gemini_responses, mistral_responses):
    import main
    from fastapi.testclient import TestClient
    from services.storage_service import StorageService
    monkeypatch.setattr(main, "gemini", FakeGemini(gemini_responses))
    monkeypatch.setattr(main, "mistral", FakeMistral(mistral_responses))
    storage = StorageService(Path(tmp_path) / "audit.sqlite3")
    monkeypatch.setattr(main, "storage", storage)
    seed_analysis(storage, "c" * 32, "p-orch", result(ndvi_medio=0.55))
    return TestClient(main.app).post("/explicar", json={"analysis_id": "c" * 32})


def test_orchestrator_gemini_failure_mistral_success(monkeypatch, tmp_path):
    response = _run_orchestrator(monkeypatch, tmp_path, [RuntimeError("429")], [mistral_response(valid_explanation())])
    assert response.json()["explicacion"]["origen"] == "mistral"


def test_orchestrator_gemini_and_mistral_failure_uses_template(monkeypatch, tmp_path):
    response = _run_orchestrator(monkeypatch, tmp_path, [RuntimeError("timeout")], [RuntimeError("402")])
    assert response.json()["explicacion"]["origen"] == "plantilla"


def test_orchestrator_retries_after_gemini_validator_rejection(monkeypatch, tmp_path):
    unsafe = valid_explanation()
    unsafe["accion_recomendada"] = "La parcela tiene una enfermedad."
    response = _run_orchestrator(monkeypatch, tmp_path, [ExplicacionAlerta.model_validate(unsafe), ExplicacionAlerta.model_validate(unsafe)], [RuntimeError("disabled")])
    body = response.json()
    assert body["explicacion"]["origen"] == "plantilla"
    assert body["validacion"]["intento_2"].startswith("rechazado")


def test_gemini_is_available_with_key():
    assert GeminiService(get_settings().model_copy(update={"gemini_api_key": "AQ.test"})).is_available() is True


def test_gemini_is_unavailable_without_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert GeminiService(get_settings().model_copy(update={"gemini_api_key": None})).is_available() is False
