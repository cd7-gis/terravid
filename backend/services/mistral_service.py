import httpx

from config import Settings


class MistralService:
    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return bool(self.settings.mistral_api_key)

    def budget(self) -> dict[str, int | str]:
        return {"model": self.settings.mistral_model, "max_output_tokens": self.settings.mistral_max_output_tokens}

    def complete(self, system_prompt: str, user_prompt: str, response_format: dict | None = None) -> dict:
        if not self.configured:
            raise RuntimeError("Mistral no está configurado")
        response = httpx.post(
            self.settings.mistral_api_url,
            headers={"Authorization": f"Bearer {self.settings.mistral_api_key}"},
            json={
                "model": self.settings.mistral_model,
                "temperature": 0.2,
                "max_tokens": self.settings.mistral_max_output_tokens,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                **({"response_format": response_format} if response_format else {}),
            },
            timeout=self.settings.api_timeout_seconds,
        )
        response.raise_for_status()
        return response.json()

    def probe(self) -> bool:
        self.complete(
            "Return only the word OK.",
            "Connection test. Do not include any other content.",
        )
        return True

