import httpx

from config import Settings


class StacService:
    def __init__(self, settings: Settings):
        self.settings = settings

    def probe(self) -> bool:
        response = httpx.get(self.settings.stac_api_url, timeout=self.settings.api_timeout_seconds)
        response.raise_for_status()
        return isinstance(response.json(), dict)

    def search(self, collections: list[str], bbox: list[float], datetime_range: str) -> dict:
        """Search metadata only; asset downloads belong to a later module."""
        if len(bbox) != 4:
            raise ValueError("bbox debe contener cuatro coordenadas")
        response = httpx.post(
            f"{self.settings.stac_api_url}/search",
            json={
                "collections": collections,
                "bbox": bbox,
                "datetime": datetime_range,
                "limit": self.settings.stac_max_items,
            },
            timeout=self.settings.api_timeout_seconds,
        )
        response.raise_for_status()
        return response.json()

