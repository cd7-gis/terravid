import pytest
import httpx


pytestmark = pytest.mark.integration


def test_nasa_power_real_smoke():
    response = httpx.get(
        "https://power.larc.nasa.gov/api/temporal/daily/point",
        params={"parameters": "PRECTOTCORR", "community": "AG", "longitude": -75.65,
                "latitude": 4.98, "start": "20240101", "end": "20240131", "format": "JSON"},
        timeout=30,
    )
    response.raise_for_status()
    assert "PRECTOTCORR" in response.json().get("properties", {}).get("parameter", {})


def test_planetary_computer_catalog_real_smoke():
    pystac = pytest.importorskip("pystac_client")
    catalog = pystac.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1")
    list(catalog.search(collections=["sentinel-2-l2a"], bbox=[-75.66, 4.98, -75.65, 4.99],
                        datetime="2024-01-01/2024-12-31", max_items=5).items())
