import httpx

from config import Settings


class WeatherService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def probe(self) -> bool:
        response = httpx.get(
            self.settings.nasa_power_api_url,
            params={"parameters": "PRECTOTCORR", "community": "AG", "longitude": 0, "latitude": 0,
                    "start": "20240101", "end": "20240101", "format": "JSON"},
            timeout=self.settings.api_timeout_seconds,
        )
        response.raise_for_status()
        return isinstance(response.json(), dict)

    def daily(self, latitude: float, longitude: float, start: str, end: str) -> dict:
        response = httpx.get(
            self.settings.nasa_power_api_url,
            params={
                "parameters": "PRECTOTCORR",
                "community": "AG",
                "longitude": longitude,
                "latitude": latitude,
                "start": start,
                "end": end,
                "format": "JSON",
            },
            timeout=self.settings.api_timeout_seconds,
        )
        response.raise_for_status()
        return response.json()

