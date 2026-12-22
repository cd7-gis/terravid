from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from schemas.assistant import AssistantResponse
from services.storage_service import StorageService


def sample_result():
    return {"parcela_id": "assistant-plot", "area_hectareas": 1.0, "fecha_ultima_observacion": "2026-12-18",
            "porcentaje_pixeles_validos": 90.0, "calidad_datos": "suficiente", "ndvi_medio": 0.8,
            "gndvi_medio": 0.7, "ndre_medio": 0.6, "evi_medio": 0.65, "vci_medio": None,
            "anomalia_ndvi_porcentaje": None, "precipitacion_30_dias": 100.0, "precipitacion_60_dias": 200.0,
            "precipitacion_90_dias": 300.0, "respaldo_radar": False, "indicadores_radar": None,
            "fuentes": [{"fuente": "AWS Earth Search", "coleccion": "sentinel-2-l2a"}], "limitaciones": ["Falta una referencia histórica suficiente."],
            "parametros_analisis": {"version_algoritmo": "m2.1.0"}}


class FakeGemini:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    def is_available(self):
        return True

    def complete_assistant(self, *args, **kwargs):
        if self.error:
            raise self.error
        return self.response


def setup(monkeypatch, tmp_path, gemini):
    import main
    storage = StorageService(Path(tmp_path) / "assistant.sqlite3")
    created = datetime.now(timezone.utc)
    storage.put_analysis_result("a" * 32, "assistant-plot", sample_result(), created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="h" * 64)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "gemini", gemini)
    return TestClient(main.app), storage


def test_assistant_uses_stored_analysis_and_audits(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="La observación disponible debe revisarse junto con la fecha.", evidencias_utilizadas=["H1", "H4"], que_observar_en_campo=["Compara la zona con el terreno."], limitaciones=["Falta historia."], que_no_puede_concluir=["No confirma una enfermedad."])
    client, storage = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    result = client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Qué debería revisar en campo?", "idioma": "es-CO"})
    assert result.status_code == 200
    body = result.json()
    assert body["origen"] == "gemini"
    assert body["validacion"] == "accepted"
    assert body["datos_utilizados"]["geometry_hash"] == "h" * 64
    assert storage.get_assistant_query(body["query_id"])["analysis_id"] == "a" * 32


def test_assistant_rejects_unknown_analysis(monkeypatch, tmp_path):
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(error=RuntimeError("not used")))
    assert client.post("/analisis/" + "b" * 32 + "/preguntar", json={"pregunta": "¿Qué observó?"}).status_code == 404


def test_assistant_falls_back_when_provider_fails(monkeypatch, tmp_path):
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(error=RuntimeError("timeout")))
    result = client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Qué significan estos resultados?", "idioma": "en"})
    assert result.status_code == 200
    assert result.json()["origen"] == "plantilla"
    assert result.json()["estado"] == "alternativa_determinista"


def test_assistant_rejects_invalid_evidence_and_uses_fallback(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="La parcela tiene una enfermedad.", evidencias_utilizadas=["NO_EXISTE"])
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    result = client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Qué observó?"})
    assert result.status_code == 200
    assert result.json()["origen"] == "plantilla"


def test_assistant_keeps_two_analysis_contexts_isolated(monkeypatch, tmp_path):
    import main
    storage = StorageService(Path(tmp_path) / "two-analysis.sqlite3")
    created = datetime.now(timezone.utc)
    first = "a" * 32
    second = "b" * 32
    first_result = sample_result() | {"parcela_id": "plot-a", "ndvi_medio": 0.81}
    second_result = sample_result() | {"parcela_id": "plot-b", "ndvi_medio": 0.21}
    storage.put_analysis_result(first, "plot-a", first_result, created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="a" * 64)
    storage.put_analysis_result(second, "plot-b", second_result, created, created + timedelta(hours=1), parcel_version_id="w" * 24, geometry_hash="b" * 64)
    response = AssistantResponse(respuesta="Revisa la fecha y la zona observada.", evidencias_utilizadas=["H1"], que_observar_en_campo=["Compara la zona con el campo."], limitaciones=[], que_no_puede_concluir=[])
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "gemini", FakeGemini(response=response))
    client = TestClient(main.app)
    first_body = client.post(f"/analisis/{first}/preguntar", json={"pregunta": "¿Qué observó?"}).json()
    second_body = client.post(f"/analisis/{second}/preguntar", json={"pregunta": "¿Qué observó?"}).json()
    assert first_body["analysis_id"] == first
    assert second_body["analysis_id"] == second
    assert first_body["datos_utilizados"]["parcela_id"] == "plot-a"
    assert second_body["datos_utilizados"]["parcela_id"] == "plot-b"
    assert first_body["datos_utilizados"]["facts"]["H1"] != second_body["datos_utilizados"]["facts"]["H1"]
    assert storage.get_assistant_query(first_body["query_id"])["analysis_id"] == first
    assert storage.get_assistant_query(second_body["query_id"])["analysis_id"] == second


def test_assistant_validator_allows_numbers_from_trusted_date_facts(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="La observación del 18 de diciembre debe compararse con el campo.", evidencias_utilizadas=["H1"], que_observar_en_campo=["Revisa la zona observada."], limitaciones=[], que_no_puede_concluir=[])
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    result = client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Qué observó?"})
    assert result.status_code == 200
    assert result.json()["origen"] == "gemini"
    assert result.json()["validacion"] == "accepted"


def test_assistant_validator_rejects_regional_rain_as_parcel_measurement(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="La parcela recibió 100 mm de lluvia.", evidencias_utilizadas=["H6"])
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    assert client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Cuánta lluvia cayó?"}).json()["origen"] == "plantilla"


def test_assistant_validator_rejects_future_source_claim(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="MapBiomas muestra que el suelo es apto.", evidencias_utilizadas=[])
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    assert client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Qué fuente se usó?"}).json()["origen"] == "plantilla"


def test_assistant_validator_rejects_unsupported_treatment(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="Aplica fertilizante esta semana.", evidencias_utilizadas=[])
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    assert client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Qué hago?"}).json()["origen"] == "plantilla"


def test_assistant_accepts_truncated_and_rounded_ndvi_but_rejects_invented_or_wrong_indicator(monkeypatch, tmp_path):
    import main
    stored_result = sample_result() | {
        "ndvi_medio": 0.8586565256118774, "gndvi_medio": 0.7,
        "territorial_context": {"layers": [{"status": "integrada", "name": "Copernicus DEM GLO-30", "indicators": {"elevation_mean_m": 1359.513}}]},
    }
    storage = StorageService(Path(tmp_path) / "numeric-assistant.sqlite3")
    created = datetime.now(timezone.utc)
    storage.put_analysis_result("n" * 32, "numeric-plot", stored_result, created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="n" * 64)
    monkeypatch.setattr(main, "storage", storage)
    client = TestClient(main.app)
    for value in ("0.858", "0.859"):
        response = AssistantResponse(respuesta=f"El NDVI observado es {value}.", evidencias_utilizadas=["H1"])
        monkeypatch.setattr(main, "gemini", FakeGemini(response=response))
        body = client.post("/analisis/" + "n" * 32 + "/preguntar", json={"pregunta": "¿Cuál es el NDVI?"}).json()
        assert body["origen"] == "gemini"
    for response_text in ("El NDVI observado es 0.123.", "El NDVI observado es 0.700."):
        response = AssistantResponse(respuesta=response_text, evidencias_utilizadas=["H1"])
        monkeypatch.setattr(main, "gemini", FakeGemini(response=response))
        body = client.post("/analisis/" + "n" * 32 + "/preguntar", json={"pregunta": "¿Cuál es el NDVI?"}).json()
        assert body["origen"] == "plantilla"
    response = AssistantResponse(respuesta="La elevación media es de 1359 m.", evidencias_utilizadas=["T1_elevation_mean_m"])
    monkeypatch.setattr(main, "gemini", FakeGemini(response=response))
    body = client.post("/analisis/" + "n" * 32 + "/preguntar", json={"pregunta": "¿Cuál es la elevación?"}).json()
    assert body["origen"] == "gemini"


def test_assistant_audits_provider_rejection_reason(monkeypatch, tmp_path):
    response = AssistantResponse(respuesta="El NDVI observado es 0.123.", evidencias_utilizadas=["H1"])
    client, storage = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    body = client.post("/analisis/" + "a" * 32 + "/preguntar", json={"pregunta": "¿Cuál es el NDVI?"}).json()
    audit = storage.get_assistant_query(body["query_id"])
    assert body["origen"] == "plantilla"
    assert audit["provider_error"] and "cifra no respaldada" in audit["provider_error"]


def test_assistant_receives_parcel_dem_facts(monkeypatch, tmp_path):
    import main
    result = sample_result() | {"territorial_context": {"layers": [{
        "status": "integrada", "name": "Copernicus DEM GLO-30", "resolution_m": 30,
        "indicators": {"elevation_mean_m": 1315.3, "slope_mean_deg": 10.9, "relief_range_m": 123.1},
        "producer_context": ["Comprueba cómo se mueve el agua en la parcela."],
    }]}}
    storage = StorageService(Path(tmp_path) / "dem-assistant.sqlite3")
    created = datetime.now(timezone.utc)
    storage.put_analysis_result("c" * 32, "dem-plot", result, created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="d" * 64)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "gemini", FakeGemini(response=AssistantResponse(
        respuesta="La parcela tiene una pendiente media de 10.9 grados.", evidencias_utilizadas=["T1_slope_mean_deg"],
        que_observar_en_campo=["Comprueba por dónde corre el agua."], limitaciones=[], que_no_puede_concluir=[])))
    body = TestClient(main.app).post("/analisis/" + "c" * 32 + "/preguntar", json={"pregunta": "¿Qué características topográficas tiene mi parcela?"}).json()
    assert body["datos_utilizados"]["facts"]["T1_elevation_mean_m"] == 1315.3
    assert body["datos_utilizados"]["facts"]["T1_slope_mean_deg"] == 10.9
    assert body["datos_utilizados"]["facts"]["T1_resolution_m"] == 30


def test_assistant_falls_back_when_gemini_mentions_dem_resolution(monkeypatch, tmp_path):
    import main
    result = sample_result() | {
        "territorial_context": {
            "layers": [{
                "status": "integrada", "name": "Copernicus DEM GLO-30", "resolution_m": 30,
                "indicators": {"elevation_mean_m": 1315.3},
                "limitations": ["El DEM tiene una resolución nominal de aproximadamente 30 m."],
            }],
            "limitations": ["El DEM tiene una resolución nominal de aproximadamente 30 m."],
        },
    }
    storage = StorageService(Path(tmp_path) / "dem-resolution-assistant.sqlite3")
    created = datetime.now(timezone.utc)
    analysis_id = "r" * 32
    storage.put_analysis_result(analysis_id, "dem-resolution-plot", result, created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="r" * 64)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "gemini", FakeGemini(error=RuntimeError("Gemini HTTP 503")))
    body = TestClient(main.app).post(
        f"/analisis/{analysis_id}/preguntar",
        json={"pregunta": "¿Qué resolución tiene el DEM?"},
    )
    assert body.status_code == 200
    assert body.json()["origen"] == "plantilla"
    assert body.json()["datos_utilizados"]["facts"]["T1_resolution_m"] == 30


def test_assistant_fallback_accepts_temporal_windows_in_rain_limitations(monkeypatch, tmp_path):
    import main
    result = sample_result() | {
        "limitaciones": [
            "Precipitación de 30 días calculada sobre 27 de 30 días disponibles (3 días faltantes por latencia de NASA POWER).",
            "Precipitación de 60 días calculada sobre 57 de 60 días disponibles (3 días faltantes por latencia de NASA POWER).",
            "Precipitación de 90 días calculada sobre 87 de 90 días disponibles (3 días faltantes por latencia de NASA POWER).",
        ],
        "territorial_context": {
            "layers": [{
                "status": "integrada", "name": "Copernicus DEM GLO-30", "resolution_m": 30,
                "indicators": {"elevation_mean_m": 1359.262, "slope_mean_deg": 12.247},
                "limitations": ["Copernicus DEM GLO-30 tiene resolución nominal de aproximadamente 30 m."],
            }],
            "limitations": ["Copernicus DEM GLO-30 tiene resolución nominal de aproximadamente 30 m."],
        },
    }
    storage = StorageService(Path(tmp_path) / "temporal-window-assistant.sqlite3")
    created = datetime.now(timezone.utc)
    analysis_id = "t" * 32
    storage.put_analysis_result(analysis_id, "temporal-window-plot", result, created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="t" * 64)
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "gemini", FakeGemini(error=RuntimeError("Gemini HTTP 503")))

    body = TestClient(main.app).post(
        f"/analisis/{analysis_id}/preguntar",
        json={"pregunta": "¿Qué significan estos resultados?"},
    )

    assert body.status_code == 200
    assert body.json()["origen"] == "plantilla"
    assert body.json()["validacion"] == "fallback"


def test_assistant_exposes_selected_audience_and_methodology_catalog(monkeypatch, tmp_path):
    response = AssistantResponse(
        respuesta="El NDVI relaciona dos bandas de Sentinel-2; revisa la fecha y la zona marcada.",
        evidencias_utilizadas=["H1", "M1_ndvi_formula"],
        que_observar_en_campo=["Compara la zona marcada con el cultivo."],
        limitaciones=[],
        que_no_puede_concluir=[],
    )
    client, _ = setup(monkeypatch, tmp_path, FakeGemini(response=response))
    body = client.post(
        "/analisis/" + "a" * 32 + "/preguntar",
        json={"pregunta": "¿Cómo se calcula el índice?", "audiencia": "estudiante"},
    ).json()
    assert body["datos_utilizados"]["audiencia"] == "estudiante"
    assert body["datos_utilizados"]["evidence_catalog"]["M1_ndvi_formula"]["fuente"] == "metodología TerraVida"


def test_assistant_receives_verified_fire_context_for_same_parcel(monkeypatch, tmp_path):
    import main
    storage = StorageService(Path(tmp_path) / "fire-assistant.sqlite3")
    created = datetime.now(timezone.utc)
    analysis_id = "e" * 32
    fire_id = "fire-context-123456"
    storage.put_analysis_result(analysis_id, "fire-plot", sample_result() | {"parcela_id": "fire-plot"}, created, created + timedelta(hours=1), parcel_version_id="v" * 24, geometry_hash="f" * 64)
    storage.put_fire_analysis(fire_id, "fire-plot", "v" * 24, {
        "fecha_pre": "2026-01-10", "fecha_post": "2026-06-10", "coverage_valid_percent": 96.0,
        "pixels_inside": 100, "pixels_valid": 96, "indices": {"dnbr": {"mean": 0.42}},
        "limitations": ["El cambio espectral requiere verificación independiente."], "sources": ["AWS Earth Search STAC"],
    }, created)
    response = AssistantResponse(respuesta="La comparación muestra un cambio espectral entre las dos fechas.", evidencias_utilizadas=["F1", "F2", "F3", "F10"], que_observar_en_campo=["Aléjate del humo y sigue a las autoridades."], limitaciones=[], que_no_puede_concluir=["No confirma por sí sola un incendio."])
    monkeypatch.setattr(main, "storage", storage)
    monkeypatch.setattr(main, "gemini", FakeGemini(response=response))
    body = TestClient(main.app).post(f"/analisis/{analysis_id}/preguntar", json={"pregunta": "¿Qué significa el cambio y qué hago si hay humo?", "fire_analysis_id": fire_id}).json()
    assert body["datos_utilizados"]["facts"]["F10"] == 0.42
    assert body["capacidades"]["incendios"] is True
