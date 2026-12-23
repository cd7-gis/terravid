from unittest.mock import Mock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_health_does_not_call_external_services():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_deployed_frontend_cors_allows_preflight_and_requests():
    origin = "https://terravid.vercel.app"
    preflight = client.options(
        "/parcelas",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == origin
    assert "POST" in preflight.headers["access-control-allow-methods"]

    get_response = client.get("/health", headers={"Origin": origin})
    assert get_response.status_code == 200
    assert get_response.headers["access-control-allow-origin"] == origin

    post_response = client.post("/explicar", json={}, headers={"Origin": origin})
    assert post_response.status_code == 422
    assert post_response.headers["access-control-allow-origin"] == origin


def test_ready_reports_dependencies_without_probe():
    response = client.get("/ready")
    body = response.json()
    assert response.status_code == 200
    assert body["dependencies"]["planetary_computer_catalog"]["status"] == "ok"
    assert body["dependencies"]["planetary_computer_asset"]["status"] == "ok"
    assert body["dependencies"]["nasa_power"]["status"] == "ok"
    assert body["dependencies"]["mistral"]["status"] == "ok"
    assert "api_key" not in response.text.lower()


def response(status=200, payload=None):
    result = Mock()
    result.status_code = status
    result.json.return_value = payload
    result.raise_for_status.side_effect = httpx.HTTPStatusError("bad", request=Mock(), response=result) if status >= 400 else None
    return result


@pytest.mark.parametrize("payload", [{}, {"type": "Catalog"}])
def test_stac_probe_accepts_valid_metadata(payload):
    with patch("httpx.get", return_value=response(payload=payload)):
        assert stac_service().probe() is True


def stac_service():
    from config import get_settings
    from services.stac_service import StacService
    return StacService(get_settings())


def weather_service():
    from config import get_settings
    from services.weather_service import WeatherService
    return WeatherService(get_settings())


@pytest.mark.parametrize("exception", [httpx.TimeoutException("timeout"), httpx.ConnectError("network")])
def test_external_adapters_propagate_network_errors(exception):
    with patch("httpx.get", side_effect=exception):
        with pytest.raises(type(exception)):
            weather_service().probe()


def test_external_adapters_propagate_http_and_malformed_responses():
    with patch("httpx.get", return_value=response(status=500, payload={"error": "x"})):
        with pytest.raises(httpx.HTTPStatusError):
            stac_service().probe()
    malformed = Mock()
    malformed.raise_for_status.return_value = None
    malformed.json.side_effect = ValueError("invalid json")
    with patch("httpx.get", return_value=malformed):
        with pytest.raises(ValueError):
            weather_service().probe()


def test_mistral_without_credentials_is_not_called():
    from config import get_settings
    from services.mistral_service import MistralService
    service = MistralService(get_settings().model_copy(update={"mistral_api_key": None}))
    with pytest.raises(RuntimeError, match="no está configurado"):
        service.complete("system", "user")


def mistral_service(key="test-key"):
    from config import get_settings
    from services.mistral_service import MistralService
    return MistralService(get_settings().model_copy(update={"mistral_api_key": key}))


def test_mistral_success_and_malformed_response():
    with patch("httpx.post", return_value=response(payload={"choices": []})) as request:
        assert mistral_service().complete("system", "user") == {"choices": []}
        assert request.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"
    malformed = Mock()
    malformed.raise_for_status.return_value = None
    malformed.json.side_effect = ValueError("invalid json")
    with patch("httpx.post", return_value=malformed):
        with pytest.raises(ValueError):
            mistral_service().complete("system", "user")


@pytest.mark.parametrize("exception", [httpx.TimeoutException("timeout"), httpx.HTTPStatusError("bad", request=Mock(), response=response(status=401))])
def test_mistral_timeout_and_http_error(exception):
    with patch("httpx.post", side_effect=exception):
        with pytest.raises(type(exception)):
            mistral_service().complete("system", "user")


def test_storage_crud(tmp_path):
    from services.storage_service import StorageService
    storage = StorageService(tmp_path / "test.sqlite3")
    storage.put_metadata("sample", "one")
    assert storage.get_metadata("sample") == "one"
    storage.put_metadata("sample", "two")
    assert storage.get_metadata("sample") == "two"
    storage.delete_metadata("sample")
    assert storage.get_metadata("sample") is None

